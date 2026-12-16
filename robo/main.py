import csv
import sys
from pathlib import Path

from config import configuracao as config
from modules.log_utils import configurar_logs
from modules.estado import Estado
from modules.lote import processar_lotes


RAIZ = Path(__file__).resolve().parent
REPO_RAIZ = RAIZ.parent
SAIDA = RAIZ / "saida"
SAIDA.mkdir(parents=True, exist_ok=True)
LOG = configurar_logs(SAIDA)
ESTADO = Estado(RAIZ / "estado" / "estado.json")


def mostrar_configuracao() -> None:
    nomes = [
        "BOT_NAME", "MAX_RETRIES", "TIMEOUT_SEGUNDOS", "MODO_PRODUCAO",
        "LIMITE_ALCADA", "LIMITE_MARKETING", "RA", "BASE_URL",
        "PORTAL_USUARIO", "EMAIL_REMETENTE", "EMAIL_DESTINATARIO",
        "SMTP_HOST", "SMTP_PORTA", "SMTP_USA_TLS",
    ]
    for nome in nomes:
        valor = getattr(config, nome)
        print(f"{nome}: {valor} ({type(valor).__name__})")
    for nome in ("ERP_TOKEN", "PORTAL_SENHA", "SMTP_USUARIO", "SMTP_SENHA"):
        valor = getattr(config, nome)
        mascarado = "****" if valor else ""
        print(f"{nome}: {mascarado} ({type(valor).__name__})")


def executar_lote() -> int:
    _, houve_falha = processar_lotes(REPO_RAIZ, config.LIMITE_ALCADA, config.LIMITE_MARKETING, LOG)
    return 1 if houve_falha else 0


def executar_catalogo() -> int:
    from modules.catalogo import raspar_catalogo

    produtos = raspar_catalogo(config.BASE_URL, config.RA, config.TIMEOUT_SEGUNDOS, LOG)
    destino = SAIDA / "catalogo.csv"
    with destino.open("w", encoding="utf-8", newline="") as arquivo:
        writer = csv.DictWriter(arquivo, fieldnames=["sku", "nome", "fornecedor", "preco", "em_promocao"])
        writer.writeheader()
        writer.writerows(produtos)
    print(f"{len(produtos)} produtos catalogados")
    return 0


def executar_faturas() -> int:
    from modules.faturas import gerar_relatorio

    gerar_relatorio(REPO_RAIZ, config.BASE_URL, config.TIMEOUT_SEGUNDOS, config.LIMITE_ALCADA, LOG)
    return 0


def executar_erp() -> int:
    from modules.erp import lancar_faturas

    resultados = lancar_faturas(
        REPO_RAIZ, config.BASE_URL, config.ERP_TOKEN, config.TIMEOUT_SEGUNDOS,
        config.MAX_RETRIES, ESTADO, LOG,
    )
    return 1 if any(item["status"] == "FALHA" for item in resultados) else 0


def executar_portal() -> int:
    from modules.portal import executar_portal

    _, _, houve_falha = executar_portal(
        config.BASE_URL, config.PORTAL_USUARIO, config.PORTAL_SENHA, config.RA,
        config.LIMITE_ALCADA, REPO_RAIZ, ESTADO, LOG,
    )
    return 1 if houve_falha else 0


def executar_email() -> int:
    from modules.email import enviar_email

    enviado = enviar_email(
        REPO_RAIZ, config.EMAIL_REMETENTE, config.EMAIL_DESTINATARIO,
        config.SMTP_HOST, config.SMTP_PORTA, config.SMTP_USA_TLS,
        config.SMTP_USUARIO, config.SMTP_SENHA, LOG,
    )
    return 0 if enviado else 1


def executar_desktop() -> int:
    from modules.desktop import lancar_desktop

    quantidade, falhas = lancar_desktop(REPO_RAIZ, ESTADO, LOG)
    print(f"{quantidade} registros lancados no ERP desktop; {falhas} falhas")
    return 1 if falhas else 0


def executar_tudo() -> int:
    houve_falha = False
    for funcao in (executar_lote, executar_catalogo, executar_faturas, executar_erp, executar_portal, executar_email):
        try:
            codigo = funcao()
            if codigo != 0:
                houve_falha = True
        except KeyboardInterrupt:
            LOG.warning("Execucao interrompida pelo usuario")
            return 130
        except Exception as exc:
            LOG.exception("Falha no fluxo %s: %s", funcao.__name__, exc)
            houve_falha = True
    return 1 if houve_falha else 0


def menu() -> int:
    opcoes = {
        "1": ("Configuracao", mostrar_configuracao),
        "2": ("Lotes", executar_lote),
        "3": ("ERP desktop", executar_desktop),
        "4": ("Catalogo", executar_catalogo),
        "5": ("Faturas", executar_faturas),
        "6": ("ERP API", executar_erp),
        "7": ("Portal", executar_portal),
        "8": ("Email", executar_email),
        "9": ("Tudo", executar_tudo),
    }
    while True:
        print("\nContaFacil BPO")
        for chave, (descricao, _) in opcoes.items():
            print(f"{chave} - {descricao}")
        print("0 - Sair")
        escolha = input("Escolha uma opcao: ").strip()
        if escolha == "0":
            return 0
        if escolha in opcoes:
            try:
                opcoes[escolha][1]()
            except KeyboardInterrupt:
                LOG.warning("Operacao interrompida")
            except Exception as exc:
                LOG.exception("Falha na opcao %s: %s", escolha, exc)
        else:
            print("Opcao invalida")


if __name__ == "__main__":
    try:
        if len(sys.argv) == 1:
            codigo = menu()
        else:
            acao = sys.argv[1]
            argumentos = sys.argv[2:]
            if "--limpar-estado" in argumentos:
                ESTADO.limpar()
            comandos = {
                "config": mostrar_configuracao,
                "lote": executar_lote,
                "desktop": executar_desktop,
                "catalogo": executar_catalogo,
                "faturas": executar_faturas,
                "erp": executar_erp,
                "portal": executar_portal,
                "email": executar_email,
                "tudo": executar_tudo,
            }
            codigo = comandos[acao]() if acao in comandos else (print("Comando desconhecido") or 2)
        raise SystemExit(codigo)
    except KeyboardInterrupt:
        LOG.warning("Execucao interrompida pelo usuario")
        raise SystemExit(130)
    except Exception as exc:
        LOG.exception("Falha nao tratada: %s", exc)
        raise SystemExit(1)