"""Etapa 2C: vários motores de IA (rede, relógio e cofre simulados)."""
import json

import pytest
import requests

from simao.configuracao import Config
from simao.ia import PROVEDORES, ClienteIA, ErroIA
from simao.motores import catalogo
from simao.motores.estado import Estado

MSG = [{"role": "user", "content": "oi"}]
DUAS = dict(chave_nvidia="nv-segredo", chave_gemini="gm-segredo")


class Falsa:
    def __init__(self, status=200, texto="oi", headers=None):
        self.status_code, self._texto, self.headers, self.text = status, texto, headers or {}, ""

    def json(self):
        return {"choices": [{"message": {"content": self._texto}}]}


def quem(url):
    return next(i for i, p in catalogo.HOMOLOGADOS.items() if url.split("/")[2] == p.url.split("/")[2])


class Rede:
    def __init__(self, **respostas):
        self.respostas, self.chamadas = respostas, []

    def __call__(self, url, headers, json, timeout):
        self.chamadas.append((quem(url), url, headers, json))
        r = self.respostas.get(quem(url), Falsa())
        if isinstance(r, Exception):
            raise r
        return r

    @property
    def quem(self):
        return [c[0] for c in self.chamadas]


class Relogio:
    agora = 1_800_000_000.0

    def __call__(self):
        return self.agora


def novo(arquivo=None, **kw):
    return Estado(arquivo, cifrar=lambda b: b"CIFRADO" + b[::-1], decifrar=lambda b: b[7:][::-1], **kw)


def cliente(rede, estado=None, avisos=None, **config):
    config = {**DUAS, **config}
    return ClienteIA(Config(**config), rede, estado=estado or novo(),
                     avisar=avisos.append if avisos is not None else None)


# catálogo

def test_catalogo_tem_os_17_previstos_e_so_opera_os_homologados():
    assert len(catalogo.HOMOLOGADOS) == 10 and len(catalogo.RECUSADOS) == 8
    assert set(PROVEDORES) == set(catalogo.HOMOLOGADOS)
    for p in catalogo.HOMOLOGADOS.values():
        assert p.url.startswith("https://") and p.fonte.startswith("https://") and p.cota
        assert p.modelos["texto"] and p.modelos["pensador"] and p.gratuito(p.modelos["texto"])
        assert p.gratuito(p.modelos["pensador"])
        assert not p.modelos.get("visao") or p.gratuito(p.modelos["visao"])


@pytest.mark.parametrize("provedor, pago", [("openrouter", "openai/gpt-6"), ("tokenharbor", "mimo-v2.6-flash"),
                                            ("requesty", "openai/gpt-6"), ("cloudflare", "@cf/zai-org/glm-5.3")])
def test_modelo_pago_e_bloqueado_antes_de_sair(provedor, pago):
    e = novo()
    e.guardar_chave(provedor, "chave-123456")
    e.definir_conta(provedor, "conta1")
    e.definir_modelo(provedor, "texto", pago)
    rede = Rede()
    c = cliente(rede, e, chave_nvidia="", chave_gemini="")
    with pytest.raises(ErroIA, match="pago"):
        c.perguntar(MSG)
    assert rede.chamadas == []


# credenciais

def test_chave_fica_cifrada_no_arquivo_e_mascarada(tmp_path):
    e = novo(tmp_path / "motores.json")
    e.guardar_chave("groq", "gsk-muito-secreta-9876")
    conteudo = (tmp_path / "motores.json").read_text(encoding="utf-8")
    assert "secreta" not in conteudo and "9876" not in conteudo
    assert novo(tmp_path / "motores.json").chave("groq") == "gsk-muito-secreta-9876"
    assert e.mascarada("groq").endswith("9876") and "secreta" not in e.mascarada("groq")
    e.remover_chave("groq")
    assert e.chave("groq") == "" and e.mascarada("groq") == ""


def test_arquivo_estragado_ou_chave_de_outro_usuario_nao_derruba(tmp_path):
    (tmp_path / "motores.json").write_text('{"provedores": {"groq": {"chave": "%%%"}}, "modo": 7}')
    e = novo(tmp_path / "motores.json")
    assert e.chave("groq") == "" and e.modo == "preferencial"


def test_cada_chave_so_vai_ao_proprio_provedor():
    e = novo()
    e.guardar_chave("groq", "gsk-do-groq")
    rede = Rede(nvidia=Falsa(500), gemini=Falsa(500))
    assert cliente(rede, e).perguntar(MSG).provedor == "groq"
    for provedor, _, cabecalho, _ in rede.chamadas:
        chaves = {"nvidia": "nv-segredo", "gemini": "gm-segredo", "groq": "gsk-do-groq"}
        assert cabecalho["Authorization"] == "Bearer " + chaves[provedor]


def test_cloudflare_precisa_da_conta_e_ela_vai_no_endereco():
    e = novo()
    e.guardar_chave("cloudflare", "cf-chave")
    assert "cloudflare" not in cliente(Rede(), e).configurados()
    e.definir_conta("cloudflare", "abc123")
    rede = Rede()
    cliente(rede, e, chave_nvidia="", chave_gemini="").perguntar(MSG)
    assert "/accounts/abc123/ai/v1/chat/completions" in rede.chamadas[0][1]


def test_conta_estranha_e_recusada():
    with pytest.raises(ValueError):
        novo().definir_conta("cloudflare", "../../x?y")


# modos

def test_preferencial_usa_o_favorito_e_depois_a_ordem_do_dono():
    e = novo()
    e.guardar_chave("groq", "gsk-123456")
    e.definir("ordem", ["groq", "gemini", "nvidia"])
    rede = Rede(nvidia=Falsa(503))
    assert cliente(rede, e).perguntar(MSG).provedor == "groq"
    assert rede.quem == ["nvidia", "groq"]


def test_manual_nao_troca_sem_ordem_e_oferece_alternativa():
    e = novo()
    e.definir("modo", "manual")
    e.definir("manual", "gemini")
    rede = Rede(gemini=Falsa(429))
    with pytest.raises(ErroIA, match="Nvidia"):
        cliente(rede, e).perguntar(MSG)
    assert rede.quem == ["gemini"]


def test_automatico_prefere_quem_falha_menos_e_responde_mais_rapido():
    e = novo()
    e.definir("modo", "automatico")
    for _ in range(3):
        e.sucesso("nvidia", 9.0)
        e.sucesso("gemini", 1.0)
    rede = Rede()
    assert cliente(rede, e).perguntar(MSG).provedor == "gemini"
    e.definir("adaptativo", False)
    assert cliente(rede, e).perguntar(MSG).provedor == "nvidia"


def test_cada_funcao_pode_ter_o_seu_provedor():
    e = novo()
    e.definir("funcoes", {"raciocinio": "gemini"})
    rede = Rede()
    c = cliente(rede, e)
    assert c.perguntar(MSG).provedor == "nvidia"
    assert c.perguntar(MSG, pensar=True).provedor == "gemini"


def test_imagem_so_vai_a_quem_enxerga():
    e = novo()
    e.guardar_chave("groq", "gsk-123456")
    e.definir("ordem", ["groq", "gemini", "nvidia"])
    rede = Rede(nvidia=Falsa(500))
    assert cliente(rede, e).perguntar(MSG, imagem_png=b"x").provedor == "gemini"
    assert "groq" not in rede.quem


def test_provedor_desligado_nao_e_usado():
    e = novo()
    e.ativar("nvidia", False)
    rede = Rede()
    assert cliente(rede, e).perguntar(MSG).provedor == "gemini" and rede.quem == ["gemini"]


# cotas, intervalos e avisos

def test_cota_esgotada_bloqueia_ate_renovar_avisa_uma_vez_e_volta():
    relogio, avisos = Relogio(), []
    e = novo(relogio=relogio)
    rede = Rede(nvidia=Falsa(429, headers={"retry-after": "120"}))
    c = cliente(rede, e, avisos)
    assert c.perguntar(MSG).provedor == "gemini"
    assert c.perguntar(MSG).provedor == "gemini"
    assert rede.quem == ["nvidia", "gemini", "gemini"]  # não insiste em quem está sem cota
    assert len(avisos) == 1
    for pedaco in ("cota", "Nvidia", "Gemini", "R$ 0,00", "Renovação prevista"):
        assert pedaco in avisos[0]
    relogio.agora += 121
    rede.respostas["nvidia"] = Falsa()
    assert c.perguntar(MSG).provedor == "nvidia"
    assert len(avisos) == 2 and "Voltei" in avisos[1]


def test_sem_previsao_do_provedor_nao_inventa_horario():
    avisos = []
    cliente(Rede(nvidia=Falsa(429)), novo(), avisos).perguntar(MSG)
    assert "Renovação" not in avisos[0]


def test_intervalos_crescem_a_cada_falha_de_cota():
    relogio = Relogio()
    e = novo(relogio=relogio)
    esperas = []
    for _ in range(3):
        e.falha("nvidia", "m", "cota")
        esperas.append(e.bloqueado_ate("nvidia", "m") - relogio.agora)
    assert esperas == [60, 120, 240]


def test_instavel_vai_para_o_fim_mas_ainda_e_tentado():
    rede = Rede(nvidia=requests.Timeout())
    c = cliente(rede, novo())
    c.perguntar(MSG)
    c.perguntar(MSG)
    assert rede.quem == ["nvidia", "gemini", "gemini"]
    rede.respostas["gemini"] = Falsa(500)
    with pytest.raises(ErroIA):
        c.perguntar(MSG)
    assert rede.quem[-2:] == ["gemini", "nvidia"]


def test_todos_sem_cota_informa_a_previsao_sem_chamar_ninguem():
    sem = {"retry-after": "60"}, {"retry-after": "90"}
    rede = Rede(nvidia=Falsa(429, headers=sem[0]), gemini=Falsa(429, headers=sem[1]))
    c = cliente(rede, novo())
    for _ in range(2):
        with pytest.raises(ErroIA, match="previs"):
            c.perguntar(MSG)
    assert len(rede.chamadas) == 2


def test_bloqueio_vale_por_modelo():
    rede = Rede(nvidia=Falsa(429))
    c = cliente(rede, novo())
    c.perguntar(MSG, pensar=True)
    rede.respostas["nvidia"] = Falsa()
    assert c.perguntar(MSG).provedor == "nvidia"


def test_cota_informada_vem_do_cabecalho_e_senao_nao_informada():
    e = novo()
    assert e.cota("nvidia") == "Não informada"
    cabecalho = {"x-ratelimit-limit-requests": "100", "x-ratelimit-remaining-requests": "99",
                 "x-ratelimit-reset-requests": "14m24s"}
    cliente(Rede(nvidia=Falsa(headers=cabecalho)), e).perguntar(MSG)
    assert e.cota("nvidia") == "99 de 100 pedidos (renova em 14m24s)"
    assert e.consumo_hoje("nvidia") == 1 and e.consumo_hoje("gemini") == 0


def test_historico_de_trocas_sem_conteudo_e_com_limite(tmp_path):
    e = novo(tmp_path / "m.json")
    for i in range(80):
        e.registrar_troca("nvidia", "gemini", "limite de uso atingido")
    assert len(e.historico) == 50
    cliente(Rede(nvidia=Falsa(503)), e).perguntar([{"role": "user", "content": "segredo pessoal"}])
    assert "segredo pessoal" not in json.dumps(json.loads((tmp_path / "m.json").read_text(encoding="utf-8")))


def test_cancelamento_entre_um_provedor_e_outro():
    import threading

    from simao import cancelamento

    parar = threading.Event()

    class Cancela(Rede):
        def __call__(self, *a, **k):
            parar.set()
            super().__call__(*a, **k)
            raise requests.Timeout()

    rede = Cancela()
    cancelamento.usar(parar, threading.Event())
    try:
        with pytest.raises(cancelamento.Cancelada):
            cliente(rede).perguntar(MSG)
    finally:
        cancelamento.usar(threading.Event(), threading.Event())
    assert len(rede.chamadas) == 1


def test_o_contexto_vai_inteiro_para_o_substituto():
    conversa = [{"role": "system", "content": "Você é o Simão."}, {"role": "user", "content": "oi"},
                {"role": "assistant", "content": "olá"}, {"role": "user", "content": "e aí"}]
    rede = Rede(nvidia=Falsa(503))
    cliente(rede).perguntar(conversa)
    assert rede.chamadas[0][3]["messages"] == rede.chamadas[1][3]["messages"] == conversa


# teste de chave e painel

def test_teste_de_chave_dos_novos_usa_o_endereco_e_a_conta_deles():
    from simao import chaves

    pedidos = []

    def postar(url, headers, json, timeout):
        pedidos.append((url, headers, json))
        return Falsa()

    certo, frase = chaves.testar("cloudflare", "cf-chave", postar=postar, conta="abc123")
    assert certo and "Cloudflare" in frase
    assert "/accounts/abc123/" in pedidos[0][0] and pedidos[0][2]["max_tokens"] == 1
    assert chaves.testar("cloudflare", "cf-chave", postar=postar) == (False, "Informe o identificador da conta.")
    assert chaves.testar("openrouter", "x", modelo="pago/modelo", postar=postar)[0] is False
    assert len(pedidos) == 1


def test_situacao_de_cada_um(tmp_path):
    e = novo()
    c = cliente(Rede(nvidia=Falsa(429, headers={"retry-after": "60"})), e)
    assert c.situacao("groq") == "Sem chave"
    assert c.situacao("gemini") == "Disponível"
    e.ativar("gemini", False)
    assert c.situacao("gemini") == "Desligado"
    e.ativar("gemini", True)
    c.perguntar(MSG)
    assert c.situacao("gemini") == "Em uso" and c.situacao("nvidia").startswith("Sem cota até ")
    e.guardar_chave("cloudflare", "cf-chave")
    assert c.situacao("cloudflare") == "Falta a conta"


def test_painel_mostra_estado_real_e_grava_as_escolhas(app, tmp_path):
    from simao.ui.motores import DialogoMotores

    e = novo(tmp_path / "m.json")
    d = DialogoMotores(cliente(Rede(), e), testar=lambda *a, **k: (True, "ok"))
    assert d.tabela.rowCount() == 10
    texto = " ".join(d.tabela.item(0, c).text() for c in range(d.tabela.columnCount()))
    assert "Nvidia" in texto and "Não informada" in texto
    assert "R$ 0,00" in d.custo.text() and "AIHubMix" in d.recusados.text()

    d.selecionar("groq")
    d.chave.setText("gsk-nova-chave-1234")
    d.guardar.click()
    assert e.chave("groq") == "gsk-nova-chave-1234" and d.chave.text() == ""
    assert "••••1234" in d.detalhe.text() and "gsk-nova" not in d.detalhe.text()
    d.subir.click()
    d.subir.click()
    assert e.ordenados()[0] == "groq"
    d.ligar.click()
    assert not e.ativo("groq")
    d.modo.setCurrentIndex(d.modo.findData("manual"))
    d.modo.activated.emit(0)
    d.manual.setCurrentIndex(d.manual.findData("gemini"))
    d.manual.activated.emit(0)
    assert e.modo == "manual" and e.manual == "gemini"
    d.funcoes["traducao"].setCurrentIndex(d.funcoes["traducao"].findData("nvidia"))
    d.funcoes["traducao"].activated.emit(0)
    assert e.funcoes == {"traducao": "nvidia"}
    d.remover.click()
    assert e.chave("groq") == ""


def test_chave_da_nvidia_e_do_gemini_continua_na_tela_principal(app):
    from simao.ui.motores import DialogoMotores

    d = DialogoMotores(cliente(Rede()))
    d.selecionar("gemini")
    assert not d.chave.isEnabled() and not d.remover.isEnabled()
    d.selecionar("cloudflare")
    assert d.conta.isEnabled()
    d.conta.setText("../x")
    d.guardar.click()
    assert "identificador" in d.resultado.text()


def test_a_tabela_mostra_todos_os_provedores_sem_espremer(app):
    from simao.ui.motores import DialogoMotores

    d = DialogoMotores(cliente(Rede()))
    d.resize(900, 700)
    d.show()
    app.processEvents()
    visivel = d.tabela.viewport().height()
    d.close()
    assert visivel >= sum(d.tabela.rowHeight(i) for i in range(d.tabela.rowCount()))
    assert d.abas.count() == 2


def test_byteplus_entra_por_ultimo_avisa_da_cobranca_e_so_usa_os_modelos_listados():
    p = catalogo.HOMOLOGADOS["byteplus"]
    assert list(catalogo.HOMOLOGADOS)[-1] == "byteplus"  # cota que não renova: só quando os outros falham
    assert "Free Tokens Only" in p.aviso and "cobr" in p.aviso
    assert all(p.gratuito(m) for m in p.modelos.values())
    assert not p.gratuito("seed-2-1-pro") and not p.gratuito("dola-seed-2-1-turbo-260628")


def test_byteplus_responde_com_a_chave_guardada_no_endereco_certo():
    e = novo()
    e.guardar_chave("byteplus", "bp-chave")
    rede = Rede()
    resposta = cliente(rede, e, chave_nvidia="", chave_gemini="").perguntar(MSG)
    assert resposta.provedor == "byteplus" and rede.quem == ["byteplus"]
