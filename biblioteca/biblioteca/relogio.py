"""Abstração de "hoje" para que regras baseadas em data sejam testáveis.

Nunca chame date.today() diretamente nos serviços: receba um Relogio.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Protocol


class Relogio(Protocol):
    def hoje(self) -> date: ...


class RelogioSistema:
    def hoje(self) -> date:
        return date.today()


class RelogioFixo:
    """Relógio controlável, usado em testes e na opção --hoje da CLI."""

    def __init__(self, dia: date):
        self.dia = dia

    def hoje(self) -> date:
        return self.dia

    def avancar(self, dias: int) -> None:
        self.dia = self.dia + timedelta(days=dias)
