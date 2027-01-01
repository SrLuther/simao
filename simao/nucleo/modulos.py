"""Preparação para módulos externos (etapa 2B.2): avaliar e autorizar.

Aqui não há busca, download, instalação de arquivos nem execução: nenhum código de fora é carregado.
"""
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from ..configuracao import gravar_json, ler_json
from .seguranca import CENTRAIS, Modo, Nivel, Pedido, Resposta


class Recusado(Exception):
    pass


@dataclass
class Avaliacao:
    nome: str = ""
    versao: str = ""
    origem: str = ""
    descricao: str = ""
    sha256: str = ""
    dependencias: list = field(default_factory=list)
    permissoes: list = field(default_factory=list)
    problemas: list = field(default_factory=list)
    riscos: list = field(default_factory=list)

    @property
    def integro(self) -> bool:
        return not self.problemas


def avaliar(manifesto: Path) -> Avaliacao:
    """Confere o manifesto e a integridade do pacote ao lado dele. Não abre o pacote."""
    manifesto = Path(manifesto)
    a = Avaliacao()
    try:
        d = json.loads(manifesto.read_text(encoding="utf-8"))
        a.nome, a.versao = str(d["nome"]).strip(), str(d["versao"]).strip()
        a.origem, a.descricao = str(d["origem"]), str(d.get("descricao", ""))
        a.sha256 = str(d["sha256"]).lower()
        a.dependencias = [str(x) for x in d.get("dependencias", [])]
        a.permissoes = [str(x) for x in d.get("permissoes", [])]
        pacote = manifesto.parent / str(d["pacote"])
        if not a.nome or not a.versao:
            a.problemas.append("sem nome ou versão")
        if not a.origem.startswith("https://"):
            a.problemas.append("a origem precisa ser um endereço https")
        if pacote.resolve().parent != manifesto.parent.resolve():
            a.problemas.append("o pacote está fora da pasta do manifesto")
        elif hashlib.sha256(pacote.read_bytes()).hexdigest() != a.sha256:
            a.problemas.append("o conteúdo não bate com o SHA-256 declarado")
        if desconhecidas := [p for p in a.permissoes if p not in CENTRAIS]:
            a.problemas.append(f"pede permissão que não existe: {', '.join(desconhecidas)}")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        a.problemas.append("manifesto ou pacote ilegível")
        return a
    a.riscos = ["O SHA-256 vem do próprio manifesto: confirma que o arquivo não mudou, não que o autor é confiável.",
                "Código de terceiros pode fazer tudo o que o Simão pode no computador."]
    a.riscos += [f"Quer: {CENTRAIS[p]}" for p in a.permissoes if p in CENTRAIS]
    if a.dependencias:
        a.riscos.append(f"Traz dependências não avaliadas: {', '.join(a.dependencias)}")
    return a


class Registro:
    """O que o dono autorizou. Instalar e executar são duas autorizações."""

    def __init__(self, arquivo: Path, seguranca):
        self.arquivo, self.seguranca = Path(arquivo), seguranca
        dados = ler_json(self.arquivo, {})
        self._itens = dados if isinstance(dados, dict) else {}

    def situacao(self, nome: str) -> tuple[bool, bool]:
        """(instalação autorizada, execução autorizada)"""
        item = self._itens.get(nome, {})
        return item.get("instalar") is True, item.get("executar") is True

    def _confirmar(self, rotulo: str, nome: str, detalhe: str, riscos: str):
        if self.seguranca.nivel == Nivel.CONSULTIVO or self.seguranca.modo("instalar_modulos") == Modo.NEGAR:
            raise Recusado("Instalar módulos está negado nas permissões.")
        pedido = Pedido("instalar_modulos", rotulo, nome, detalhe, "", "Registra a sua autorização.", "R3",
                        riscos, (Resposta.ESTA_VEZ, Resposta.NEGAR))
        if not self.seguranca.confirmar(pedido):
            raise Recusado("Sem a sua autorização.")

    def autorizar_instalacao(self, a: Avaliacao):
        if not a.integro:
            raise Recusado("O módulo não passou na avaliação: " + "; ".join(a.problemas))
        self._confirmar("Autorizar a instalação de um módulo", a.nome, f"{a.nome} {a.versao}, de {a.origem}",
                        "\n".join(a.riscos))
        self._itens[a.nome] = {"versao": a.versao, "sha256": a.sha256, "instalar": True, "executar": False}
        gravar_json(self.arquivo, self._itens)

    def autorizar_execucao(self, nome: str):
        if not self.situacao(nome)[0]:
            raise Recusado("A instalação desse módulo não foi autorizada.")
        self._confirmar("Autorizar a execução de um módulo", nome, f"Rodar {nome}",
                        "O código rodaria com o mesmo acesso do Simão.")
        self._itens[nome]["executar"] = True
        gravar_json(self.arquivo, self._itens)
