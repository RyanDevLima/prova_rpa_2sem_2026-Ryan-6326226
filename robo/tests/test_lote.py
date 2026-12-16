import logging

import pandas as pd

from modules import lote


def _preparar_raiz(tmp_path, monkeypatch, arquivos):
    dados = tmp_path / "dados"
    lotes = dados / "lotes"
    lotes.mkdir(parents=True)
    (dados / "fornecedores.xlsx").touch()
    for nome, conteudo in arquivos.items():
        (lotes / nome).write_text(conteudo, encoding="utf-8")
    monkeypatch.setattr(
        lote.pd,
        "read_excel",
        lambda *_args, **_kwargs: pd.DataFrame(
            [{"documento": "11222333000181", "categoria": "Tecnologia"}]
        ),
    )
    return tmp_path


def test_processar_lotes_interrompe_apenas_o_lote_com_valor_critico(tmp_path, monkeypatch):
    raiz = _preparar_raiz(
        tmp_path,
        monkeypatch,
        {
            "lote_01.csv": (
                "id_pagamento;cnpj_fornecedor;valor;vencimento\n"
                "P-1;11.222.333/0001-81;100,00;05/12/2026\n"
                "P-2;11.222.333/0001-81;invalido;06/12/2026\n"
                "P-3;11.222.333/0001-81;200,00;07/12/2026\n"
            ),
            "lote_02.csv": (
                "id_pagamento;cnpj_fornecedor;valor;vencimento\n"
                "P-4;11.222.333/0001-81;300,00;08/12/2026\n"
            ),
            "lote_03.csv": (
                "id_pagamento;cnpj_fornecedor;valor;vencimento\n"
                "P-5;11.222.333/0001-81;400,00;09/12/2026\n"
            ),
        },
    )

    resultado, houve_falha = lote.processar_lotes(
        raiz, 10000, 5000, logging.getLogger("teste-lotes")
    )

    assert not houve_falha
    assert [(item["id_pagamento"], item["status"]) for item in resultado] == [
        ("P-1", "APROVADO"),
        ("P-2", "ERRO_CRITICO"),
        ("P-3", "NAO_PROCESSADO"),
        ("P-4", "APROVADO"),
        ("P-5", "APROVADO"),
    ]


def test_rejeitado_preserva_valor_original_sem_espacos_nas_pontas(tmp_path, monkeypatch):
    raiz = _preparar_raiz(
        tmp_path,
        monkeypatch,
        {
            "lote_01.csv": (
                "id_pagamento;cnpj_fornecedor;valor;vencimento\n"
                "P-1;123; 1.250,00 ;05/12/2026\n"
            ),
        },
    )

    resultado, _ = lote.processar_lotes(
        raiz, 10000, 5000, logging.getLogger("teste-lotes")
    )

    assert resultado[0]["status"] == "REJEITADO_CADASTRO"
    assert resultado[0]["valor"] == "1.250,00"


def test_normalizar_valor_rejeita_nan_e_infinito():
    assert lote.normalizar_valor("NaN") is None
    assert lote.normalizar_valor("inf") is None


def test_lote_ausente_registra_falha_e_processa_os_presentes(tmp_path, monkeypatch, caplog):
    raiz = _preparar_raiz(
        tmp_path,
        monkeypatch,
        {
            "lote_01.csv": (
                "id_pagamento;cnpj_fornecedor;valor;vencimento\n"
                "P-1;11.222.333/0001-81;100,00;05/12/2026\n"
            ),
            "lote_03.csv": (
                "id_pagamento;cnpj_fornecedor;valor;vencimento\n"
                "P-3;11.222.333/0001-81;300,00;07/12/2026\n"
            ),
        },
    )

    resultado, houve_falha = lote.processar_lotes(
        raiz, 10000, 5000, logging.getLogger("teste-lotes")
    )

    assert houve_falha
    assert [item["id_pagamento"] for item in resultado] == ["P-1", "P-3"]
    assert "Arquivo de lote ausente: lote_02.csv" in caplog.text
