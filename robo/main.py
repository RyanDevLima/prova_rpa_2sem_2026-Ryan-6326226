import sys

acao = sys.argv[1] if len(sys.argv) > 1 else ""

if acao == "config":
    import config.configuracao as config

    print("LIMITE_ALCADA:", config.LIMITE_ALCADA, type(config.LIMITE_ALCADA).__name__)
    print("LIMITE_MARKETING:", config.LIMITE_MARKETING, type(config.LIMITE_MARKETING).__name__)
    print("MODO_PRODUCAO:", config.MODO_PRODUCAO, type(config.MODO_PRODUCAO).__name__)
    print("ERP_TOKEN: ****", type(config.ERP_TOKEN).__name__)
    print("TIMEOUT_SEGUNDOS:", config.TIMEOUT_SEGUNDOS, type(config.TIMEOUT_SEGUNDOS).__name__)
    print("MAX_RETRIES:", config.MAX_RETRIES, type(config.MAX_RETRIES).__name__)
    print("bot:", config.bot, type(config.bot).__name__)
else:
    print("Ação desconhecida")