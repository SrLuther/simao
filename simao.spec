# pyinstaller simao.spec  ->  dist/Simao/Simao.exe
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

a = Analysis(["iniciar.py"],
             datas=[("assets", "assets"), *collect_data_files("faster_whisper")],
             binaries=collect_dynamic_libs("ctranslate2"),
             excludes=["pytest"])
exe = EXE(PYZ(a.pure), a.scripts, [], exclude_binaries=True, name="Simao",
          icon="assets/gato.ico", console=False)
COLLECT(exe, a.binaries, a.datas, name="Simao")
