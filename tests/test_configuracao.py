from simao.configuracao import Config, carregar, salvar


def test_salva_e_recarrega(tmp_path):
    salvar(Config(nome_usuario="Ana", provedor_preferido="gemini"), tmp_path)
    c = carregar(tmp_path)
    assert (c.nome_usuario, c.provedor_preferido) == ("Ana", "gemini")


def test_padroes(tmp_path):
    c = carregar(tmp_path)
    assert c.chamado_ligado is False and c.iniciar_com_windows is False


def test_corrompido_vira_bak(tmp_path):
    (tmp_path / "config.json").write_text("{quebrado", encoding="utf-8")
    assert carregar(tmp_path) == Config()
    assert (tmp_path / "config.json.bak").exists()
