import main


def test_tudo_retorna_falha_quando_uma_etapa_lanca_excecao(monkeypatch):
    def falhar():
        raise RuntimeError("falha simulada")

    def sucesso():
        return 0

    monkeypatch.setattr(main, "executar_lote", falhar)
    monkeypatch.setattr(main, "executar_catalogo", sucesso)
    monkeypatch.setattr(main, "executar_faturas", sucesso)
    monkeypatch.setattr(main, "executar_erp", sucesso)
    monkeypatch.setattr(main, "executar_portal", sucesso)
    monkeypatch.setattr(main, "executar_email", sucesso)

    assert main.executar_tudo() == 1
