"""Interface de linha de comando.

Exemplos:
    python -m biblioteca servidor        # interface web em http://localhost:8000
    python -m biblioteca exemplo
    python -m biblioteca livro listar
    python -m biblioteca emprestar 1 2
    python -m biblioteca --hoje 2026-12-01 emprestimos
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta

from .erros import ErroBiblioteca
from .relogio import RelogioFixo, RelogioSistema
from .repositorio import Repositorio
from .servicos import Biblioteca

DB_PADRAO = os.environ.get("BIBLIOTECA_DB", "biblioteca.json")


def _criar_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="biblioteca", description="Gestão de uma pequena biblioteca.")
    p.add_argument("--db", default=DB_PADRAO, help="arquivo JSON de dados (padrão: %(default)s)")
    p.add_argument("--hoje", type=date.fromisoformat, help="simula a data atual (AAAA-MM-DD)")
    sub = p.add_subparsers(dest="comando", required=True)

    livro = sub.add_parser("livro", help="cadastro e consulta de livros")
    livro_sub = livro.add_subparsers(dest="acao", required=True)
    add = livro_sub.add_parser("adicionar")
    add.add_argument("--titulo", required=True)
    add.add_argument("--autor", required=True)
    add.add_argument("--ano", type=int, required=True)
    add.add_argument("--exemplares", type=int, default=1)
    livro_sub.add_parser("listar")
    buscar = livro_sub.add_parser("buscar")
    buscar.add_argument("termo")

    membro = sub.add_parser("membro", help="cadastro de membros")
    membro_sub = membro.add_subparsers(dest="acao", required=True)
    madd = membro_sub.add_parser("adicionar")
    madd.add_argument("--nome", required=True)
    madd.add_argument("--email", required=True)
    membro_sub.add_parser("listar")

    emp = sub.add_parser("emprestar", help="empresta um livro a um membro")
    emp.add_argument("livro_id", type=int)
    emp.add_argument("membro_id", type=int)

    dev = sub.add_parser("devolver", help="registra a devolução de um empréstimo")
    dev.add_argument("emprestimo_id", type=int)

    lst = sub.add_parser("emprestimos", help="lista empréstimos ativos")
    lst.add_argument("--membro", type=int, help="filtra por membro")

    sub.add_parser("exemplo", help="popula o arquivo de dados com um acervo de exemplo")

    srv = sub.add_parser("servidor", help="abre a interface web")
    srv.add_argument("--porta", type=int, default=8000)
    return p


# ------------------------------------------------------------------ comandos
def _livros(bib: Biblioteca, livros) -> None:
    if not livros:
        print("Nenhum livro encontrado.")
        return
    print(f"{'ID':>3}  {'Título':<34} {'Autor':<24} {'Ano':>4}  Disp.")
    for l in livros:
        disp = f"{bib.exemplares_disponiveis(l.id)}/{l.exemplares}"
        print(f"{l.id:>3}  {l.titulo[:34]:<34} {l.autor[:24]:<24} {l.ano:>4}  {disp}")


def _executar(args, bib: Biblioteca) -> None:
    if args.comando == "livro":
        if args.acao == "adicionar":
            l = bib.cadastrar_livro(args.titulo, args.autor, args.ano, args.exemplares)
            print(f"Livro #{l.id} cadastrado: {l.titulo}")
        elif args.acao == "listar":
            _livros(bib, bib.listar_livros())
        elif args.acao == "buscar":
            _livros(bib, bib.buscar_livros(args.termo))

    elif args.comando == "membro":
        if args.acao == "adicionar":
            m = bib.cadastrar_membro(args.nome, args.email)
            print(f"Membro #{m.id} cadastrado: {m.nome}")
        else:
            for m in bib.listar_membros():
                print(f"{m.id:>3}  {m.nome:<28} {m.email}")

    elif args.comando == "emprestar":
        e = bib.emprestar(args.livro_id, args.membro_id)
        livro = bib.obter_livro(e.livro_id)
        print(f"Empréstimo #{e.id}: '{livro.titulo}' — devolver até {e.data_prevista:%d/%m/%Y}")

    elif args.comando == "devolver":
        e = bib.devolver(args.emprestimo_id)
        print(f"Empréstimo #{e.id} devolvido em {e.data_devolucao:%d/%m/%Y}")

    elif args.comando == "emprestimos":
        ativos = bib.emprestimos_ativos(args.membro)
        if not ativos:
            print("Nenhum empréstimo ativo.")
        for e in ativos:
            livro, membro = bib.obter_livro(e.livro_id), bib.obter_membro(e.membro_id)
            print(f"#{e.id:<3} {livro.titulo[:30]:<30} {membro.nome:<22} até {e.data_prevista:%d/%m/%Y}")

    elif args.comando == "servidor":
        _servidor(bib, args.porta)

    elif args.comando == "exemplo":
        _popular_exemplo(bib)
        print("Acervo de exemplo criado.")


def _popular_exemplo(bib: Biblioteca) -> None:
    acervo = [
        ("Dom Casmurro", "Machado de Assis", 1899, 2),
        ("Memórias Póstumas de Brás Cubas", "Machado de Assis", 1881, 1),
        ("Grande Sertão: Veredas", "João Guimarães Rosa", 1956, 1),
        ("A Hora da Estrela", "Clarice Lispector", 1977, 3),
        ("Vidas Secas", "Graciliano Ramos", 1938, 2),
        ("O Cortiço", "Aluísio Azevedo", 1890, 1),
        ("Capitães da Areia", "Jorge Amado", 1937, 2),
        ("Torto Arado", "Itamar Vieira Junior", 2019, 2),
    ]
    for titulo, autor, ano, ex in acervo:
        bib.cadastrar_livro(titulo, autor, ano, ex)
    for nome, email in [
        ("Ana Souza", "ana@exemplo.com"),
        ("Bruno Lima", "bruno@exemplo.com"),
        ("Carla Mendes", "carla@exemplo.com"),
    ]:
        bib.cadastrar_membro(nome, email)

    # Empréstimos no passado para que existam casos em dia e atrasados.
    relogio_original = bib.relogio
    hoje = relogio_original.hoje()
    for livro_id, membro_id, dias_atras in [(1, 1, 20), (3, 1, 3), (5, 2, 30), (8, 3, 10)]:
        bib.relogio = RelogioFixo(hoje - timedelta(days=dias_atras))
        bib.emprestar(livro_id, membro_id)
    bib.relogio = relogio_original


def _servidor(bib: Biblioteca, porta: int) -> None:
    from .web import criar_servidor

    if not bib.repo.livros:
        _popular_exemplo(bib)
        print("Base vazia: acervo de exemplo criado.")
    servidor = criar_servidor(bib.repo, porta)
    print(f"Biblioteca no ar em http://localhost:{porta}  (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


def main(argv: list[str] | None = None) -> int:
    args = _criar_parser().parse_args(argv)
    relogio = RelogioFixo(args.hoje) if args.hoje else RelogioSistema()
    bib = Biblioteca(Repositorio(args.db), relogio)
    try:
        _executar(args, bib)
    except ErroBiblioteca as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    return 0
