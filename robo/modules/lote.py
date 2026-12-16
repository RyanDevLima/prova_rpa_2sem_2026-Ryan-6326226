import csv
import logging
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Iterable

import pandas as pd


def normalizar_valor(texto: object) -> float | None:
    if texto is None:
        return None
    original = str(texto).strip()
    if not original:
        return None
    limpo = original.replace("R$", "").replace(" ", "")
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        valor = float(limpo)
    except (TypeError, ValueError):
        return None
    return valor if math.isfinite(valor) else None


def validar_cnpj(cnpj: object) -> bool:
    if cnpj is None:
        return False
    numeros = re.sub(r"\D", "", str(cnpj).strip())
    if len(numeros) != 14 or numeros == numeros[0] * 14:
        return False

    def digito(base: str, pesos: Iterable[int]) -> int:
        soma = sum(int(d) * p for d, p in zip(base, pesos))
        resto = soma % 11
        return 0 if resto < 2 else 11 - resto

    primeiro = digito(numeros[:12], (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2))
    segundo = digito(numeros[:13] + str(primeiro), (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2))
    return numeros[-2:] == f"{primeiro}{segundo}"


def formatar_cnpj(cnpj: object) -> str:
    numeros = re.sub(r"\D", "", str(cnpj or ""))
    if len(numeros) != 14:
        return str(cnpj or "").strip()
    return f"{numeros[:2]}.{numeros[2:5]}.{numeros[5:8]}/{numeros[8:12]}-{numeros[12:]}"


def normalizar_data(texto: object) -> str | None:
    if texto is None:
        return None
    limpo = str(texto).strip()
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(limpo, formato).strftime("%d/%m/%Y")
        except ValueError:
            continue
    return None


def decidir_status(
    valor: float | None,
    cnpj_valido: bool,
    categoria: str | None,
    limite_alcada: float,
    limite_marketing: float,
) -> str:
    if valor is None or valor <= 0:
        return "ERRO_CRITICO"
    if not cnpj_valido:
        return "REJEITADO_CADASTRO"
    if valor > limite_alcada:
        return "AUDITORIA"
    if categoria == "Marketing" and valor > limite_marketing:
        return "AUDITORIA"
    return "APROVADO"


def processar_lotes(
    raiz: Path,
    limite_alcada: float,
    limite_marketing: float,
    logger: logging.Logger,
) -> tuple[list[dict[str, str]], bool]:
    diretorio_lotes = raiz / "dados" / "lotes"
    lotes = sorted(diretorio_lotes.glob("lote_*.csv"))
    cadastro = pd.read_excel(raiz / "dados" / "fornecedores.xlsx")
    mapa: dict[str, str] = {}
    for _, linha in cadastro.iterrows():
        documento = re.sub(r"\D", "", str(linha["documento"]))
        mapa[documento] = str(linha["categoria"])

    resultado: list[dict[str, str]] = []
    houve_falha = False
    saida = raiz / "robo" / "saida"
    saida.mkdir(parents=True, exist_ok=True)
    nomes_lotes = {caminho.name for caminho in lotes}
    for nome_esperado in ("lote_01.csv", "lote_02.csv", "lote_03.csv"):
        if nome_esperado not in nomes_lotes:
            logger.error("Arquivo de lote ausente: %s", nome_esperado)
            houve_falha = True
    for caminho in lotes:
        interrompido = False
        try:
            with caminho.open("r", encoding="utf-8", newline="") as arquivo:
                leitor = csv.DictReader(arquivo, delimiter=";")
                for linha in leitor:
                    id_pagamento = str(linha.get("id_pagamento", "")).strip()
                    cnpj_original = str(linha.get("cnpj_fornecedor", "")).strip()
                    valor_original = str(linha.get("valor", "")).strip()
                    vencimento_original = str(linha.get("vencimento", "")).strip()
                    if interrompido:
                        resultado.append({
                            "lote": caminho.stem, "id_pagamento": id_pagamento,
                            "cnpj": "", "valor": "", "vencimento": "", "status": "NAO_PROCESSADO",
                        })
                        continue

                    valor = normalizar_valor(valor_original)
                    cnpj_valido = validar_cnpj(cnpj_original)
                    categoria = mapa.get(re.sub(r"\D", "", cnpj_original))
                    status = decidir_status(valor, cnpj_valido, categoria, limite_alcada, limite_marketing)
                    if status == "REJEITADO_CADASTRO":
                        logger.warning("Lote %s: CNPJ rejeitado no pagamento %s", caminho.stem, id_pagamento)
                        cnpj_saida = cnpj_original
                        valor_saida = valor_original
                        vencimento_saida = normalizar_data(vencimento_original) or ""
                    elif status == "AUDITORIA":
                        logger.warning("Lote %s: pagamento %s enviado para auditoria", caminho.stem, id_pagamento)
                        cnpj_saida = formatar_cnpj(cnpj_original) if cnpj_valido else cnpj_original
                        valor_saida = f"{valor:.2f}" if valor is not None else ""
                        vencimento_saida = normalizar_data(vencimento_original) or ""
                    elif status == "ERRO_CRITICO":
                        logger.error("Lote %s: valor critico no pagamento %s", caminho.stem, id_pagamento)
                        resultado.append({
                            "lote": caminho.stem, "id_pagamento": id_pagamento,
                            "cnpj": "", "valor": "", "vencimento": "", "status": status,
                        })
                        interrompido = True
                        continue
                    else:
                        cnpj_saida = formatar_cnpj(cnpj_original)
                        valor_saida = f"{valor:.2f}" if valor is not None else ""
                        vencimento_saida = normalizar_data(vencimento_original) or ""

                    resultado.append({
                        "lote": caminho.stem,
                        "id_pagamento": id_pagamento,
                        "cnpj": cnpj_saida,
                        "valor": valor_saida,
                        "vencimento": vencimento_saida,
                        "status": status,
                    })
                    logger.info("Lote %s: registro %s processado com status %s", caminho.stem, id_pagamento, status)
        except (OSError, UnicodeError, csv.Error, pd.errors.ParserError) as exc:
            logger.error("Falha ao abrir ou ler lote %s: %s", caminho.name, exc)
            houve_falha = True
        finally:
            logger.info("Fim da tentativa de processamento do lote %s", caminho.name)

    destino = saida / "lote_resultado.csv"
    campos = ["lote", "id_pagamento", "cnpj", "valor", "vencimento", "status"]
    with destino.open("w", encoding="utf-8", newline="") as arquivo:
        writer = csv.DictWriter(arquivo, fieldnames=campos)
        writer.writeheader()
        writer.writerows(resultado)
    return resultado, houve_falha
