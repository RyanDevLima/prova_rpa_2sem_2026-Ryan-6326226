import csv
import time
from pathlib import Path

import pyautogui
from PIL import ImageGrab


def lancar_desktop(raiz: Path, logger) -> int:
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.15
    evidencias = raiz / "robo" / "saida" / "evidencias"
    evidencias.mkdir(parents=True, exist_ok=True)
    janela_encontrada = False
    try:
        from Xlib import X, display
        conexao = display.Display()
        raiz_janela = conexao.screen().root
        pilha = list(raiz_janela.query_tree().children)
        alvo = None
        while pilha:
            janela = pilha.pop(0)
            nome = janela.get_wm_name()
            if nome and "ERP Legado - Contas a Pagar" in str(nome):
                alvo = janela
                break
            pilha.extend(janela.query_tree().children)
        if alvo is not None:
            alvo.set_input_focus(X.RevertToParent, X.CurrentTime)
            conexao.flush()
            janela_encontrada = True
    except Exception as exc:
        logger.warning("Nao foi possivel localizar janela pela API Xlib: %s", exc)
    if not janela_encontrada:
        logger.error("ERP desktop nao encontrado")
        return 0
    time.sleep(0.5)

    arquivo = raiz / "robo" / "saida" / "lote_resultado.csv"
    if not arquivo.exists():
        logger.error("Arquivo lote_resultado.csv nao encontrado")
        return 0
    with arquivo.open("r", encoding="utf-8", newline="") as fh:
        aprovados = [linha for linha in csv.DictReader(fh) if linha["status"] == "APROVADO"]
    if not aprovados:
        logger.info("Nenhum pagamento aprovado para lancamento desktop")
        return 0

    ImageGrab.grab().save(evidencias / "antes_primeiro_lancamento.png")
    lancados = 0
    for item in aprovados:
        valor = item["valor"].replace(".", "").replace(",", "")
        if "." not in item["valor"]:
            valor_numero = item["valor"].replace(".", "")
        else:
            valor_numero = item["valor"]
        try:
            partes = valor_numero.split(".")
            valor_formatado = f"{partes[0]},{partes[1].ljust(2, '0')}" if len(partes) == 2 else f"{valor_numero},00"
        except Exception:
            valor_formatado = item["valor"].replace(".", ",")
        pyautogui.hotkey("ctrl", "a")
        pyautogui.write(item["id_pagamento"], interval=0.03)
        pyautogui.press("tab")
        pyautogui.hotkey("ctrl", "a")
        pyautogui.write(item["cnpj"], interval=0.03)
        pyautogui.press("tab")
        pyautogui.hotkey("ctrl", "a")
        pyautogui.write(valor_formatado, interval=0.03)
        pyautogui.press("tab")
        pyautogui.hotkey("ctrl", "a")
        pyautogui.write(item["vencimento"], interval=0.03)
        pyautogui.press("enter")
        time.sleep(0.3)
        lancados += 1
        logger.info("Pagamento desktop digitado: %s", item["id_pagamento"])
    ImageGrab.grab().save(evidencias / "depois_ultimo_lancamento.png")
    return lancados
