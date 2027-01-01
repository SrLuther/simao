"""Etapa 2D: estados visuais, personagem, preferências e sons."""
import hashlib
import json
from pathlib import Path

import pytest
from PySide6.QtGui import QColor

from simao.visual import estados, preferencias
from simao.visual.estados import Estados
from simao.visual.pantera import REFERENCIA, Pantera

HASH = "e47ae07970209eda7b15e52e1f969f782718ddac86d29d74b9180139d408533b"


def test_a_referencia_viaja_com_o_programa_e_e_a_do_dono():
    assert hashlib.sha256(REFERENCIA.read_bytes()).hexdigest() == HASH
    assert REFERENCIA.is_relative_to(Path(__file__).parents[1] / "assets")
    for fonte in (Path(__file__).parents[1] / "simao").rglob("*.py"):
        assert "Pantera geométrica" not in fonte.read_text(encoding="utf-8"), fonte  # o caminho do dono


# estados

def test_os_14_estados_tem_texto_cor_e_prioridade():
    assert len(estados.ESTADOS) == 14 and set(estados.PRIORIDADE) == set(estados.ESTADOS)
    for nome, a in estados.ESTADOS.items():
        assert a.rotulo and QColor(a.cor).isValid(), nome


def test_prioridade_entre_estados_simultaneos():
    e = Estados()
    assert e.atual(0) == "repouso"
    e.atualizar({"mudo": True, "raciocinando": True, "falando": True, "autorizacao": True})
    assert e.atual(0) == "autorizacao"
    e.atualizar({"mudo": True, "raciocinando": True, "falando": True})
    assert e.atual(0) == "falando"
    e.atualizar({"mudo": True})
    assert e.atual(0) == "mudo"


def test_eventos_passam_sozinhos_e_falha_vence_o_que_esta_rodando():
    e = Estados()
    e.atualizar({"executando": True})
    e.evento("falha", 4, agora=10)
    assert e.atual(12) == "falha" and e.atual(14.1) == "executando"
    e.atualizar({})
    e.evento("concluido", 2, agora=20)
    assert e.atual(21) == "concluido" and e.atual(23) == "repouso"


def test_estado_persistente_acaba_quando_o_fato_acaba():
    e = Estados()
    e.atualizar({"ouvindo": True})
    e.atualizar({"ouvindo": False})
    assert e.atual(0) == "repouso"


def test_estado_desconhecido_e_recusado():
    with pytest.raises(KeyError):
        Estados().atualizar({"sonhando": True})


# preferências

def test_preferencias_vao_e_voltam_e_arquivo_estragado_vira_padrao(tmp_path):
    p = preferencias.Visual()
    p.intensidade, p.perfil, p.cores = 0.5, "economico", {"ouvindo": "#ff0000"}
    p.salvar(tmp_path / "visual.json")
    q = preferencias.Visual.carregar(tmp_path / "visual.json")
    assert (q.intensidade, q.perfil, q.cores) == (0.5, "economico", {"ouvindo": "#ff0000"})
    (tmp_path / "visual.json").write_text(json.dumps(
        {"intensidade": 9, "perfil": "turbo", "cores": {"ouvindo": "nada", "x": "#000000"}, "volume": "alto"}))
    r = preferencias.Visual.carregar(tmp_path / "visual.json")
    assert (r.intensidade, r.perfil, r.cores, r.volume) == (1.0, "equilibrado", {}, 0.5)
    r.restaurar()
    assert r == preferencias.Visual()


def test_quadros_por_segundo_de_cada_perfil():
    fps = [preferencias.Visual(perfil=p).fps for p in ("economico", "equilibrado", "imersivo")]
    assert fps == [10, 30, 60]


# personagem

def olho(p: Pantera) -> QColor:
    """A cor no centro da íris esquerda, como sai na tela."""
    imagem = p.grab().toImage()
    ponto = p.para_tela(761, 424)  # na íris, ao lado da pupila
    return imagem.pixelColor(int(ponto.x()), int(ponto.y()))


def pantera(app, **prefs) -> Pantera:
    p = Pantera(preferencias.Visual(**prefs))
    p.resize(372, 400)
    return p


def assentar(p, segundos=3.0):
    for _ in range(int(segundos * 20)):
        p.passo(0.05)


def test_o_rosto_e_escuro_e_os_olhos_acendem_sozinhos(app):
    p = pantera(app, animacoes=False)
    p.definir("repouso")
    apagado, testa = olho(p), p.grab().toImage().pixelColor(int(p.para_tela(800, 320).x()),
                                                            int(p.para_tela(800, 320).y()))
    p.definir("ouvindo")
    aceso, depois = olho(p), p.grab().toImage().pixelColor(int(p.para_tela(800, 320).x()),
                                                           int(p.para_tela(800, 320).y()))
    assert aceso.blue() > apagado.blue() + 80 and aceso.blue() > aceso.red()
    assert testa == depois and testa.value() < 90  # o rosto não muda de cor


def test_a_cor_muda_aos_poucos_e_respeita_intensidade_e_cor_do_dono(app):
    p = pantera(app, perfil="equilibrado")
    p.definir("repouso")
    assentar(p)
    p.definir("executando")
    p.passo(0.05)
    meio = QColor(p.cor_olhos)
    assentar(p)
    assert meio != p.cor_olhos and p.cor_olhos.green() > p.cor_olhos.red()
    fraco = pantera(app, animacoes=False, intensidade=0.3)
    fraco.definir("ouvindo")
    forte = pantera(app, animacoes=False, cores={"ouvindo": "#ff2020"})
    forte.definir("ouvindo")
    assert olho(fraco).blue() < 120 and olho(forte).red() > olho(forte).blue()


def test_ao_falar_a_luz_segue_o_volume_e_para_quando_o_som_para(app):
    p = pantera(app, animacoes=True)
    p.definir("falando", 0.0)
    assentar(p)
    baixo = p.brilho
    for _ in range(20):
        p.definir("falando", 0.3)
        p.passo(0.05)
    alto = p.brilho
    p.definir("repouso", 0.0)
    assentar(p, 1.0)
    assert alto > baixo + 0.2 and p.brilho < baixo


def test_o_relogio_so_corre_quando_precisa(app):
    p = pantera(app, perfil="equilibrado")
    p.definir("ouvindo")
    assert not p.relogio.isActive()  # janela escondida
    p.show()
    assert p.relogio.isActive() and p.relogio.interval() == 33
    p.hide()
    assert not p.relogio.isActive()
    p.prefs.animacoes = False
    p.show()
    assert not p.relogio.isActive()
    p.close()


def test_movimento_reduzido_nao_pulsa_nem_pisca(app):
    p = pantera(app, movimento_reduzido=True)
    p.definir("ouvindo")
    valores = set()
    for _ in range(200):
        p.passo(0.05)
        valores.add((round(p.brilho, 3), p.palpebra))
    assert len({b for b, _ in list(valores)[-1:]}) == 1 and {f for _, f in valores} == {0.0}


def test_pisca_de_vez_em_quando(app):
    p = pantera(app)
    p.definir("repouso")
    piscou = False
    for _ in range(600):
        p.passo(0.05)
        piscou |= p.palpebra > 0.5
    assert piscou


def test_economico_nao_pisca_nem_pulsa(app):
    p = pantera(app, perfil="economico")
    p.definir("ouvindo")
    assentar(p)
    antes = (p.brilho, p.palpebra)
    for _ in range(100):
        p.passo(0.1)
        assert (p.brilho, p.palpebra) == antes


def test_relogio_da_animacao_usa_o_tempo_que_passou_de_verdade(app, monkeypatch):
    """O relógio comum do Windows atrasava o quadro de 33 ms para 47 ms e a animação ficava lenta."""
    from PySide6.QtCore import Qt

    from simao.visual import pantera

    agora = [100.0]
    monkeypatch.setattr(pantera.time, "monotonic", lambda: agora[0])
    p = pantera.Pantera()
    p.show()
    passos = []
    monkeypatch.setattr(p, "passo", passos.append)
    agora[0] += 0.047
    p.relogio.timeout.emit()
    assert passos == [pytest.approx(0.047)]
    assert p.relogio.timerType() == Qt.PreciseTimer
    p.close()
