"""O que o Simão sabe de cada provedor: chave cifrada, escolhas do dono, cota, falhas e desempenho.

Fica em motores.json. Nada do que se pergunta ou responde entra aqui.
"""
import base64
import logging
import re
import statistics
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from .. import registro, windows
from ..configuracao import gravar_json, ler_json
from .catalogo import HOMOLOGADOS

log = logging.getLogger("simao.motores")

MODOS = ("preferencial", "automatico", "manual")
FUNCOES = {"conversa": "Conversa", "raciocinio": "Raciocínio", "visao": "Ver imagem", "traducao": "Tradução"}
_CONTA = re.compile(r"[A-Za-z0-9_-]{1,64}")
_ESPERAS = {"cota": (60, 3600), "instavel": (30, 900)}  # primeira espera e teto, em segundos


class Estado:
    def __init__(self, arquivo: Path | None = None, relogio=time.time, cifrar=windows.proteger,
                 decifrar=windows.desproteger):
        self.arquivo = Path(arquivo) if arquivo else None
        self.relogio, self._cifrar, self._decifrar = relogio, cifrar, decifrar
        self._trava = threading.RLock()
        dados = ler_json(self.arquivo, {}) if self.arquivo else {}
        d = dados if isinstance(dados, dict) else {}

        def pegar(nome, tipo, padrao):
            return d[nome] if isinstance(d.get(nome), tipo) else padrao

        self.modo = d.get("modo") if d.get("modo") in MODOS else "preferencial"
        self.manual = pegar("manual", str, "")
        self.adaptativo = pegar("adaptativo", bool, True)
        self.ordem = [i for i in pegar("ordem", list, []) if i in HOMOLOGADOS]
        self.funcoes = {k: v for k, v in pegar("funcoes", dict, {}).items() if k in FUNCOES and v in HOMOLOGADOS}
        self.provedores = {k: v for k, v in pegar("provedores", dict, {}).items() if isinstance(v, dict)}
        self.historico = pegar("historico", list, [])[-50:]
        self.bloqueios = pegar("bloqueios", dict, {})  # "provedor/modelo" sem cota
        self.instaveis = pegar("instaveis", dict, {})

    def _gravar(self):
        if not self.arquivo:
            return
        campos = ("modo", "manual", "adaptativo", "ordem", "funcoes", "provedores", "historico",
                  "bloqueios", "instaveis")
        try:
            gravar_json(self.arquivo, {c: getattr(self, c) for c in campos})
        except OSError as erro:
            log.error("não gravei o estado dos motores: %s", registro.resumo(erro))

    def _de(self, provedor: str) -> dict:
        return self.provedores.setdefault(provedor, {})

    def definir(self, nome: str, valor):
        with self._trava:
            setattr(self, nome, valor)
            self._gravar()

    def ordenados(self) -> list[str]:
        return self.ordem + [i for i in HOMOLOGADOS if i not in self.ordem]

    # credenciais

    def guardar_chave(self, provedor: str, chave: str):
        chave = chave.strip()
        registro.esconder(chave)
        with self._trava:
            self._de(provedor)["chave"] = base64.b64encode(self._cifrar(chave.encode())).decode()
            self.instaveis.pop(provedor, None)
            self._gravar()

    def chave(self, provedor: str) -> str:
        guardada = self.provedores.get(provedor, {}).get("chave")
        if not guardada:
            return ""
        try:
            chave = self._decifrar(base64.b64decode(guardada, validate=True)).decode()
        except (OSError, ValueError, TypeError):
            log.warning("não consegui abrir a chave guardada de %s", provedor)
            return ""
        registro.esconder(chave)
        return chave

    def mascarada(self, provedor: str) -> str:
        chave = self.chave(provedor)
        return ("••••" + chave[-4:] if len(chave) > 8 else "••••") if chave else ""

    def remover_chave(self, provedor: str):
        with self._trava:
            self._de(provedor).pop("chave", None)
            self._gravar()

    def definir_conta(self, provedor: str, conta: str):
        conta = conta.strip()
        if conta and not _CONTA.fullmatch(conta):
            raise ValueError("O identificador da conta só tem letras, números, hífen e sublinhado.")
        with self._trava:
            self._de(provedor)["conta"] = conta
            self._gravar()

    def conta(self, provedor: str) -> str:
        conta = str(self.provedores.get(provedor, {}).get("conta") or "")
        return conta if _CONTA.fullmatch(conta) else ""

    def ativar(self, provedor: str, sim: bool):
        with self._trava:
            self._de(provedor)["ativo"] = bool(sim)
            self._gravar()

    def ativo(self, provedor: str) -> bool:
        return bool(self.provedores.get(provedor, {}).get("ativo", True))

    def definir_modelo(self, provedor: str, tipo: str, modelo: str):
        with self._trava:
            self._de(provedor).setdefault("modelos", {})[tipo] = modelo.strip()
            self._gravar()

    def modelo(self, provedor: str, tipo: str) -> str:
        return str(self.provedores.get(provedor, {}).get("modelos", {}).get(tipo) or "")

    # o que aconteceu nas chamadas

    def _anotar(self, provedor: str, certo: bool, segundos: float):
        feitos = self._de(provedor).setdefault("resultados", [])
        feitos.append([certo, round(segundos, 2)])
        del feitos[:-20]

    def contar(self, provedor: str):
        hoje = datetime.fromtimestamp(self.relogio()).strftime("%Y-%m-%d")
        with self._trava:
            dias = self._de(provedor).setdefault("consumo", {})
            dias[hoje] = dias.get(hoje, 0) + 1
            for antigo in sorted(dias)[:-31]:
                del dias[antigo]
            self._gravar()

    def consumo_hoje(self, provedor: str) -> int:
        hoje = datetime.fromtimestamp(self.relogio()).strftime("%Y-%m-%d")
        return self.provedores.get(provedor, {}).get("consumo", {}).get(hoje, 0)

    def sucesso(self, provedor: str, segundos: float, cabecalhos=None, modelo: str = ""):
        h = {k.lower(): v for k, v in (cabecalhos or {}).items()}
        with self._trava:
            self.bloqueios.pop(f"{provedor}/{modelo}", None)
            self.instaveis.pop(provedor, None)
            self._anotar(provedor, True, segundos)
            restante = h.get("x-ratelimit-remaining-requests")
            if restante is not None:
                self._de(provedor)["cota"] = {
                    "restante": str(restante), "limite": str(h.get("x-ratelimit-limit-requests", "")),
                    "renova": str(h.get("x-ratelimit-reset-requests", "")), "consultada": int(self.relogio())}
            self._gravar()

    def cota(self, provedor: str) -> str:
        c = self.provedores.get(provedor, {}).get("cota")
        if not c:
            return "Não informada"
        de = f" de {c['limite']}" if c.get("limite") else ""
        renova = f" (renova em {c['renova']})" if c.get("renova") else ""
        return f"{c['restante']}{de} pedidos{renova}"

    def falha(self, provedor: str, modelo: str, tipo: str, ate: float = 0.0):
        """tipo "cota" deixa de chamar; "instavel" só vai para o fim. `ate`: horário dito pelo provedor."""
        inicial, teto = _ESPERAS[tipo]
        onde, chave = (self.bloqueios, f"{provedor}/{modelo}") if tipo == "cota" else (self.instaveis, provedor)
        with self._trava:
            vezes = onde.get(chave, {}).get("vezes", 0)
            espera = min(inicial * 2 ** vezes, teto)
            onde[chave] = {"vezes": vezes + 1, "ate": ate or self.relogio() + espera, "previsto": bool(ate)}
            self._anotar(provedor, False, 0.0)
            self._gravar()

    def bloqueado_ate(self, provedor: str, modelo: str) -> float:
        b = self.bloqueios.get(f"{provedor}/{modelo}")
        return b["ate"] if b and b["ate"] > self.relogio() else 0.0

    def previsao(self, provedor: str, modelo: str) -> str:
        """Hora da renovação, só quando o próprio provedor disse."""
        b = self.bloqueios.get(f"{provedor}/{modelo}")
        if not (b and b.get("previsto") and b["ate"] > self.relogio()):
            return ""
        quando = datetime.fromtimestamp(b["ate"], timezone.utc).astimezone()
        return quando.strftime("%H:%M" if b["ate"] - self.relogio() < 86400 else "%d/%m às %H:%M")

    def instavel(self, provedor: str) -> bool:
        return self.instaveis.get(provedor, {}).get("ate", 0) > self.relogio()

    def metricas(self, provedor: str) -> tuple[float, float, int]:
        """(taxa de acerto, tempo mediano das respostas certas, amostras)."""
        feitos = self.provedores.get(provedor, {}).get("resultados", [])
        tempos = [s for certo, s in feitos if certo]
        taxa = len(tempos) / len(feitos) if feitos else 1.0
        return taxa, statistics.median(tempos) if tempos else 0.0, len(feitos)

    def registrar_troca(self, de: str, para: str, motivo: str):
        with self._trava:
            self.historico.append({"quando": int(self.relogio()), "de": de, "para": para, "motivo": motivo})
            del self.historico[:-50]
            self._gravar()
