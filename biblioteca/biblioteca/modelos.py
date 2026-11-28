"""Entidades do domínio da biblioteca."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass
class Livro:
    id: int
    titulo: str
    autor: str
    ano: int
    exemplares: int = 1


@dataclass
class Membro:
    id: int
    nome: str
    email: str


@dataclass
class Emprestimo:
    id: int
    livro_id: int
    membro_id: int
    data_emprestimo: date
    data_prevista: date
    data_devolucao: date | None = None

    @property
    def ativo(self) -> bool:
        return self.data_devolucao is None
