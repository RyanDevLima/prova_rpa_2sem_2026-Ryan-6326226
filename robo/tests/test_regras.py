from modules.lote import (
    decidir_status,
    formatar_cnpj,
    normalizar_data,
    normalizar_valor,
    validar_cnpj,
)


def test_validar_cnpj_valido():
    assert validar_cnpj("11.222.333/0001-81")
    assert validar_cnpj("11222333000181")


def test_validar_cnpj_invalido():
    assert not validar_cnpj("11.222.333/0001-80")
    assert not validar_cnpj("123")
    assert not validar_cnpj("00000000000000")


def test_formatar_cnpj():
    assert formatar_cnpj("11222333000181") == "11.222.333/0001-81"


def test_normalizar_valores_validos():
    assert normalizar_valor("1.250,00") == 1250.0
    assert normalizar_valor("R$ 12.500,00") == 12500.0
    assert normalizar_valor("830.40") == 830.4
    assert normalizar_valor("450,9") == 450.9


def test_normalizar_valores_invalidos():
    assert normalizar_valor("") is None
    assert normalizar_valor("abc") is None
    assert normalizar_valor(None) is None


def test_normalizar_datas():
    assert normalizar_data("05/12/2026") == "05/12/2026"
    assert normalizar_data("2026-12-06") == "06/12/2026"
    assert normalizar_data("31/13/2026") is None


def test_decisao_status_e_regras():
    assert decidir_status(-1, True, "Tecnologia", 10000, 5000) == "ERRO_CRITICO"
    assert decidir_status(100, False, "Tecnologia", 10000, 5000) == "REJEITADO_CADASTRO"
    assert decidir_status(10001, True, "Tecnologia", 10000, 5000) == "AUDITORIA"
    assert decidir_status(5001, True, "Marketing", 10000, 5000) == "AUDITORIA"
    assert decidir_status(4999, True, "Marketing", 10000, 5000) == "APROVADO"
    assert decidir_status(4999, True, "Tecnologia", 10000, 5000) == "APROVADO"


def test_limites_alteraveis():
    assert decidir_status(300, True, "Tecnologia", 200, 5000) == "AUDITORIA"
    assert decidir_status(300, True, "Tecnologia", 10000, 5000) == "APROVADO"
