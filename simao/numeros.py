"""Números por extenso viram algarismos no chat, sem arredondar nada (a voz os lê de volta por extenso)."""
import re

_UNIDADES = ("zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze "
             "dezesseis dezessete dezoito dezenove").split()
_DEZENAS = "vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split()
_CENTENAS = ("cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos "
             "novecentos").split()
_VALORES = {p: i for i, p in enumerate(_UNIDADES)}
_VALORES.update({p: 20 + 10 * i for i, p in enumerate(_DEZENAS)})
_VALORES.update({p: 100 * (i + 1) for i, p in enumerate(_CENTENAS)})
_VALORES.update({"uma": 1, "duas": 2, "catorze": 14, "cem": 100})
_ESCALAS = {"mil": 1_000, "milhão": 1_000_000, "milhões": 1_000_000,
            "bilhão": 1_000_000_000, "bilhões": 1_000_000_000}
_PALAVRA = re.compile(r"\w+")
_CONTA = re.compile(r"\d\s*(?:[+*/×÷^]|%|-\s*\d|x\s*\d)|\b(?:calcul|some|soma|multipli|divid|subtra|raiz)"
                    r"|\bquanto\s+(?:é|dá|fica|são)\b", re.IGNORECASE)


def e_conta(pedido: str) -> bool:
    return bool(re.search(r"\d", pedido)) and bool(_CONTA.search(pedido))


def _cabe(grupo: int, valor: int) -> bool:
    """"e" só soma o que é menor: cento e vinte, vinte e três; "dois e três" são dois números."""
    if grupo % 100 == 0:
        return 0 < valor < 100
    return grupo % 10 == 0 and grupo % 100 >= 20 and 0 < valor < 10


def _inteiro(palavras, i):
    """(valor, próximo índice) do número que começa em `i`."""
    inicio, total, grupo, escala = i, 0, 0, 0
    while i < len(palavras):
        palavra, colada = palavras[i]
        if i > inicio and not colada:  # vírgula ou ponto separa dois números
            break
        com_e = i > inicio and palavra == "e"
        if com_e:
            if i + 1 >= len(palavras) or not palavras[i + 1][1]:
                break
            palavra = palavras[i + 1][0]
        if palavra in _ESCALAS and not com_e:
            multiplo = _ESCALAS[palavra]
            if escala and multiplo >= escala:
                break
            total, grupo, escala = total + (grupo or 1) * multiplo, 0, multiplo
        elif palavra in _VALORES:
            valor = _VALORES[palavra]
            if com_e:
                soma = _cabe(grupo, valor) if grupo else bool(total) and (valor < 100 or valor % 100 == 0)
                if not soma:
                    break
            elif i > inicio and (grupo or not total):  # sem "e", só depois de "mil" ou "milhão"
                break
            grupo += valor
        else:
            break
        i += 2 if com_e else 1
    return total + grupo, i


def em_algarismos(texto: str) -> str:
    achadas = list(_PALAVRA.finditer(texto))
    palavras = []
    for n, m in enumerate(achadas):  # "colada": só um espaço separa da anterior
        colada = n > 0 and texto[achadas[n - 1].end():m.start()] == " "
        palavras.append((m.group().casefold(), colada))
    saida, copiado, i = [], 0, 0
    while i < len(palavras):
        if palavras[i][0] not in _VALORES and palavras[i][0] != "mil":
            i += 1
            continue
        valor, fim = _inteiro(palavras, i)
        numero = str(valor)
        if (fim + 1 < len(palavras) and palavras[fim] == ("vírgula", True) and palavras[fim + 1][1]
                and palavras[fim + 1][0] in _VALORES):
            casas, fim = "", fim + 1
            while fim < len(palavras) and palavras[fim][1] and palavras[fim][0] in _VALORES:
                parte, fim = _inteiro(palavras, fim)
                casas += str(parte)
            numero += "," + casas
        meio = fim + 1 < len(palavras) and palavras[fim][0] == "e" and palavras[fim + 1][0] in ("meio", "meia")
        if not (meio or fim == i + 1 and palavras[i][0] in ("um", "uma")):  # "um" sozinho é artigo
            saida += [texto[copiado:achadas[i].start()], numero]
            copiado = achadas[fim - 1].end()
        i = fim
    return "".join(saida) + texto[copiado:]
