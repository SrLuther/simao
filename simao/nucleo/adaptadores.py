"""Traduz o registro para o formato de cada provedor. Provedor novo é uma função nova aqui."""
_TIPOS_JSON = {"texto": "string", "inteiro": "integer", "numero": "number", "booleano": "boolean"}


def _esquema(ferramenta, tipo, objeto: str) -> dict:
    esquema = {"type": objeto, "properties": {
        p.nome: {"type": tipo(_TIPOS_JSON[p.tipo]), "description": p.descricao} for p in ferramenta.parametros}}
    obrigatorios = [p.nome for p in ferramenta.parametros if p.obrigatorio]
    if obrigatorios:
        esquema["required"] = obrigatorios
    return esquema


def gemini_ao_vivo(catalogo) -> list[dict]:
    """function_declarations da API Live do Gemini, usadas na conversa por voz."""
    declaracoes = []
    for f in catalogo.listar(canal="voz"):
        d = {"name": f.nome, "description": f.descricao, "behavior": "BLOCKING"}
        if f.parametros:
            d["parameters"] = _esquema(f, str.upper, "OBJECT")
        declaracoes.append(d)
    return declaracoes


def esquema_openai(catalogo) -> list[dict]:
    """Formato "tools" compatível com OpenAI (Nvidia e outros). Ainda não usado pelo Simão: a
    conversa por texto pede as ações pela instrução escrita."""
    return [{"type": "function", "function": {
        "name": f.nome, "description": f.descricao, "parameters": _esquema(f, str, "object")}}
        for f in catalogo.listar(canal="voz")]


def instrucao_texto(catalogo) -> str:
    """A lista de ações que vai na instrução da conversa por texto."""
    ferramentas = sorted(catalogo.listar(canal="texto"), key=lambda f: f.ordem_texto)
    return "\n".join(f.instrucao_texto for f in ferramentas if f.instrucao_texto)
