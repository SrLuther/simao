"""Cores e estilo dos temas claro e escuro."""
from string import Template

TEMAS = {
    "claro": dict(fundo="#f7f8fc", lateral="#ffffff", cartao="#ffffff", texto="#171a26",
                  suave="#7a8095", borda="#e6e8f2", link="#5b4bd6"),
    "escuro": dict(fundo="#12141f", lateral="#171a28", cartao="#1d2131", texto="#eef0fa",
                   suave="#8b91a8", borda="#2a2f45", link="#8fb8ff"),
}
_DEGRADE = "qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #7c5cff,stop:1 #3aa0ff)"

_ESTILO = Template("""
QWidget { background: $fundo; color: $texto; font-family: "Segoe UI Variable", "Segoe UI"; font-size: 14px; }
QFrame#lateral, QFrame#lateral QLabel { background: $lateral; }
QFrame#lateral { border-right: 1px solid $borda; }
QLabel#nome { font-size: 24px; font-weight: 600; }
QLabel#suave { color: $suave; font-size: 12px; }
QLabel#hora { font-size: 38px; font-weight: 200; }
QLabel#doSimao { background: $cartao; border: 1px solid $borda; border-radius: 16px; padding: 11px 15px; }
QLabel#doUsuario { background: $degrade; color: white; border-radius: 16px; padding: 11px 15px; }
QLineEdit, QComboBox, QListWidget { background: $cartao; border: 1px solid $borda; border-radius: 12px; padding: 8px 12px; }
QLineEdit#campo { border-radius: 21px; padding: 11px 18px; }
QPushButton { background: $cartao; border: 1px solid $borda; border-radius: 15px; padding: 7px 14px; }
QPushButton:hover { border-color: #7c5cff; }
QPushButton:checked { background: $degrade; color: white; border: none; }
QPushButton#principal { background: $degrade; color: white; border: none; border-radius: 18px; padding: 10px 20px; }
QPushButton#principal:disabled { background: $borda; color: $suave; }
QScrollArea { border: none; }
""")


def cores(tema: str) -> dict:
    return TEMAS.get(tema, TEMAS["claro"])


def estilo(tema: str) -> str:
    return _ESTILO.substitute(cores(tema), degrade=_DEGRADE)
