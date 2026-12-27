"""Grava os avisos com a voz Maria do próprio Windows (uma vez; não usa internet)."""
import base64
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from simao.voz.avisos import TEXTOS, caminho  # noqa: E402

ROTEIRO = """
Add-Type -AssemblyName System.Speech
$voz = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voz.SelectVoice('Microsoft Maria Desktop')
$formato = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(24000, 'Sixteen', 'Mono')
foreach ($a in ([Console]::In.ReadToEnd() | ConvertFrom-Json)) {
    $voz.SetOutputToWaveFile($a.arquivo, $formato)
    $voz.Speak($a.texto)
}
$voz.Dispose()
"""

caminho("x").parent.mkdir(parents=True, exist_ok=True)
pedido = json.dumps([{"arquivo": str(caminho(n)), "texto": t} for n, t in TEXTOS.items()])  # só ASCII
subprocess.run(["powershell", "-NoProfile", "-EncodedCommand",
                base64.b64encode(ROTEIRO.encode("utf-16-le")).decode()], input=pedido, text=True, check=True)
