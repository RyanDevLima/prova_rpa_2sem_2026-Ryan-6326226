import csv
import logging
import time
from decimal import Decimal
from pathlib import Path
from typing import Any

import pyautogui
from PIL import ImageGrab

from modules.estado import Estado


def _localizar_janela(raiz: Any, titulo: str) -> Any | None:
    pilha = list(raiz.query_tree().children)
    while pilha:
        janela = pilha.pop(0)
        nome = janela.get_wm_name()
        if nome and titulo in str(nome):
            return janela
        pilha.extend(janela.query_tree().children)
    return None


def lancar_desktop(
    raiz: Path,
    estado: Estado,
    logger: logging.Logger,
) -> tuple[int, int]:
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.15
    evidencias = raiz / "robo" / "saida" / "evidencias"
    evidencias.mkdir(parents=True, exist_ok=True)

    try:
        from Xlib import X, display

        conexao = display.Display()
        raiz_janela = conexao.screen().root
        janela = _localizar_janela(raiz_janela, "ERP Legado - Contas a Pagar")
    except Exception as exc:
        logger.error("Nao foi possivel localizar o ERP desktop: %s", exc)
        raise RuntimeError("ERP desktop nao encontrado") from exc
    if janela is None:
        mensagem = "ERP desktop nao encontrado"
        logger.error(mensagem)
        raise RuntimeError(mensagem)

    janela.set_input_focus(X.RevertToParent, X.CurrentTime)
    conexao.flush()
    time.sleep(0.5)

    arquivo = raiz / "robo" / "saida" / "lote_resultado.csv"
    if not arquivo.exists():
        mensagem = "Arquivo lote_resultado.csv nao encontrado"
        logger.error(mensagem)
        raise FileNotFoundError(mensagem)
    with arquivo.open("r", encoding="utf-8", newline="") as fh:
        aprovados = [linha for linha in csv.DictReader(fh) if linha["status"] == "APROVADO"]
    pendentes = [
        item for item in aprovados
        if not estado.ja_concluido("desktop", item["id_pagamento"])
    ]
    if not pendentes:
        logger.info("Nenhum pagamento novo para lancamento desktop")
        return 0, 0

    ImageGrab.grab().save(evidencias / "antes_primeiro_lancamento.png")
    lancados = 0
    falhas = 0
    for item in pendentes:
        pyautogui.hotkey("ctrl", "a")
        pyautogui.write(item["id_pagamento"], interval=0.03)
        pyautogui.press("tab")
        pyautogui.hotkey("ctrl", "a")
        pyautogui.write(item["cnpj"], interval=0.03)
        pyautogui.press("tab")
        pyautogui.hotkey("ctrl", "a")
        pyautogui.write(f"{Decimal(item['valor']):.2f}".replace(".", ","), interval=0.03)
        pyautogui.press("tab")
        pyautogui.hotkey("ctrl", "a")
        pyautogui.write(item["vencimento"], interval=0.03)
        pyautogui.press("enter")
        time.sleep(0.3)

        janela_erro = _localizar_janela(raiz_janela, "ERP Legado - Erro")
        if janela_erro is not None:
            pyautogui.press("enter")
            falhas += 1
            logger.error("ERP desktop rejeitou o pagamento %s", item["id_pagamento"])
            continue

        estado.concluir("desktop", item["id_pagamento"], {"status": "LANCADO"})
        lancados += 1
        logger.info("Pagamento desktop lancado: %s", item["id_pagamento"])

    ImageGrab.grab().save(evidencias / "depois_ultimo_lancamento.png")
    return lancados, falhas
