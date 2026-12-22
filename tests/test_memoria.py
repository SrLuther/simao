import pytest

from simao.memoria import Memoria, sensivel


@pytest.mark.parametrize("texto", ["minha senha é abc123", "CPF 123.456.789-09",
                                   "cartão 4111 1111 1111 1111", "agência 1234 conta 56789-0"])
def test_sensivel(texto):
    assert sensivel(texto)


def test_nao_sensivel():
    assert not sensivel("gosta de café sem açúcar")


def test_persiste_e_apaga(tmp_path):
    m = Memoria(tmp_path)
    fato = m.adicionar("gosta de café")
    assert [f.texto for f in Memoria(tmp_path).listar()] == ["gosta de café"]
    m.apagar(fato.id)
    assert Memoria(tmp_path).listar() == []


def test_recusa_repetido_vazio_e_sensivel(tmp_path):
    m = Memoria(tmp_path)
    m.adicionar("Gosta de café")
    assert m.adicionar("gosta de café") is None
    assert m.adicionar("  ") is None
    assert m.adicionar("a senha do wifi é 1") is None
    assert len(m.listar()) == 1


def test_corrigir_e_apagar_tudo(tmp_path):
    m = Memoria(tmp_path)
    fato = m.adicionar("torce para o azul")
    m.corrigir(fato.id, "torce para o verde")
    assert Memoria(tmp_path).listar()[0].texto == "torce para o verde"
    m.apagar_tudo()
    assert Memoria(tmp_path).listar() == []


def test_arquivo_corrompido(tmp_path):
    (tmp_path / "memoria.json").write_text("nada", encoding="utf-8")
    assert Memoria(tmp_path).listar() == []
    assert (tmp_path / "memoria.json.bak").exists()


def test_prompt_respeita_limite_e_poe_recentes_primeiro(tmp_path):
    m = Memoria(tmp_path)
    for i in range(50):
        m.adicionar(f"fato número {i}")
    texto = m.para_prompt(100)
    assert len(texto) <= 100 and texto.startswith("- fato número 49")
