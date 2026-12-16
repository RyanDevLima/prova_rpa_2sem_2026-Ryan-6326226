import json
import threading

from modules.estado import Estado


def test_estado_persiste_gravacoes_concorrentes(tmp_path):
    estado = Estado(tmp_path / "estado.json")
    threads = [
        threading.Thread(
            target=estado.concluir,
            args=("erp", f"NF-{indice}", {"status": "LANCADO"}),
        )
        for indice in range(30)
    ]

    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    persistido = json.loads((tmp_path / "estado.json").read_text(encoding="utf-8"))
    assert len(persistido["erp"]) == 30
    assert all(estado.ja_concluido("erp", f"NF-{indice}") for indice in range(30))
