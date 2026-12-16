import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env")


def _int(nome: str, padrao: int) -> int:
    return int(os.getenv(nome, str(padrao)))


def _float(nome: str, padrao: float) -> float:
    return float(os.getenv(nome, str(padrao)))


def _bool(nome: str, padrao: bool = False) -> bool:
    texto = os.getenv(nome, str(padrao)).strip().lower()
    if texto not in {"true", "false"}:
        raise ValueError(f"{nome} deve ser 'true' ou 'false'.")
    return texto == "true"


BOT_NAME = os.getenv("BOT_NAME", "Robo")
bot = BOT_NAME
MAX_RETRIES = _int("MAX_RETRIES", 3)
TIMEOUT_SEGUNDOS = _float("TIMEOUT_SEGUNDOS", 30.0)
MODO_PRODUCAO = _bool("MODO_PRODUCAO", False)
ERP_TOKEN = os.getenv("ERP_TOKEN", "")
PORTAL_USUARIO = os.getenv("PORTAL_USUARIO", "robo.contas")
PORTAL_SENHA = os.getenv("PORTAL_SENHA", "Rpa@2026")
LIMITE_ALCADA = _float("LIMITE_ALCADA", 10000.00)
LIMITE_MARKETING = _float("LIMITE_MARKETING", 5000.00)
RA = os.getenv("RA", "6326226")
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
EMAIL_REMETENTE = os.getenv("EMAIL_REMETENTE", "rpa.contas@contafacil.local")
EMAIL_DESTINATARIO = os.getenv("EMAIL_DESTINATARIO", "gestor@contafacil.local")
SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
SMTP_PORTA = _int("SMTP_PORTA", 1025)
SMTP_USA_TLS = _bool("SMTP_USA_TLS", False)
SMTP_USUARIO = os.getenv("SMTP_USUARIO", "")
SMTP_SENHA = os.getenv("SMTP_SENHA", "")
