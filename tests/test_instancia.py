import time

from simao import instancia


def test_so_a_primeira_copia_consegue():
    nome = "Simao-teste-unica"
    primeira = instancia.adquirir(nome)
    assert primeira
    assert instancia.adquirir(nome) is None
    instancia.soltar(primeira)
    outra = instancia.adquirir(nome)
    assert outra
    instancia.soltar(outra)


def test_a_segunda_pede_para_a_primeira_aparecer(app):
    pedidos = []
    servidor = instancia.atender("Simao-teste-atender", lambda: pedidos.append(1))
    assert instancia.chamar("Simao-teste-atender")
    fim = time.time() + 3
    while not pedidos and time.time() < fim:
        app.processEvents()
        time.sleep(0.01)
    servidor.close()
    assert pedidos


def test_chamar_sem_ninguem_nao_quebra(app):
    assert instancia.chamar("Simao-teste-ninguem") is False
