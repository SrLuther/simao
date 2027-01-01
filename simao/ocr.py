"""Texto de uma imagem, pelo OCR que já vem no Windows. Nada é gravado nem sai do computador.

O Windows só expõe esse OCR por WinRT; o PowerShell alcança sem acrescentar dependência. A imagem
vai pela entrada do processo, em base64, e o texto volta do mesmo jeito (os acentos não se perdem).
"""
import base64
import json
import re
import subprocess

PRAZO = 20  # segundos
PRAZO_INSTALAR = 1800  # o Windows baixa o pacote; em conexão lenta leva minutos
# os que o botão sabe instalar; fora daqui, o caminho é o das Configurações do Windows
PACOTES = {"en-US": "Inglês", "es-ES": "Espanhol", "fr-FR": "Francês", "de-DE": "Alemão",
           "it-IT": "Italiano", "pl-PL": "Polonês", "tr-TR": "Turco", "ru-RU": "Russo",
           "zh-CN": "Chinês (simplificado)", "ja-JP": "Japonês", "ko-KR": "Coreano", "ar-SA": "Árabe"}
_CANCELADO, _SEM_PACOTE = 1223, 2
_IDIOMA = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*")

_PREPARO = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
"""

_LER = _PREPARO + r"""
[void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Globalization.Language,Windows.Foundation,ContentType=WindowsRuntime]
$como = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Esperar($operacao, [type]$tipo) {
    $tarefa = $como.MakeGenericMethod($tipo).Invoke($null, @($operacao)); $tarefa.Wait(); $tarefa.Result
}
$motor = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('IDIOMA'))
if (-not $motor) { '{"erro": "sem_idioma"}'; exit }
$bytes = [Convert]::FromBase64String([Console]::In.ReadToEnd())
$fluxo = [Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
$entrada = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForWrite($fluxo)
$entrada.Write($bytes, 0, $bytes.Length)
$entrada.Flush()
$fluxo.Seek(0)
$leitor = Esperar ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($fluxo)) `
    ([Windows.Graphics.Imaging.BitmapDecoder])
$figura = Esperar ($leitor.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$lido = Esperar ($motor.RecognizeAsync($figura)) ([Windows.Media.Ocr.OcrResult])
$linhas = ($lido.Lines | ForEach-Object { $_.Text }) -join "`n"
@{ texto = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($linhas)) } | ConvertTo-Json -Compress
"""

_IDIOMAS = _PREPARO + "[Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object LanguageTag"


_COM_ADMINISTRADOR = r"""
$ErrorActionPreference = 'Stop'
try {
    $p = Get-WindowsCapability -Online -Name 'Language.OCR~~~IDIOMA~*'
    if (-not $p) { exit 2 }
    if ($p.State -ne 'Installed') { $p | Add-WindowsCapability -Online | Out-Null }
    exit 0
} catch { exit 1 }
"""

# o Windows mostra a pergunta de administrador; recusar (ou não poder elevar) vira 1223
_ELEVAR = r"""
try {
    $p = Start-Process powershell.exe -Verb RunAs -WindowStyle Hidden -Wait -PassThru -ArgumentList `
        '-NoProfile', '-NonInteractive', '-EncodedCommand', 'COMANDO'
} catch { exit 1223 }
exit $p.ExitCode
"""


class ErroOCR(Exception):
    pass


def _codificar(script: str) -> str:
    return base64.b64encode(script.encode("utf-16-le")).decode()


def _executar(script: str, entrada: bytes, rodar, prazo: int):
    try:
        return rodar(["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", _codificar(script)],
                     input=entrada, capture_output=True, timeout=prazo,
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired as erro:
        raise ErroOCR("O Windows demorou demais para responder.") from erro
    except OSError as erro:
        raise ErroOCR("Não consegui chamar o PowerShell do Windows.") from erro


def instalar(idioma: str, rodar=subprocess.run):
    """Instala o pacote de leitura de um idioma da lista. Só roda se o dono confirmar no Windows."""
    if idioma not in PACOTES:
        raise ErroOCR("Não sei instalar esse idioma.")
    dentro = _codificar(_COM_ADMINISTRADOR.replace("IDIOMA", idioma))
    codigo = _executar(_ELEVAR.replace("COMANDO", dentro), b"", rodar, PRAZO_INSTALAR).returncode
    if codigo == _CANCELADO:
        raise ErroOCR("Instalação cancelada: o Windows não recebeu a confirmação de administrador.")
    if codigo == _SEM_PACOTE:
        raise ErroOCR("Este Windows não oferece pacote de leitura para esse idioma.")
    if codigo != 0:
        raise ErroOCR("Não consegui instalar. Confira a internet e o Windows Update, ou instale pelo "
                      "caminho manual abaixo.")


def _powershell(script: str, entrada: bytes, rodar) -> bytes:
    r = _executar(script, entrada, rodar, PRAZO)
    if r.returncode != 0:
        raise ErroOCR("A leitura de texto do Windows falhou.")
    return r.stdout


def idiomas(rodar=subprocess.run) -> list[str]:
    """Os idiomas que este Windows sabe ler. Lista vazia se não der para saber."""
    try:
        saida = _powershell(_IDIOMAS, b"", rodar)
    except ErroOCR:
        return []
    linhas = saida.decode("ascii", "replace").split()
    return [linha for linha in linhas if _IDIOMA.fullmatch(linha)]


def reconhecer(png: bytes, idioma: str, rodar=subprocess.run) -> str:
    if not _IDIOMA.fullmatch(idioma or ""):
        raise ErroOCR("Idioma de leitura inválido.")
    saida = _powershell(_LER.replace("IDIOMA", idioma), base64.b64encode(png), rodar)
    try:
        dados = json.loads(saida.decode("ascii", "replace"))
        if dados.get("erro") == "sem_idioma":
            raise ErroOCR(f"O Windows não tem o pacote de leitura de {idioma}.")
        return base64.b64decode(dados["texto"]).decode("utf-8").strip()
    except (ValueError, KeyError, AttributeError) as erro:
        raise ErroOCR("A leitura de texto do Windows devolveu algo que não entendi.") from erro
