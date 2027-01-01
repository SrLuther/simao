"""Núcleo central de ferramentas: registro, contrato, execução e adaptadores de provedor."""
import threading
from types import SimpleNamespace as NS

import pytest

from simao import cancelamento
from simao.fontes import ErroFonte
from simao.ia import ErroIA
from simao.nucleo import (
    Catalogo,
    Contexto,
    ErroRegistro,
    Ferramenta,
    Parametro,
    Resultado,
    Risco,
    adaptadores,
    catalogo_padrao,
)


def eco(ctx, args):
    return Resultado(str(args))


def ferramenta(nome="teste_eco", executar=eco, **kw):
    return Ferramenta(nome=nome, descricao="Só para teste", categoria="teste", executar=executar, **kw)


def chamar(cat, nome, args=None, servicos=None, **kw):
    return cat.executar(nome, args, Contexto(servicos or NS(), **kw))


# registro

def test_registrar_e_consultar():
    cat = Catalogo()
    f = ferramenta(parametros=(Parametro("x", "um x"),))
    cat.registrar(f)
    assert cat.obter("teste_eco") is f and cat.nomes() == ["teste_eco"]
    assert cat.obter("nao_ha") is None


def test_identificador_duplicado():
    cat = Catalogo()
    cat.registrar(ferramenta())
    with pytest.raises(ErroRegistro):
        cat.registrar(ferramenta())


def test_apelido_de_texto_duplicado():
    cat = Catalogo()
    cat.registrar(ferramenta("um", acao_texto="agir"))
    with pytest.raises(ErroRegistro):
        cat.registrar(ferramenta("dois", acao_texto="agir"))
    assert cat.nomes() == ["um"]


@pytest.mark.parametrize("nome", ["", "Com Espaco", "acentuação", "1numero", "x" * 65, "../fora"])
def test_identificador_invalido(nome):
    with pytest.raises(ErroRegistro):
        Catalogo().registrar(ferramenta(nome))


@pytest.mark.parametrize("kw", [
    {"parametros": (Parametro("x", "", tipo="lista"),)},
    {"parametros": (Parametro("x", ""), Parametro("x", ""))},
    {"prazo_s": 0},
    {"termo_texto": "nao_declarado"},
])
def test_contrato_invalido(kw):
    with pytest.raises(ErroRegistro):
        Catalogo().registrar(ferramenta(**kw))


def test_remocao_controlada():
    cat = Catalogo()
    cat.registrar(ferramenta("de_fora"))
    cat.registrar(ferramenta("basica", protegida=True))
    cat.remover("de_fora")
    assert cat.nomes() == ["basica"]
    with pytest.raises(ErroRegistro):
        cat.remover("basica")
    with pytest.raises(ErroRegistro):
        cat.remover("de_fora")


def test_registro_concorrente_do_mesmo_nome():
    cat, erros, largada = Catalogo(), [], threading.Barrier(20)

    def tentar():
        largada.wait()
        try:
            cat.registrar(ferramenta())
        except ErroRegistro:
            erros.append(1)

    fios = [threading.Thread(target=tentar) for _ in range(20)]
    for f in fios:
        f.start()
    for f in fios:
        f.join()
    assert len(erros) == 19 and cat.nomes() == ["teste_eco"]


# parâmetros

def test_converte_e_ignora_o_que_nao_foi_declarado():
    vistos = []
    cat = Catalogo()
    cat.registrar(ferramenta(executar=lambda c, a: vistos.append(a) or Resultado("ok"), parametros=(
        Parametro("t", ""), Parametro("i", "", tipo="inteiro"), Parametro("n", "", tipo="numero"),
        Parametro("b", "", tipo="booleano"))))
    assert chamar(cat, "teste_eco", {"t": "  a  ", "i": "3", "n": 2, "b": "sim", "extra": "x"}).ok
    assert vistos == [{"t": "a", "i": 3, "n": 2.0, "b": True}]
    chamar(cat, "teste_eco", {"t": None})
    assert vistos[-1] == {"t": ""}


@pytest.mark.parametrize("args", [
    {}, {"t": ""}, {"t": ["a"]}, {"t": {"a": 1}}, {"t": "a" * 20001}, {"t": "a", "i": "três"},
    {"t": "a", "i": 2.5}, {"t": "a", "b": "talvez"}, {"t": "a", "n": "nan"}, ["nao", "e", "mapa"],
])
def test_parametros_invalidos_nao_executam(args):
    feitos = []
    cat = Catalogo()
    cat.registrar(ferramenta(executar=lambda c, a: feitos.append(a) or Resultado("ok"), parametros=(
        Parametro("t", "", obrigatorio=True), Parametro("i", "", tipo="inteiro"),
        Parametro("n", "", tipo="numero"), Parametro("b", "", tipo="booleano"))))
    r = chamar(cat, "teste_eco", args)
    assert not r.ok and r.codigo == "parametros" and feitos == []


# execução

def test_ferramenta_inexistente():
    r = chamar(Catalogo(), "formatar_disco")
    assert (r.ok, r.codigo, r.texto) == (False, "inexistente", "Essa função não existe.")


def test_requisito_ausente_e_como_inexistente():
    cat = Catalogo()
    cat.registrar(ferramenta(requisitos=("agenda",)))
    assert chamar(cat, "teste_eco", servicos=NS(agenda=None)).codigo == "inexistente"
    assert chamar(cat, "teste_eco", servicos=NS(agenda=object())).ok


@pytest.mark.parametrize("erro,codigo,texto", [
    (ErroFonte("sem fonte"), "fonte", "sem fonte"),
    (ErroIA("sem ia"), "ia", "sem ia"),
    (RuntimeError("segredo 123"), "falha", "Não consegui fazer isso agora."),
])
def test_falhas_viram_resultado_padrao(erro, codigo, texto):
    def falha(c, a):
        raise erro

    cat = Catalogo()
    cat.registrar(ferramenta(executar=falha))
    r = chamar(cat, "teste_eco")
    assert (r.ok, r.codigo, r.texto, r.erro) == (False, codigo, texto, erro)


def test_resposta_fora_do_contrato_vira_falha():
    cat = Catalogo()
    cat.registrar(ferramenta(executar=lambda c, a: "texto solto"))
    assert chamar(cat, "teste_eco").codigo == "falha"


def test_cancelamento_impede_e_atravessa():
    feitos = []
    cat = Catalogo()
    cat.registrar(ferramenta(executar=lambda c, a: feitos.append(1) or Resultado("ok")))
    evento = threading.Event()
    evento.set()
    cancelamento.usar(evento)
    try:
        with pytest.raises(cancelamento.Cancelada):
            chamar(cat, "teste_eco")
    finally:
        cancelamento.usar(threading.Event())
    assert feitos == []


def test_autorizacao_e_o_ponto_da_etapa_2b():
    feitos, vistos = [], []
    cat = Catalogo()
    cat.registrar(ferramenta(executar=lambda c, a: feitos.append(1) or Resultado("ok"), risco=Risco.ALTO))
    assert chamar(cat, "teste_eco").codigo == "negada"  # risco alto sem tela para confirmar (2B.1)
    cat.registrar(ferramenta("leve", executar=lambda c, a: feitos.append(1) or Resultado("ok")))
    assert chamar(cat, "leve").ok
    cat.autorizar = lambda f, args, ctx: vistos.append((f.risco, ctx.canal)) or "Não autorizado."
    r = chamar(cat, "teste_eco", canal="voz")
    assert (r.ok, r.codigo, r.texto) == (False, "negada", "Não autorizado.")
    assert feitos == [1] and vistos == [(Risco.ALTO, "voz")]


def test_politica_quebrada_nega():
    cat = Catalogo()
    cat.registrar(ferramenta())

    def quebrada(*a):
        raise RuntimeError

    cat.autorizar = quebrada
    assert chamar(cat, "teste_eco").codigo == "negada"


def test_auditoria_sem_conteudo():
    eventos = []
    cat = Catalogo()
    cat.registrar(ferramenta(parametros=(Parametro("t", ""),), risco=Risco.MEDIO))
    cat.observar(eventos.append)
    chamar(cat, "teste_eco", {"t": "segredo"}, canal="texto")
    chamar(cat, "inventada pelo modelo: segredo")
    assert [(e.ferramenta, e.ok, e.codigo, e.canal) for e in eventos] == [
        ("teste_eco", True, "", "texto"), ("desconhecida", False, "inexistente", "texto")]
    assert "segredo" not in repr(eventos) and eventos[0].risco is Risco.MEDIO


def test_observador_quebrado_nao_atrapalha():
    cat = Catalogo()
    cat.registrar(ferramenta())

    def quebrado(evento):
        raise RuntimeError

    cat.observar(quebrado)
    assert chamar(cat, "teste_eco").ok


# catálogo padrão

def test_todas_as_ferramentas_tem_contrato_completo():
    cat = catalogo_padrao()
    assert len(cat.nomes()) == 15
    for f in cat.listar():
        assert f.descricao and f.categoria and isinstance(f.risco, Risco) and f.protegida
        assert f.cancelamento in ("antes_do_efeito", "descarta_resultado", "nao")
        assert all(p.descricao for p in f.parametros)
        if f.altera:
            assert f.permissoes, f.nome


def test_quem_altera_por_padrao_fica_bloqueado_depois_da_internet():
    assert ferramenta(altera=True).bloqueada_apos_internet
    assert not ferramenta().bloqueada_apos_internet


def test_consultas_do_catalogo():
    cat = catalogo_padrao()
    assert {f.nome for f in cat.listar(categoria="agenda")} == {
        "marcar_compromisso", "listar_compromissos", "desmarcar_compromisso"}
    assert {f.nome for f in cat.listar(canal="voz")} == set(cat.nomes()) - {"definir_nome"}
    assert cat.por_acao_texto("tempo").nome == "previsao_do_tempo"
    assert cat.obter("ligar_acesso_remoto").confirmacao


# provedores

def test_o_mesmo_registro_serve_os_dois_formatos():
    cat = Catalogo()
    cat.registrar(ferramenta(parametros=(Parametro("n", "quantos", tipo="inteiro", obrigatorio=True),),
                             acao_texto="eco", instrucao_texto='- "eco": repete.', ordem_texto=1))
    gemini, = adaptadores.gemini_ao_vivo(cat)
    openai, = adaptadores.esquema_openai(cat)
    assert gemini["parameters"]["properties"]["n"] == {"type": "INTEGER", "description": "quantos"}
    assert openai["function"]["parameters"] == {
        "type": "object", "properties": {"n": {"type": "integer", "description": "quantos"}}, "required": ["n"]}
    assert gemini["name"] == openai["function"]["name"] == "teste_eco"
    assert adaptadores.instrucao_texto(cat) == '- "eco": repete.'


def test_ferramenta_nova_vale_no_texto_e_na_voz(tmp_path):
    from simao.voz import vivo
    from tests.test_conversa import IA, nova

    ia = IA({"acao": "dobro", "termo": "ab"})
    c, *_ = nova(tmp_path, ia)
    cat = catalogo_padrao()
    cat.registrar(ferramenta(
        "dobro", executar=lambda ctx, a: Resultado(a["valor"] * 2), parametros=(Parametro("valor", "o valor"),),
        acao_texto="dobro", termo_texto="valor", instrucao_texto='- "dobro": repete o termo.', ordem_texto=999))
    c.catalogo = cat
    assert c.responder("dobre ab").texto == "abab"
    assert '- "dobro": repete o termo.' in ia.chamadas[0][0][0]["content"]
    voz = vivo.Ferramentas(c)
    assert voz.executar("dobro", {"valor": "cd"}) == "cdcd"
    assert "dobro" in [d["name"] for d in adaptadores.gemini_ao_vivo(cat)]


def test_negada_tambem_nos_dois_canais(tmp_path):
    from simao.voz import vivo
    from tests.test_conversa import IA, nova

    c, *_ = nova(tmp_path, IA({"acao": "abrir_pasta", "termo": "docs"}))
    abertas = []
    c.abrir_pasta = abertas.append
    c.catalogo = catalogo_padrao()
    c.catalogo.autorizar = lambda f, args, ctx: "Não pode."
    assert c.responder("abra docs").texto == "Não pode."
    assert vivo.Ferramentas(c).executar("abrir_pasta", {"nome": "docs"}) == "Não pode."
    assert abertas == []
