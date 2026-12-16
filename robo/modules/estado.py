import json
import threading
from pathlib import Path
from typing import Any


class Estado:
    def __init__(self, caminho: Path) -> None:
        self.caminho = caminho
        self.dados: dict[str, Any] = {}
        self._lock = threading.RLock()
        if caminho.exists():
            try:
                self.dados = json.loads(caminho.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError) as exc:
                raise RuntimeError(f"Falha ao carregar o estado: {caminho}") from exc

    def limpar(self) -> None:
        with self._lock:
            self.dados = {}
            self._salvar()

    def ja_concluido(self, etapa: str, chave: str) -> bool:
        with self._lock:
            itens = self.dados.setdefault(etapa, {})
            return chave in itens

    def concluir(self, etapa: str, chave: str, valor: Any) -> None:
        with self._lock:
            self.dados.setdefault(etapa, {})[chave] = valor
            self._salvar()

    def obter(self, etapa: str, chave: str) -> Any:
        with self._lock:
            return self.dados.get(etapa, {}).get(chave)

    def _salvar(self) -> None:
        with self._lock:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.caminho.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.dados, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.caminho)
