"""Regras de negócio da biblioteca.

Toda regra mora aqui. A CLI só traduz argumentos e formata saída.
"""

from __future__ import annotations

from datetime import timedelta

from .erros import DadosInvalidos, NaoEncontrado, RegraViolada
from .modelos import Emprestimo, Livro, Membro
from .relogio import Relogio, RelogioSistema
from .repositorio import Repositorio

PRAZO_EMPRESTIMO_DIAS = 14


class Biblioteca:
    def __init__(self, repo: Repositorio, relogio: Relogio | None = None):
        self.repo = repo
        self.relogio = relogio or RelogioSistema()

    # ---------------------------------------------------------------- livros
    def cadastrar_livro(self, titulo: str, autor: str, ano: int, exemplares: int = 1) -> Livro:
        titulo, autor = titulo.strip(), autor.strip()
        if not titulo or not autor:
            raise DadosInvalidos("Título e autor são obrigatórios.")
        if exemplares < 1:
            raise DadosInvalidos("O livro precisa ter pelo menos 1 exemplar.")
        livro = Livro(Repositorio.proximo_id(self.repo.livros), titulo, autor, ano, exemplares)
        self.repo.livros[livro.id] = livro
        self.repo.salvar()
        return livro

    def obter_livro(self, livro_id: int) -> Livro:
        try:
            return self.repo.livros[livro_id]
        except KeyError:
            raise NaoEncontrado(f"Livro {livro_id} não encontrado.") from None

    def listar_livros(self) -> list[Livro]:
        return sorted(self.repo.livros.values(), key=lambda l: l.titulo.lower())

    def buscar_livros(self, termo: str) -> list[Livro]:
        termo = termo.strip().lower()
        return [
            l for l in self.listar_livros()
            if termo in l.titulo.lower() or termo in l.autor.lower()
        ]

    def exemplares_disponiveis(self, livro_id: int) -> int:
        livro = self.obter_livro(livro_id)
        emprestados = sum(
            1 for e in self.repo.emprestimos.values() if e.livro_id == livro_id and e.ativo
        )
        return livro.exemplares - emprestados

    # ---------------------------------------------------------------- membros
    def cadastrar_membro(self, nome: str, email: str) -> Membro:
        nome, email = nome.strip(), email.strip().lower()
        if not nome:
            raise DadosInvalidos("Nome é obrigatório.")
        if "@" not in email:
            raise DadosInvalidos(f"E-mail inválido: {email!r}.")
        if any(m.email == email for m in self.repo.membros.values()):
            raise RegraViolada(f"Já existe um membro com o e-mail {email}.")
        membro = Membro(Repositorio.proximo_id(self.repo.membros), nome, email)
        self.repo.membros[membro.id] = membro
        self.repo.salvar()
        return membro

    def obter_membro(self, membro_id: int) -> Membro:
        try:
            return self.repo.membros[membro_id]
        except KeyError:
            raise NaoEncontrado(f"Membro {membro_id} não encontrado.") from None

    def listar_membros(self) -> list[Membro]:
        return sorted(self.repo.membros.values(), key=lambda m: m.nome.lower())

    # ---------------------------------------------------------------- empréstimos
    def emprestar(self, livro_id: int, membro_id: int) -> Emprestimo:
        livro = self.obter_livro(livro_id)
        self.obter_membro(membro_id)
        if self.exemplares_disponiveis(livro_id) <= 0:
            raise RegraViolada(f"Não há exemplares disponíveis de '{livro.titulo}'.")
        if any(
            e.ativo and e.livro_id == livro_id and e.membro_id == membro_id
            for e in self.repo.emprestimos.values()
        ):
            raise RegraViolada("Este membro já está com um exemplar deste livro.")

        hoje = self.relogio.hoje()
        emprestimo = Emprestimo(
            id=Repositorio.proximo_id(self.repo.emprestimos),
            livro_id=livro_id,
            membro_id=membro_id,
            data_emprestimo=hoje,
            data_prevista=hoje + timedelta(days=PRAZO_EMPRESTIMO_DIAS),
        )
        self.repo.emprestimos[emprestimo.id] = emprestimo
        self.repo.salvar()
        return emprestimo

    def devolver(self, emprestimo_id: int) -> Emprestimo:
        emprestimo = self.repo.emprestimos.get(emprestimo_id)
        if emprestimo is None:
            raise NaoEncontrado(f"Empréstimo {emprestimo_id} não encontrado.")
        if not emprestimo.ativo:
            raise RegraViolada(f"Empréstimo {emprestimo_id} já foi devolvido.")
        emprestimo.data_devolucao = self.relogio.hoje()
        self.repo.salvar()
        return emprestimo

    def emprestimos_ativos(self, membro_id: int | None = None) -> list[Emprestimo]:
        ativos = [e for e in self.repo.emprestimos.values() if e.ativo]
        if membro_id is not None:
            ativos = [e for e in ativos if e.membro_id == membro_id]
        return sorted(ativos, key=lambda e: e.data_prevista)
