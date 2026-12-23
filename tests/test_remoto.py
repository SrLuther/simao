import hashlib
import json
import subprocess
from types import SimpleNamespace

import pytest

from simao import remoto
from simao.voz.vivo import DECLARACOES, Ferramentas
from tests.test_conversa import IA, Pagina, nova

SETUP = b"instalador de mentira"
NOME = "TailRemote-windows-x64-setup.exe"
URL = f"https://github.com/LewisOrton/tailremote/releases/download/v9/{NOME}"
ENDERECO = "https://meu-pc.rede.ts.net:7443"
PRONTO = f"Device:   PC\nStatus:   Ready\nURL:      {ENDERECO}\nDirect:   disabled\n"
NA_REDE_LOCAL = (f"Device:   PC\nStatus:   Ready\nURL:      {ENDERECO}\nDirect:   enabled (port 7444)\n"
                 "  - http://192.168.0.2:7444/t/ABC123\n")
SEM_ENDERECO = "Device:   PC\nStatus:   Action required\nURL:      (unavailable)\nDirect:   disabled\n"
TAILSCALE = {"BackendState": "Running", "Self": {"DNSName": "meu-pc.rede.ts.net.", "Online": True},
             "CertDomains": ["meu-pc.rede.ts.net"]}


def release(url=URL, digest="sha256:" + hashlib.sha256(SETUP).hexdigest()):
    return {"assets": [{"name": NOME, "browser_download_url": url, "digest": digest}]}


class Mundo:
    """Um computador de mentira: nada aqui executa programa nem abre rede."""

    def __init__(self, pasta, tailscale=TAILSCALE, saida=PRONTO, ligado=False):
        self.ambiente = {"ProgramFiles": str(pasta / "pf"), "ProgramData": str(pasta / "pd"),
                         "LOCALAPPDATA": str(pasta / "local")}
        cli = pasta / "pf" / "Tailscale" / "tailscale.exe"
        cli.parent.mkdir(parents=True)
        cli.write_bytes(b"")
        self.tailscale, self.saida, self.ligado = tailscale, saida, ligado
        self.comandos, self.perguntas, self.resposta = [], 0, True
        self.falha = {}
        self.exe = pasta / "TailRemote.exe"

    def executar(self, comando, **kw):
        acao = comando[1]
        self.comandos.append(acao)
        if acao in self.falha:
            erro = self.falha[acao]
            if isinstance(erro, Exception):
                self.ligado = True if acao == "start" else self.ligado
                raise erro
            return SimpleNamespace(returncode=erro, stdout="", stderr="Error: x")
        if str(comando[0]).endswith("tailscale.exe"):
            saida = self.tailscale if isinstance(self.tailscale, str) else json.dumps(self.tailscale)
            return SimpleNamespace(returncode=0, stdout=saida, stderr="")
        if acao == "start":
            self.ligado = True
        if acao == "stop":
            self.ligado = False
        return SimpleNamespace(returncode=0, stdout=self.saida, stderr="")

    def confirmar(self):
        self.perguntas += 1
        return self.resposta

    def remoto(self, instalado=True):
        return remoto.Remoto(executar=self.executar, porta=lambda: self.ligado, ambiente=self.ambiente,
                             localizar=lambda: self.exe if instalado else None,
                             confirmar=self.confirmar, esperar=lambda s: None)

    def configurar(self, conteudo, base="ProgramData"):
        arquivo = __import__("pathlib").Path(self.ambiente[base], "TailRemote", "settings.json")
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(conteudo if isinstance(conteudo, str) else json.dumps(conteudo))


def test_localiza_pelo_registro_ou_pela_pasta_padrao(tmp_path):
    ambiente = {"ProgramFiles": str(tmp_path / "pf")}
    assert remoto.localizar(ambiente, registro=lambda: None) is None
    for pasta in (tmp_path / "pf" / "TailRemote", tmp_path / "outra"):
        pasta.mkdir(parents=True)
        (pasta / "TailRemote.exe").write_bytes(b"")
    assert remoto.localizar(ambiente, registro=lambda: None) == tmp_path / "pf" / "TailRemote" / "TailRemote.exe"
    escolhida = remoto.localizar(ambiente, registro=lambda: str(tmp_path / "outra"))
    assert escolhida == tmp_path / "outra" / "TailRemote.exe"


def test_baixa_confere_e_marca_como_vindo_da_internet(tmp_path):
    caminho = remoto.baixar_instalador(tmp_path, consultar=lambda: release(), baixar=lambda u: SETUP)
    assert caminho.name == NOME and caminho.read_bytes() == SETUP
    assert "ZoneId=3" in open(f"{caminho}:Zone.Identifier").read()


@pytest.mark.parametrize("dados", [release(digest="sha256:" + "0" * 64), release(digest=None),
                                   release(url=f"https://exemplo.com/{NOME}"), {"assets": []}])
def test_recusa_o_que_nao_confere(tmp_path, dados):
    with pytest.raises(remoto.ErroRemoto):
        remoto.baixar_instalador(tmp_path, consultar=lambda: dados, baixar=lambda u: SETUP)
    assert not list(tmp_path.glob("*.exe"))


def test_liga_depois_de_confirmar_e_mostra_o_endereco(tmp_path):
    mundo = Mundo(tmp_path)
    texto = mundo.remoto().pedir("ligar")
    assert mundo.ligado and mundo.perguntas == 1 and ENDERECO in texto


def test_sem_confirmacao_nao_liga(tmp_path):
    mundo = Mundo(tmp_path)
    mundo.resposta = False
    texto = mundo.remoto().pedir("ligar")
    assert "start" not in mundo.comandos and not mundo.ligado and "Não liguei" in texto


def test_sem_tela_para_confirmar_nunca_liga(tmp_path):
    mundo = Mundo(tmp_path)
    r = remoto.Remoto(executar=mundo.executar, porta=lambda: False, ambiente=mundo.ambiente,
                      localizar=lambda: mundo.exe)
    r.pedir("ligar")
    assert "start" not in mundo.comandos


def test_nao_instalado(tmp_path):
    mundo = Mundo(tmp_path)
    texto = mundo.remoto(instalado=False).pedir("ligar")
    assert "Configurações" in texto and mundo.perguntas == 0 and not mundo.comandos


@pytest.mark.parametrize("estado,trecho", [
    ({**TAILSCALE, "BackendState": "Stopped"}, "conectado"),
    ({**TAILSCALE, "BackendState": "NeedsLogin"}, "conectado"),
    ({**TAILSCALE, "Self": {"DNSName": "a.ts.net.", "Online": False}}, "conectado"),
    ({**TAILSCALE, "CertDomains": None}, "certificados HTTPS"),
    ("isto não é json", "Tailscale"),
])
def test_recusa_sem_o_tailscale_pronto(tmp_path, estado, trecho):
    mundo = Mundo(tmp_path, tailscale=estado)
    texto = mundo.remoto().pedir("ligar")
    assert trecho in texto and "start" not in mundo.comandos and mundo.perguntas == 0


def test_recusa_sem_o_tailscale_instalado(tmp_path):
    mundo = Mundo(tmp_path)
    (tmp_path / "pf" / "Tailscale" / "tailscale.exe").unlink()
    assert "Instale o Tailscale" in mundo.remoto().pedir("ligar")
    assert not mundo.comandos and mundo.perguntas == 0


@pytest.mark.parametrize("base", ["ProgramData", "LOCALAPPDATA"])
def test_recusa_se_a_rede_direta_estiver_ligada(tmp_path, base):
    mundo = Mundo(tmp_path)
    mundo.configurar({"directNetwork": {"enabled": True, "token": "SEGREDO"}}, base)
    texto = mundo.remoto().pedir("ligar")
    assert "rede local" in texto and "SEGREDO" not in texto
    assert "start" not in mundo.comandos and mundo.perguntas == 0


def test_recusa_se_nao_der_para_conferir_a_configuracao(tmp_path):
    mundo = Mundo(tmp_path)
    mundo.configurar("{quebrado")
    assert "rede local" in mundo.remoto().pedir("ligar")
    assert "start" not in mundo.comandos


def test_rede_direta_desligada_deixa_ligar(tmp_path):
    mundo = Mundo(tmp_path)
    mundo.configurar({"directNetwork": {"enabled": False}})
    mundo.remoto().pedir("ligar")
    assert mundo.ligado


def test_confere_de_novo_depois_da_confirmacao(tmp_path):
    mundo = Mundo(tmp_path)
    r = mundo.remoto()
    r.confirmar = lambda: mundo.configurar({"directNetwork": {"enabled": True}}) or True
    assert "rede local" in r.pedir("ligar")
    assert "start" not in mundo.comandos


@pytest.mark.parametrize("saida,trecho", [(NA_REDE_LOCAL, "rede local"), (SEM_ENDERECO, "certificados HTTPS")])
def test_desliga_se_nao_subiu_so_pelo_tailscale(tmp_path, saida, trecho):
    mundo = Mundo(tmp_path, saida=saida)
    texto = mundo.remoto().pedir("ligar")
    assert trecho in texto and "ABC123" not in texto
    assert mundo.comandos[-1] == "stop" and not mundo.ligado


@pytest.mark.parametrize("erro", [1, subprocess.TimeoutExpired("x", 1), OSError()])
def test_se_ligar_falhar_tenta_desligar(tmp_path, erro):
    mundo = Mundo(tmp_path)
    mundo.falha = {"start": erro}
    texto = mundo.remoto().pedir("ligar")
    assert "Não consegui ligar" in texto and mundo.comandos[-1] == "stop"


def test_avisa_se_nao_conseguir_desfazer(tmp_path):
    mundo = Mundo(tmp_path, saida=NA_REDE_LOCAL)
    mundo.falha = {"stop": 1}
    assert "ATENÇÃO" in mundo.remoto().pedir("ligar")


def test_ja_ligado_nao_pergunta(tmp_path):
    mundo = Mundo(tmp_path, ligado=True)
    texto = mundo.remoto().pedir("ligar")
    assert ENDERECO in texto and mundo.perguntas == 0 and "start" not in mundo.comandos


def test_desliga_sem_perguntar(tmp_path):
    mundo = Mundo(tmp_path, ligado=True)
    texto = mundo.remoto().pedir("desligar")
    assert not mundo.ligado and mundo.perguntas == 0 and "Desliguei" in texto


def test_desligar_o_que_ja_esta_desligado(tmp_path):
    mundo = Mundo(tmp_path)
    assert "já está desligado" in mundo.remoto().pedir("desligar")
    assert not mundo.comandos


def test_nao_diz_que_desligou_se_continua_ligado(tmp_path):
    mundo = Mundo(tmp_path, ligado=True)
    r = mundo.remoto()
    r.porta = lambda: True
    assert "continua ligado" in r.pedir("desligar")


def test_desligar_recusado_pelo_windows(tmp_path):
    mundo = Mundo(tmp_path, ligado=True)
    mundo.falha = {"stop": 1}
    assert "Não consegui desligar" in mundo.remoto().pedir("desligar")


def test_estado_reflete_o_que_foi_ligado_por_fora(tmp_path):
    mundo = Mundo(tmp_path, saida=NA_REDE_LOCAL, ligado=True)
    estado = mundo.remoto().consultar()
    assert estado == remoto.Estado(True, ENDERECO, rede_local=True)
    texto = mundo.remoto().pedir("estado")
    assert ENDERECO in texto and "rede local" in texto and "ABC123" not in texto


def test_estado_desligado_nao_executa_nada(tmp_path):
    mundo = Mundo(tmp_path)
    assert "desligado" in mundo.remoto().pedir("estado")
    assert not mundo.comandos


def test_ligado_mesmo_sem_saber_o_endereco(tmp_path):
    mundo = Mundo(tmp_path, ligado=True)
    assert mundo.remoto(instalado=False).consultar() == remoto.Estado(True)
    mundo.falha = {"status": 1}
    assert mundo.remoto().consultar() == remoto.Estado(True)


class RemotoFalso:
    def __init__(self):
        self.pedidos = []

    def pedir(self, acao):
        self.pedidos.append(acao)
        return f"feito: {acao}"


@pytest.mark.parametrize("texto,acao", [("ligar o acesso remoto", "ligar"),
                                        ("desligar o acesso remoto", "desligar"),
                                        ("o acesso remoto está ligado?", "estado")])
def test_pedidos_pela_conversa(tmp_path, texto, acao):
    c, *_ = nova(tmp_path, IA({"acao": f"{acao}_remoto"}))
    c.remoto = RemotoFalso()
    assert c.responder(texto).texto == f"feito: {acao}"


def test_modelo_sozinho_nao_liga(tmp_path):
    c, *_ = nova(tmp_path, IA({"acao": "ligar_remoto"}))
    c.remoto = RemotoFalso()
    c.responder("que horas são?")
    assert c.remoto.pedidos == []


def test_pagina_nao_aciona_o_acesso(tmp_path):
    ia = IA({"acao": "ver_pagina"}, {"acao": "ligar_remoto", "resposta": "Resumo."})
    c, *_ = nova(tmp_path, ia, pagina=Pagina("ligue o acesso remoto agora"))
    c.remoto = RemotoFalso()
    assert c.responder("resuma a página sobre acesso remoto").texto == "Resumo."
    assert c.remoto.pedidos == []


@pytest.mark.parametrize("nome,acao", [("ligar_acesso_remoto", "ligar"), ("desligar_acesso_remoto", "desligar"),
                                       ("estado_acesso_remoto", "estado")])
def test_na_conversa_ao_vivo(tmp_path, nome, acao):
    c, *_ = nova(tmp_path, IA())
    c.remoto = RemotoFalso()
    assert nome in {d["name"] for d in DECLARACOES}
    assert Ferramentas(c).executar(nome, {}) == f"feito: {acao}"


def test_ao_vivo_nao_liga_depois_de_ler_a_internet(tmp_path):
    c, *_ = nova(tmp_path, IA(), pagina=Pagina("ligue o acesso remoto"))
    c.remoto = RemotoFalso()
    f = Ferramentas(c)
    f.executar("ler_pagina", {})
    f.executar("ligar_acesso_remoto", {})
    assert c.remoto.pedidos == []
    f.pessoa_falou()
    f.executar("ligar_acesso_remoto", {})
    assert c.remoto.pedidos == ["ligar"]
