"""Exceções de domínio. A CLI converte todas elas em mensagens amigáveis."""


class ErroBiblioteca(Exception):
    """Base para todos os erros de regra de negócio."""


class NaoEncontrado(ErroBiblioteca):
    """Entidade (livro, membro, empréstimo) inexistente."""


class DadosInvalidos(ErroBiblioteca):
    """Entrada fora do formato esperado."""


class RegraViolada(ErroBiblioteca):
    """Operação válida no formato, mas proibida pelas regras da biblioteca."""
