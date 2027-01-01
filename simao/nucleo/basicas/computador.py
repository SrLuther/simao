"""O que mexe neste computador: abrir pasta e o acesso remoto."""
from ...arquivos import pasta_de
from ..contrato import Ferramenta, Parametro, Resultado, Risco


def _abrir_pasta(ctx, args):
    texto = str(ctx.servicos.abrir_pasta(args.get("nome", "")))
    abriu = texto.startswith("Abri")  # "não achei" e "o Windows não deixou" não são conclusão
    return Resultado(texto, ok=abriu, codigo="" if abriu else "nao_abriu")


# como começam as respostas de remoto.py quando o pedido foi atendido
_FEITO = {"ligar": ("Liguei", "O acesso remoto está ligado"), "desligar": ("Desliguei", "O acesso remoto já"),
          "estado": ("O acesso remoto está",)}


def _remoto(acao: str):
    def executar(ctx, args):
        texto = str(ctx.servicos.remoto.pedir(acao))
        feito = texto.startswith(_FEITO[acao])
        return Resultado(texto, ok=feito, codigo="" if feito else "nao_concluiu")

    return executar


def _remoto_esta(situacao: str):
    def verificar(ctx, args):
        politica = getattr(ctx.servicos, "seguranca", None)
        if politica and not politica.permitido("servidores"):
            return None
        texto = str(ctx.servicos.remoto.pedir("estado"))
        if not texto.startswith("O acesso remoto está"):
            return None
        return texto.startswith(f"O acesso remoto está {situacao}")

    return verificar


ABRIR_PASTA = Ferramenta(
    "abrir_pasta", "Abrir uma pasta do computador", "computador", _abrir_pasta,
    parametros=(Parametro("nome", "nome ou caminho da pasta"),),
    risco=Risco.MEDIO, altera=True, permissoes=("ler_arquivos", "executar_programas"),
    cancelamento="antes_do_efeito", alvo=pasta_de, alvo_param="nome",
    impacto="Abre a pasta numa janela do gerenciador de arquivos. Não cria, altera nem apaga nada.",
    protegida=True, acao_texto="abrir_pasta", termo_texto="nome", exige_termo=True, ordem_texto=70,
    instrucao_texto=('- "abrir_pasta": o usuário pede para abrir uma pasta do computador; '
                     '"termo" é o nome ou o caminho.'))

# os prazos cobrem a espera pela confirmação na tela e a lentidão do programa
LIGAR = Ferramenta(
    "ligar_acesso_remoto", "Ligar o acesso remoto a este computador; só se o usuário pedir", "acesso_remoto",
    _remoto("ligar"), risco=Risco.ALTO, altera=True, permissoes=("servidores", "executar_programas"),
    requisitos=("tailremote",),
    confirmacao=True, prazo_s=240.0, cancelamento="antes_do_efeito", protegida=True, verificar=_remoto_esta("ligado"),
    acao_texto="ligar_remoto", exige_no_pedido="remot",
    recusa_sem_pedido='Para isso, peça "ligar o acesso remoto".', ordem_texto=80,
    instrucao_texto="""\
- "ligar_remoto", "desligar_remoto", "estado_remoto": o usuário pede para ligar ou desligar o acesso
  remoto a este computador, ou pergunta se está ligado.""")  # uma linha só para as três

DESLIGAR = Ferramenta(
    "desligar_acesso_remoto", "Desligar o acesso remoto", "acesso_remoto", _remoto("desligar"),
    risco=Risco.BAIXO, altera=True, permissoes=("remoto.desligar",), requisitos=("tailremote",), prazo_s=120.0,
    cancelamento="antes_do_efeito", protegida=True, verificar=_remoto_esta("desligado"),
    bloqueia_apos_internet=False,  # desligar é sempre permitido
    acao_texto="desligar_remoto", ordem_texto=81)

ESTADO = Ferramenta(
    "estado_acesso_remoto", "Dizer se o acesso remoto está ligado e o endereço", "acesso_remoto",
    _remoto("estado"), permissoes=("servidores", "executar_programas"), requisitos=("tailremote",), prazo_s=70.0,
    protegida=True, acao_texto="estado_remoto", ordem_texto=82)
