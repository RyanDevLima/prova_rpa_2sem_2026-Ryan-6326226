import csv
import logging
import smtplib
from email.message import EmailMessage
from pathlib import Path


def _contar_csv(caminho: Path, campo: str | None = None) -> dict[str, int]:
    if not caminho.exists():
        return {}
    with caminho.open("r", encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    if campo is None:
        return {"total": len(linhas)}
    contagem: dict[str, int] = {}
    for linha in linhas:
        chave = linha.get(campo, "")
        contagem[chave] = contagem.get(chave, 0) + 1
    return contagem


def enviar_email(
    raiz: Path,
    remetente: str,
    destinatario: str,
    host: str,
    porta: int,
    usa_tls: bool,
    usuario: str,
    senha: str,
    logger: logging.Logger,
) -> bool:
    saida = raiz / "robo" / "saida"
    lote = _contar_csv(saida / "lote_resultado.csv", "status")
    lancamentos = _contar_csv(saida / "lancamentos_erp.csv", "status")
    portal = _contar_csv(saida / "portal_aprovacoes.csv", "status")
    catalogo = _contar_csv(saida / "catalogo.csv")

    pendentes = 0
    anomalias = 0
    import pandas as pd
    relatorio = saida / "relatorio_faturas.xlsx"
    if not relatorio.exists():
        logger.error("Relatorio de faturas ausente; e-mail nao enviado")
        return False
    pendentes = len(pd.read_excel(relatorio, sheet_name="pendencias"))
    anomalias = len(pd.read_excel(relatorio, sheet_name="anomalias"))

    mensagem = EmailMessage()
    mensagem["From"] = remetente
    mensagem["To"] = destinatario
    mensagem["Subject"] = "[RPA ContaFacil] Resumo da execucao"
    mensagem.set_content(
        "Resumo da execucao do robô ContaFacil\n\n"
        f"Pagamentos por status: {lote}\n"
        f"Faturas lancadas: {lancamentos.get('LANCADO', 0)}\n"
        f"Faturas ja lancadas: {lancamentos.get('JA_LANCADO', 0)}\n"
        f"Faturas pendentes: {pendentes}\n"
        f"Faturas com anomalias: {anomalias}\n"
        f"Aprovacoes no portal: {portal}\n"
        f"Produtos no catalogo: {catalogo.get('total', 0)}\n"
    )
    mensagem.add_attachment(
        relatorio.read_bytes(),
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="relatorio_faturas.xlsx",
    )

    try:
        with smtplib.SMTP(host, porta, timeout=30) as smtp:
            if usa_tls:
                smtp.starttls()
            if usuario:
                smtp.login(usuario, senha)
            smtp.send_message(mensagem)
        logger.info("Resumo da execucao enviado")
        return True
    except Exception as exc:
        logger.error("Falha ao enviar e-mail: %s", exc)
        return False
