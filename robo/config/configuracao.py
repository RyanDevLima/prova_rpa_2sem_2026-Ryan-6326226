import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

bot = os.getenv('BOT_NAME', 'Robo')

MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
TIMEOUT_SEGUNDOS = float(os.getenv('TIMEOUT_SEGUNDOS', '30'))

MODO_PRODUCAO = os.getenv('MODO_PRODUCAO', 'false')
if MODO_PRODUCAO == "true":
    MODO_PRODUCAO = True
elif MODO_PRODUCAO == "false":
    MODO_PRODUCAO = False
else:
    raise ValueError("MODO_PRODUCAO deve ser 'true' ou 'false'.")

ERP_TOKEN = os.getenv('ERP_TOKEN', '')
if not ERP_TOKEN:
    raise ValueError("ERP_TOKEN não pode estar vazio. Por favor, defina a variável de ambiente ERP_TOKEN.")

LIMITE_ALCADA = float(os.getenv('LIMITE_ALCADA', '10000.00'))
LIMITE_MARKETING = float(os.getenv('LIMITE_MARKETING', '5000.00'))

RA = os.getenv('RA', 'seu_ra_aqui')
