import pytest

from simao.voz.escuta import separar_chamado


@pytest.mark.parametrize("texto,esperado", [
    ("Simão, que horas são?", "que horas são?"),
    ("simao", ""),
    ("Simão!", ""),
    ("o Simão é legal", None),
    ("Simãozinho chegou", None),
    ("Olá, Simão", "Olá, Simão"),
    ("que horas são", None),
])
def test_separar_chamado(texto, esperado):
    assert separar_chamado(texto) == esperado
