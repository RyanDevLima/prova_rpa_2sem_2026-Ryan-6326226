import csv
import logging
import queue
import threading
import time
from pathlib import Path
from typing import Any

import requests

from modules.estado import Estado


def lancar_faturas(
    raiz: Path,
    base_url: str,
    token: str,
    timeout: float,
    max_retries: int,
    estado: Estado,
    logger: logging.Logger,
) -> list[dict[str, str | int]]:
    import pandas as pd

    arquivo = raiz / "robo" / "saida" / "relatorio_faturas.xlsx"
    if not arquivo.exists():
        mensagem = "Relatorio de faturas nao encontrado"
        logger.error(mensagem)
        raise FileNotFoundError(mensagem)
    faturas: list[dict[str, Any]] = pd.read_excel(
        arquivo, sheet_name="faturas"
    ).to_dict("records")
    filas: queue.Queue[dict[str, Any] | None] = queue.Queue()
    resultados: dict[str, dict[str, str | int]] = {}
    trava = threading.Lock()

    def enviar(fatura: dict[str, Any]) -> dict[str, str | int]:
        numero = str(fatura["numero"])
        if estado.ja_concluido("erp", numero):
            salvo = estado.obter("erp", numero)
            if salvo:
                return {"numero": numero, "status": "JA_LANCADO", "id_erp": salvo.get("id_erp", ""), "tentativas": 0}
        payload = {
            "numero": numero,
            "documento": str(fatura["documento"]),
            "vencimento": str(fatura["vencimento"]),
            "valor_brl": round(float(fatura["valor_brl"]), 2),
        }
        tentativas = 0
        while tentativas < max_retries:
            tentativas += 1
            try:
                resposta = requests.post(
                    f"{base_url}/api/erp/lancamentos",
                    json=payload,
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=timeout,
                )
                if resposta.status_code == 201:
                    dados = resposta.json()
                    resultado = {"numero": numero, "status": "LANCADO", "id_erp": dados.get("id_erp", ""), "tentativas": tentativas}
                    estado.concluir("erp", numero, resultado)
                    return resultado
                if resposta.status_code == 409:
                    resultado = {"numero": numero, "status": "JA_LANCADO", "id_erp": "", "tentativas": tentativas}
                    estado.concluir("erp", numero, resultado)
                    return resultado
                if resposta.status_code in (400, 401):
                    logger.error("Falha definitiva ERP para %s: HTTP %s", numero, resposta.status_code)
                    return {"numero": numero, "status": "FALHA", "id_erp": "", "tentativas": tentativas}
                if resposta.status_code == 503:
                    logger.warning("ERP instavel para %s, tentativa %s", numero, tentativas)
                else:
                    logger.error("ERP retornou HTTP %s para %s", resposta.status_code, numero)
                    return {"numero": numero, "status": "FALHA", "id_erp": "", "tentativas": tentativas}
            except requests.RequestException as exc:
                logger.warning("Erro de conexao ERP para %s, tentativa %s: %s", numero, tentativas, exc)
            if tentativas < max_retries:
                time.sleep(2 ** (tentativas - 1))
        return {"numero": numero, "status": "FALHA", "id_erp": "", "tentativas": tentativas}

    def trabalhador() -> None:
        while True:
            fatura = filas.get()
            if fatura is None:
                filas.task_done()
                return
            try:
                resultado = enviar(fatura)
                with trava:
                    resultados[str(fatura["numero"])] = resultado
                logger.info("ERP %s: %s", resultado["numero"], resultado["status"])
            finally:
                filas.task_done()

    threads = [threading.Thread(target=trabalhador, name=f"erp-worker-{i + 1}", daemon=True) for i in range(2)]
    for thread in threads:
        thread.start()
    for fatura in faturas:
        filas.put(fatura)
    filas.join()
    for _ in threads:
        filas.put(None)
    filas.join()
    for thread in threads:
        thread.join(timeout=5)

    ordem = [str(fatura["numero"]) for fatura in faturas]
    resultado_lista = [resultados[numero] for numero in ordem if numero in resultados]
    destino = raiz / "robo" / "saida" / "lancamentos_erp.csv"
    with destino.open("w", encoding="utf-8", newline="") as arquivo_csv:
        writer = csv.DictWriter(arquivo_csv, fieldnames=["numero", "status", "id_erp", "tentativas"])
        writer.writeheader()
        writer.writerows(resultado_lista)
    return resultado_lista
