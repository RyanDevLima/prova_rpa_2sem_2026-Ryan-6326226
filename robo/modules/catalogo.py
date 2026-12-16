import csv
import logging
import re
import time
import urllib.robotparser
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


def _preco(texto: str) -> str:
    limpo = re.sub(r"[^\d,\.]", "", texto).strip()
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    return f"{float(limpo):.2f}"


def raspar_catalogo(
    base_url: str,
    ra: str,
    timeout: float,
    logger: logging.Logger,
) -> list[dict[str, str]]:
    parser = urllib.robotparser.RobotFileParser()
    parser.set_url(urljoin(base_url, "/robots.txt"))
    parser.read()
    usuario = f"ContaFacilBot/1.0 (RA {ra})"
    headers = {"User-Agent": usuario}
    crawl_delay = parser.crawl_delay(usuario) or 0
    url = urljoin(base_url, "/catalogo/")
    produtos: list[dict[str, str]] = []
    while url:
        if not parser.can_fetch(usuario, url):
            mensagem = f"Acesso bloqueado pelo robots.txt: {url}"
            logger.error(mensagem)
            raise PermissionError(mensagem)
        try:
            resposta = requests.get(url, headers=headers, timeout=timeout)
            if resposta.status_code != 200:
                mensagem = f"Catalogo retornou HTTP {resposta.status_code} em {url}"
                logger.error(mensagem)
                raise requests.HTTPError(mensagem)
            sopa = BeautifulSoup(resposta.text, "html.parser")
            for card in sopa.select("article.produto-card"):
                sku = re.sub(r"\s+", " ", card.select_one(".sku").get_text(" ", strip=True))
                nome = re.sub(r"\s+", " ", card.select_one(".produto-nome").get_text(" ", strip=True))
                fornecedor = re.sub(r"\s+", " ", card.select_one(".fornecedor").get_text(" ", strip=True))
                promocional = card.select_one(".preco--promocional")
                efetivo = promocional or card.select_one(".preco--regular")
                produtos.append({
                    "sku": sku, "nome": nome, "fornecedor": fornecedor,
                    "preco": _preco(efetivo.get_text(" ", strip=True)),
                    "em_promocao": "sim" if promocional else "nao",
                })
                logger.info("Produto catalogado: %s", sku)
            proxima = sopa.select_one("a.proxima")
            url = urljoin(url, proxima["href"]) if proxima else ""
        except requests.RequestException as exc:
            logger.error("Falha ao raspar catalogo: %s", exc)
            raise
        if crawl_delay and url:
            time.sleep(crawl_delay)

    produtos.sort(key=lambda item: item["sku"])
    return produtos
