import csv
import logging
import re
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from modules.estado import Estado


CENTROS = {
    "Tecnologia": "CC-100",
    "Limpeza": "CC-200",
    "Logistica": "CC-300",
    "Escritorio": "CC-400",
    "Marketing": "CC-500",
}


def _valor_brl(texto: str) -> float:
    limpo = re.sub(r"[^\d,]", "", texto).replace(".", "").replace(",", ".")
    return float(limpo)


def executar_portal(
    base_url: str,
    usuario: str,
    senha: str,
    ra: str,
    limite_alcada: float,
    raiz: Path,
    estado: Estado,
    logger: logging.Logger,
) -> tuple[list[dict[str, str]], list[dict[str, str]], bool]:
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 15)
    pendencias: list[dict] = []
    aprovacoes: list[dict] = []
    houve_falha = False
    try:
        driver.get(f"{base_url}/portal/login.html")
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#usuario")))
        driver.find_element(By.CSS_SELECTOR, "#usuario").send_keys(usuario)
        driver.find_element(By.CSS_SELECTOR, "#senha").send_keys(senha)
        driver.find_element(By.XPATH, "//button[@id='entrar']").click()
        wait.until(EC.url_contains("faturas.html"))

        while True:
            wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "#tabela-faturas tbody")))
            wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "#tabela-faturas tbody tr")))
            linhas = driver.find_elements(By.CSS_SELECTOR, "#tabela-faturas tbody tr")
            for linha in linhas:
                numero = linha.find_element(By.CSS_SELECTOR, ".numero").text.strip()
                pendencias.append({
                    "numero": numero,
                    "fornecedor": linha.find_element(By.CSS_SELECTOR, ".fornecedor").text.strip(),
                    "cnpj": linha.find_element(By.CSS_SELECTOR, ".cnpj").text.strip(),
                    "categoria": linha.find_element(By.CSS_SELECTOR, ".categoria").text.strip(),
                    "valor": f"{_valor_brl(linha.find_element(By.CSS_SELECTOR, '.valor').text):.2f}",
                    "vencimento": linha.find_element(By.CSS_SELECTOR, ".vencimento").text.strip(),
                })
            botao = driver.find_element(By.CSS_SELECTOR, "#proxima")
            if botao.is_enabled():
                botao.click()
                wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, "#carregando")))
            else:
                break

        destino = raiz / "robo" / "saida" / "portal_pendencias.csv"
        with destino.open("w", encoding="utf-8", newline="") as arquivo:
            writer = csv.DictWriter(arquivo, fieldnames=["numero", "fornecedor", "cnpj", "categoria", "valor", "vencimento"])
            writer.writeheader()
            writer.writerows(pendencias)

        for fatura in pendencias:
            numero = fatura["numero"]
            chave = f"portal:{numero}"
            if estado.ja_concluido("portal", numero):
                salvo = estado.obter("portal", numero)
                aprovacoes.append(salvo)
                continue
            valor = float(fatura["valor"])
            if valor > limite_alcada:
                aprovacoes.append({
                    "numero": numero, "centro_custo": "", "status": "AGUARDANDO_HUMANO", "protocolo": ""
                })
                continue
            try:
                aba_original = driver.current_window_handle
                driver.get(f"{base_url}/portal/aprovar.html?numero={numero}")
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#centro-custo")))
                Select(wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#centro-custo")))).select_by_value(
                    CENTROS.get(fatura["categoria"], "")
                )
                frame = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#frame-observacao")))
                driver.switch_to.frame(frame)
                observacao = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#observacao")))
                observacao.clear()
                observacao.send_keys(f"Aprovado pelo robo - RA {ra}")
                driver.switch_to.default_content()
                driver.find_element(By.XPATH, "//button[@id='aprovar']").click()
                wait.until(EC.alert_is_present())
                driver.switch_to.alert.accept()
                link = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#link-comprovante")))
                link.click()
                wait.until(EC.number_of_windows_to_be(2))
                nova_aba = next(aba for aba in driver.window_handles if aba != aba_original)
                driver.switch_to.window(nova_aba)
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#protocolo")))
                protocolo = driver.find_element(By.CSS_SELECTOR, "#protocolo").text.strip()
                driver.close()
                driver.switch_to.window(aba_original)
                resultado = {
                    "numero": numero,
                    "centro_custo": CENTROS.get(fatura["categoria"], ""),
                    "status": "APROVADA",
                    "protocolo": protocolo,
                }
                aprovacoes.append(resultado)
                estado.concluir("portal", numero, resultado)
                logger.info("Fatura %s aprovada", numero)
            except Exception as exc:
                logger.error("Falha ao aprovar fatura %s: %s", numero, exc)
                houve_falha = True
                aprovacoes.append({"numero": numero, "centro_custo": "", "status": "AGUARDANDO_HUMANO", "protocolo": ""})
                try:
                    driver.switch_to.default_content()
                except Exception:
                    pass
    finally:
        driver.quit()

    destino = raiz / "robo" / "saida" / "portal_aprovacoes.csv"
    with destino.open("w", encoding="utf-8", newline="") as arquivo:
        writer = csv.DictWriter(arquivo, fieldnames=["numero", "centro_custo", "status", "protocolo"])
        writer.writeheader()
        writer.writerows(aprovacoes)
    return pendencias, aprovacoes, houve_falha
