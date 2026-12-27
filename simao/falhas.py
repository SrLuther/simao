"""Que tipo de falha foi, e o que dizer para a pessoa em cada uma."""


class ErroAudio(Exception):
    def __init__(self, dispositivo: str):  # "microfone" | "som"
        super().__init__(dispositivo)
        self.dispositivo = dispositivo


class SemResposta(Exception):
    """A pessoa falou e o modelo não reagiu."""


MENSAGENS = {
    "internet": "Não consegui manter a conversa: parece que a internet caiu. Confira a conexão ou use o botão Falar.",
    "cota": "Atingi o limite de uso gratuito do Gemini. Tente mais tarde; o botão Falar continua funcionando.",
    "chave": "A chave do Gemini foi recusada. Confira em Configurações, no botão Testar.",
    "modelo": "O Google não está oferecendo o modelo de conversa ao vivo. Use o botão Falar.",
    "servico": "O serviço do Gemini está com problema agora. Tente daqui a pouco ou use o botão Falar.",
    "microfone": "Não consegui usar o microfone. Veja se ele está ligado e se o Windows permite o acesso.",
    "som": "Não consegui usar o som. Confira o alto-falante ou o fone.",
    "sem_resposta": "O Gemini parou de responder. Encerrei a conversa; você pode tentar de novo.",
    "outro": "Não consegui manter a conversa ao vivo. Use o botão Falar.",
}
_QUEDAS = {1001, 1006, 1011, 1012, 1013}  # códigos de conexão fechada
_DE_REDE = ("ConnectionClosed", "ConnectError", "ConnectTimeout", "ReadTimeout", "LocalEntryNotFoundError")


def tipo(erro: BaseException) -> str:
    if isinstance(erro, ErroAudio):
        return erro.dispositivo
    if isinstance(erro, SemResposta):
        return "sem_resposta"
    codigo = getattr(erro, "code", None) or getattr(erro, "status_code", None)
    texto = str(erro).lower()
    if codigo in (401, 403) or any(t in texto for t in (
            "api key not valid", "api_key_invalid", "api key expired", "permission_denied", "unauthenticated")):
        return "chave"
    if codigo == 429 or any(t in texto for t in ("quota", "resource_exhausted", "rate limit")):
        return "cota"
    if codigo == 404 or "is not found" in texto or "not supported for" in texto:
        return "modelo"
    if isinstance(codigo, int) and 500 <= codigo < 600:
        return "servico"
    if (isinstance(erro, (OSError, TimeoutError)) or codigo in _QUEDAS
            or any(c.__name__.startswith(_DE_REDE) for c in type(erro).__mro__)):
        return "internet"
    return "outro"


def mensagem(qual: str) -> str:
    return MENSAGENS.get(qual, MENSAGENS["outro"])


def mensagem_da_escuta(erro: BaseException) -> str:
    """Botão Falar e chamado."""
    if type(erro).__name__ == "PortAudioError":
        return mensagem("microfone") + " Você ainda pode escrever."
    if tipo(erro) == "internet":
        return ("Não consegui baixar o reconhecimento de voz. Confira a internet. "
                "Você ainda pode escrever.")
    return "Não consegui usar o reconhecimento de voz. Você ainda pode escrever."
