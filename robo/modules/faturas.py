import asyncio
import logging
import re
from datetime import datetime
from pathlib import Path
from time import perf_counter

import aiohttp
import pandas as pd
import pdfplumber


def _data(texto: str) -> str | None:
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto.strip(), formato).strftime("%d/%m/%Y")
        except ValueError:
            continue
    return None


def _valor(texto: str) -> tuple[float | None, str]:
    moeda = "BRL"
    if re.search(r"\bUSD\b", texto, re.I):
        moeda = "USD"
    elif re.search(r"\bEUR\b", texto, re.I):
        moeda = "EUR"
    match = re.search(r"VALOR\s*TOTAL:\s*R\$\s*([\d.]+,\d{2})", texto, re.I)
    if not match:
        match = re.search(r"Total:\s*(?:USD\s*|EUR\s*)?([0-9][0-9.,]*)", texto, re.I)
    if not match:
        match = re.search(r"\bTotal\s+([0-9][0-9.,]*)", texto, re.I)
    if not match:
        return None, moeda
    bruto = next((grupo for grupo in match.groups() if grupo), "")
    if "," in bruto and "." in bruto:
        if bruto.rfind(".") > bruto.rfind(","):
            limpo = bruto.replace(",", "")
        else:
            limpo = bruto.replace(".", "").replace(",", ".")
    elif "," in bruto:
        limpo = bruto.replace(".", "").replace(",", ".")
    else:
        limpo = bruto
    try:
        return float(limpo), moeda
    except ValueError:
        return None, moeda


async def cotacoes(base_url: str, timeout: float) -> dict[str, float]:
    async def buscar(sessao: aiohttp.ClientSession, moeda: str) -> tuple[str, float]:
        async with sessao.get(f"{base_url}/api/cotacao/{moeda}-BRL", timeout=timeout) as resposta:
            if resposta.status != 200:
                raise RuntimeError(f"Cotacao {moeda} HTTP {resposta.status}")
            dados = await resposta.json()
            cotacao = float(dados["USDBRL" if moeda == "USD" else "EURBRL"]["bid"])
            return moeda, cotacao

    async with aiohttp.ClientSession() as sessao:
        resultados = await asyncio.gather(buscar(sessao, "USD"), buscar(sessao, "EUR"))
    return dict(resultados)


def gerar_relatorio(
    raiz: Path,
    base_url: str,
    timeout: float,
    limite_alcada: float,
    logger: logging.Logger,
) -> tuple[list[dict[str, object]], list[dict[str, str]], list[dict[str, str]]]:
    inicio = perf_counter()
    cotacoes_moeda = asyncio.run(cotacoes(base_url, timeout))
    duracao_cotacoes = perf_counter() - inicio
    cotacoes_moeda["BRL"] = 1.0
    logger.info("Cotacoes USD/EUR obtidas em paralelo em %.2f segundos", duracao_cotacoes)

    cadastro = pd.read_excel(raiz / "dados" / "fornecedores.xlsx")
    mapa = {}
    for _, linha in cadastro.iterrows():
        chave = re.sub(r"\D", "", str(linha["documento"]))
        mapa[chave] = linha

    faturas: list[dict] = []
    pendencias: list[dict] = []
    anomalias: list[dict] = []
    numero_arquivos: dict[str, list[str]] = {}
    for pdf in sorted((raiz / "dados" / "faturas").glob("*.pdf")):
        try:
            with pdfplumber.open(pdf) as arquivo:
                texto = "\n".join(pagina.extract_text() or "" for pagina in arquivo.pages)
        except Exception as exc:
            pendencias.append({"arquivo": pdf.name, "motivo": "ARQUIVO_ILEGIVEL"})
            logger.error("PDF ilegivel %s: %s", pdf.name, exc)
            continue

        numero_match = re.search(r"(?:Numero:\s*|Doc No\.?\s*|Invoice number:\s*)(NF-\d{4}-\d{4})", texto, re.I)
        documento_match = re.search(r"(?:CNPJ:\s*([\d./-]{14,18}|[^\n]+)|Supplier ID\s+(\d{14})|Tax ID:\s*(\d{9}))", texto, re.I)
        emissao_match = re.search(r"(?:Emissao:\s*|Issue date\s+|Date:\s*)(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})", texto, re.I)
        vencimento_match = re.search(r"(?:Vencimento:\s*|Due\s+|Due date:\s*|Due date\s+)(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})", texto, re.I)
        email_match = re.search(r"([\w.+-]+@[\w.-]+\.[A-Za-z]{2,})", texto)

        encontrados = {
            "numero": numero_match.group(1).strip() if numero_match else None,
            "documento": None,
            "emissao": emissao_match.group(1).strip() if emissao_match else None,
            "vencimento": vencimento_match.group(1).strip() if vencimento_match else None,
            "email_contato": email_match.group(1).strip() if email_match else None,
        }
        if documento_match:
            encontrados["documento"] = next((g for g in documento_match.groups() if g), None)
        obrigatorios = ("numero", "documento", "emissao", "vencimento", "email_contato")
        faltante = next((campo for campo in obrigatorios if not encontrados[campo]), None)
        if not faltante:
            valor, moeda_do_texto = _valor(texto)
            if valor is None:
                faltante = "valor_original"
            else:
                documento_digits = re.sub(r"\D", "", str(encontrados["documento"]))
                if len(documento_digits) == 14:
                    documento_saida = (
                        f"{documento_digits[:2]}.{documento_digits[2:5]}."
                        f"{documento_digits[5:8]}/{documento_digits[8:12]}-{documento_digits[12:]}"
                    )
                else:
                    documento_saida = documento_digits
                fornecedor = mapa.get(documento_digits)
                if fornecedor is None:
                    pendencias.append({"arquivo": pdf.name, "motivo": "FORNECEDOR_NAO_CADASTRADO"})
                    continue
                moeda = str(fornecedor["moeda"])
                cotacao = cotacoes_moeda.get(moeda, 1.0)
                valor_brl = round(valor * cotacao, 2)
                emissao = _data(encontrados["emissao"]) or encontrados["emissao"]
                vencimento = _data(encontrados["vencimento"]) or encontrados["vencimento"]
                numero_arquivos.setdefault(encontrados["numero"], []).append(pdf.name)
                faturas.append({
                    "arquivo": pdf.name, "numero": encontrados["numero"], "documento": documento_saida,
                    "razao_social": str(fornecedor["razao_social"]), "categoria": str(fornecedor["categoria"]),
                    "emissao": emissao, "vencimento": vencimento, "moeda": moeda,
                    "valor_original": round(valor, 2), "cotacao": round(cotacao, 4),
                    "valor_brl": valor_brl, "email_contato": encontrados["email_contato"],
                })
        if faltante:
            pendencias.append({"arquivo": pdf.name, "motivo": f"CAMPO_AUSENTE:{faltante}"})

    for numero, arquivos in numero_arquivos.items():
        if len(arquivos) > 1:
            for arquivo in arquivos:
                anomalias.append({"arquivo": arquivo, "tipo": "NUMERO_DUPLICADO",
                                  "detalhe": f"O numero {numero} aparece em mais de um PDF"})
    for fatura in faturas:
        try:
            emissao = datetime.strptime(fatura["emissao"], "%d/%m/%Y")
            vencimento = datetime.strptime(fatura["vencimento"], "%d/%m/%Y")
            if vencimento < emissao:
                anomalias.append({"arquivo": fatura["arquivo"], "tipo": "VENCIMENTO_ANTES_EMISSAO",
                                  "detalhe": "Vencimento anterior a emissao"})
        except ValueError:
            pass
        if fatura["valor_brl"] > limite_alcada:
            anomalias.append({"arquivo": fatura["arquivo"], "tipo": "VALOR_ACIMA_ALCADA",
                              "detalhe": f"Valor BRL {fatura['valor_brl']:.2f} acima de {limite_alcada:.2f}"})

    faturas.sort(key=lambda item: item["numero"])
    pendencias.sort(key=lambda item: item["arquivo"])
    anomalias.sort(key=lambda item: (item["arquivo"], item["tipo"]))
    resumo_df = pd.DataFrame(faturas)
    if not resumo_df.empty:
        resumo = resumo_df.groupby("razao_social", as_index=False).agg(
            qtd_faturas=("numero", "count"), total_brl=("valor_brl", "sum")
        )
        resumo["total_brl"] = resumo["total_brl"].round(2)
        resumo = resumo.sort_values("total_brl", ascending=False)
        resumo = resumo.to_dict("records")
    else:
        resumo = []

    with pd.ExcelWriter(raiz / "robo" / "saida" / "relatorio_faturas.xlsx") as writer:
        pd.DataFrame(faturas, columns=[
            "arquivo", "numero", "documento", "razao_social", "categoria", "emissao", "vencimento",
            "moeda", "valor_original", "cotacao", "valor_brl", "email_contato"
        ]).to_excel(writer, sheet_name="faturas", index=False)
        pd.DataFrame(pendencias, columns=["arquivo", "motivo"]).to_excel(writer, sheet_name="pendencias", index=False)
        pd.DataFrame(resumo, columns=["razao_social", "qtd_faturas", "total_brl"]).to_excel(
            writer, sheet_name="resumo_fornecedor", index=False
        )
        pd.DataFrame(anomalias, columns=["arquivo", "tipo", "detalhe"]).to_excel(
            writer, sheet_name="anomalias", index=False
        )
    return faturas, pendencias, anomalias
