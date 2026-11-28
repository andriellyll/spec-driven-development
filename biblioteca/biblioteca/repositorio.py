"""Persistência simples: todo o estado fica em um único arquivo JSON."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from .modelos import Emprestimo, Livro, Membro


class Repositorio:
    """Guarda livros, membros e empréstimos em memória e (opcionalmente) em disco.

    Com caminho=None o repositório é apenas em memória (útil em testes).
    """

    def __init__(self, caminho: Path | str | None = None):
        self.caminho = Path(caminho) if caminho else None
        self.livros: dict[int, Livro] = {}
        self.membros: dict[int, Membro] = {}
        self.emprestimos: dict[int, Emprestimo] = {}
        if self.caminho and self.caminho.exists():
            self._carregar()

    @staticmethod
    def proximo_id(colecao: dict[int, object]) -> int:
        return max(colecao, default=0) + 1

    # ---------------------------------------------------------------- disco
    def salvar(self) -> None:
        if not self.caminho:
            return
        dados = {
            "livros": [asdict(l) for l in self.livros.values()],
            "membros": [asdict(m) for m in self.membros.values()],
            "emprestimos": [_emprestimo_para_dict(e) for e in self.emprestimos.values()],
        }
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self.caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

    def _carregar(self) -> None:
        dados = json.loads(self.caminho.read_text(encoding="utf-8"))
        self.livros = {d["id"]: Livro(**d) for d in dados.get("livros", [])}
        self.membros = {d["id"]: Membro(**d) for d in dados.get("membros", [])}
        self.emprestimos = {
            d["id"]: _emprestimo_de_dict(d) for d in dados.get("emprestimos", [])
        }


def _emprestimo_para_dict(e: Emprestimo) -> dict:
    d = asdict(e)
    for campo in ("data_emprestimo", "data_prevista", "data_devolucao"):
        if d[campo] is not None:
            d[campo] = d[campo].isoformat()
    return d


def _emprestimo_de_dict(d: dict) -> Emprestimo:
    d = dict(d)
    for campo in ("data_emprestimo", "data_prevista", "data_devolucao"):
        if d.get(campo):
            d[campo] = date.fromisoformat(d[campo])
    return Emprestimo(**d)
