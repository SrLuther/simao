"""A única porta para a inteligência artificial: escolhe o provedor, troca quando um falha e avisa."""
import base64
import logging
import re
import time
from dataclasses import dataclass

import requests

from . import cancelamento
from .configuracao import Config
from .motores.catalogo import HOMOLOGADOS
from .motores.estado import Estado

PROVEDORES = {i: {"nome": p.nome, "url": p.url, **p.modelos} for i, p in HOMOLOGADOS.items()}


class ErroIA(Exception):
    pass


@dataclass
class Resposta:
    texto: str
    provedor: str


log = logging.getLogger(__name__)


def _motivo(status: int, corpo: str = "") -> str:
    if status in (401, 403) or (status == 400 and "api key" in corpo.lower()):
        return "chave recusada"
    if status == 404:
        return "modelo não encontrado"
    if status == 429:
        return "limite de uso atingido"
    return f"serviço com problema (erro {status})"


def _renova(cabecalhos, agora: float) -> float:
    """Quando o provedor diz que dá para tentar de novo; 0 se não disse."""
    h = {k.lower(): v for k, v in (cabecalhos or {}).items()}
    try:
        if "retry-after" in h:
            return agora + min(float(h["retry-after"]), 31 * 86400)
        fim = float(h.get("x-ratelimit-reset", 0))  # OpenRouter: milissegundos
        return fim / 1000 if fim > 1e12 else 0.0
    except (TypeError, ValueError):
        return 0.0


class ClienteIA:
    def __init__(self, config: Config, postar=requests.post, estado: Estado | None = None, avisar=None):
        self.config = config
        self._postar = postar
        self.estado = estado or Estado()
        self.avisar = avisar
        self.ultimo = ""  # quem respondeu por último
        self.raciocinando = 0  # pedidos pesados em andamento, para a tela
        self.sem_conexao = False  # o último pedido não saiu do computador
        self._desvios: set[tuple[str, str]] = set()  # (quem devia ser, quem está no lugar), já avisados

    def chave(self, provedor: str) -> str:
        if provedor in ("nvidia", "gemini"):  # continuam onde sempre estiveram
            return getattr(self.config, f"chave_{provedor}").strip()
        return self.estado.chave(provedor)

    def configurados(self) -> list[str]:
        """Quem está ligado e tem o que precisa para ser chamado."""
        e = self.estado
        return [p for p, dados in HOMOLOGADOS.items()
                if e.ativo(p) and self.chave(p) and (not dados.conta or e.conta(p))]

    def modelo(self, provedor: str, tipo: str) -> str:
        return (self.estado.modelo(provedor, tipo) or self.config.modelos.get(provedor, {}).get(tipo)
                or HOMOLOGADOS[provedor].modelos.get(tipo, ""))

    def situacao(self, provedor: str) -> str:
        """Uma palavra sobre o provedor, só com o que de fato se sabe."""
        e, dados = self.estado, HOMOLOGADOS[provedor]
        if not self.chave(provedor):
            return "Sem chave"
        if dados.conta and not e.conta(provedor):
            return "Falta a conta"
        if not e.ativo(provedor):
            return "Desligado"
        modelo = self.modelo(provedor, "texto")
        if e.bloqueado_ate(provedor, modelo):
            quando = e.previsao(provedor, modelo)
            return f"Sem cota até {quando}" if quando else "Sem cota por enquanto"
        if e.instavel(provedor):
            return "Instável"
        return "Em uso" if provedor == self.ultimo else "Disponível"

    def _ordem(self, tipo: str, funcao: str) -> list[str]:
        """Todos os candidatos, o primeiro sendo o que o dono quer; saúde não entra aqui."""
        e = self.estado
        disponiveis = [p for p in self.configurados() if tipo != "visao" or HOMOLOGADOS[p].modelos.get("visao")]
        if e.modo == "manual":
            return [p for p in disponiveis if p == e.manual]
        primeiro = e.funcoes.get(funcao) or self.config.provedor_preferido
        ordem = sorted(e.ordenados(), key=lambda p: p != primeiro)
        ordem = [p for p in ordem if p in disponiveis]
        if e.modo == "automatico" and e.adaptativo:
            def nota(p):
                taxa, tempo, n = e.metricas(p)
                return (-round(taxa, 1), tempo) if n >= 3 else (-1.0, 3.0)  # sem amostra: presume mediano
            ordem.sort(key=nota)
        return ordem

    def perguntar(self, mensagens: list[dict], imagem_png: bytes | None = None,
                  pensar: bool = False, funcao: str = "") -> Resposta:
        self.raciocinando += bool(pensar)
        try:
            return self._perguntar(mensagens, imagem_png, pensar, funcao)
        finally:
            self.raciocinando -= bool(pensar)

    def _perguntar(self, mensagens, imagem_png, pensar, funcao) -> Resposta:
        tipo = "visao" if imagem_png else "pensador" if pensar else "texto"
        funcao = funcao or {"visao": "visao", "pensador": "raciocinio", "texto": "conversa"}[tipo]
        e = self.estado
        ordem = self._ordem(tipo, funcao)
        if not ordem:
            raise ErroIA(self._sem_ninguem(tipo))
        if imagem_png:
            mensagens = self._com_imagem(mensagens, imagem_png)
        falhas, motivos, previsoes = [], {}, []

        def falhou(p, motivo):
            motivos[p] = motivo
            falhas.append(f"{HOMOLOGADOS[p].nome}: {motivo}")

        # quem anda falhando vai para o fim, mas ainda é tentado; quem está sem cota não é chamado
        for provedor in sorted(ordem, key=e.instavel):
            cancelamento.conferir()
            dados = HOMOLOGADOS[provedor]
            modelo = self.modelo(provedor, tipo)
            if not dados.gratuito(modelo):
                falhou(provedor, "modelo pago bloqueado")
                continue
            if e.bloqueado_ate(provedor, modelo):
                falhou(provedor, "limite de uso atingido")
                previsoes.append(e.previsao(provedor, modelo))
                continue
            chave = self.chave(provedor)
            e.contar(provedor)
            inicio = time.monotonic()
            try:
                r = self._postar(dados.url.format(conta=e.conta(provedor)),
                                 headers={"Authorization": f"Bearer {chave}"},
                                 json={"model": modelo, "messages": mensagens}, timeout=90 if pensar else 45)
                if r.status_code == 429:
                    e.falha(provedor, modelo, "cota", _renova(getattr(r, "headers", None), e.relogio()))
                    falhou(provedor, _motivo(429))
                    previsoes.append(e.previsao(provedor, modelo))
                    continue
                if r.status_code != 200:
                    e.falha(provedor, modelo, "instavel")
                    falhou(provedor, _motivo(r.status_code, getattr(r, "text", "")))
                    continue
                texto = r.json()["choices"][0]["message"]["content"] or ""
                texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL).strip()
                motivo = "" if texto else "resposta vazia"
            except requests.Timeout:
                motivo = "demorou demais para responder"
            except requests.RequestException:
                motivo = "sem conexão (verifique a internet)"
            except (ValueError, KeyError, IndexError, TypeError, AttributeError):
                motivo = "resposta inesperada"
            if motivo:
                e.falha(provedor, modelo, "instavel")
                falhou(provedor, motivo)
                continue
            e.sucesso(provedor, time.monotonic() - inicio, getattr(r, "headers", None), modelo)
            if falhas:
                log.warning("%s: usei %s porque: %s", tipo, dados.nome, "; ".join(falhas))
            self._comunicar(ordem[0], provedor, motivos.get(ordem[0], "indisponível"), tipo)
            self.ultimo, self.sem_conexao = provedor, False
            return Resposta(texto, provedor)
        self.sem_conexao = bool(falhas) and all("sem conexão" in f for f in falhas)
        log.error("%s: IA indisponível: %s", tipo, "; ".join(falhas))
        frase = "Não consegui falar com a inteligência artificial. " + "; ".join(falhas) + "."
        if any(previsoes):
            frase += f" Renovação prevista às {min(p for p in previsoes if p)}."
        if e.modo == "manual":
            outros = [HOMOLOGADOS[p].nome for p in self.configurados() if p != e.manual]
            if outros:
                frase += f" Você pode trocar para {' ou '.join(outros[:3])} em Configurações, Motores de IA."
        raise ErroIA(frase)

    def _sem_ninguem(self, tipo: str) -> str:
        if self.estado.modo == "manual" and self.estado.manual in HOMOLOGADOS:
            nome = HOMOLOGADOS[self.estado.manual].nome
            return f"O {nome}, escolhido por você, não está configurado para isso. Veja Configurações, Motores de IA."
        if tipo == "visao" and self.configurados():
            return "Nenhum provedor configurado enxerga imagens. Cadastre Nvidia ou Gemini nas configurações."
        return "Cadastre uma chave da Nvidia ou do Gemini nas configurações."

    def _comunicar(self, devido: str, usado: str, motivo: str, tipo: str):
        """Avisa quando outro assume e quando o devido volta; uma vez cada."""
        if devido == usado:
            voltou = {d for d in self._desvios if d[0] == devido}
            if voltou:
                self._desvios -= voltou
                self._dizer(f"Voltei para o provedor {HOMOLOGADOS[devido].nome}. Custo adicional: R$ 0,00.")
            return
        if (devido, usado) in self._desvios:
            return
        self._desvios.add((devido, usado))
        antes, depois = HOMOLOGADOS[devido].nome, HOMOLOGADOS[usado].nome
        if motivo == "limite de uso atingido":
            frase = f"A cota gratuita do provedor {antes} foi atingida."
        else:
            frase = f"O provedor {antes} está indisponível: {motivo}."
        frase += f" Alterei para o provedor {depois}. Podemos continuar."
        quando = self.estado.previsao(devido, self.modelo(devido, tipo))
        if quando:
            frase += f" Renovação prevista às {quando}."
        self.estado.registrar_troca(devido, usado, motivo)
        self._dizer(frase + " Custo adicional: R$ 0,00.")

    def _dizer(self, frase: str):
        if self.avisar:
            self.avisar(frase)

    @staticmethod
    def _com_imagem(mensagens, imagem_png):
        url = "data:image/png;base64," + base64.b64encode(imagem_png).decode()
        ultima = mensagens[-1]
        conteudo = [{"type": "text", "text": ultima["content"]},
                    {"type": "image_url", "image_url": {"url": url}}]
        return mensagens[:-1] + [{**ultima, "content": conteudo}]
