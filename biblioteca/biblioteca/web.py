"""Interface web: API JSON + página estática, usando apenas a biblioteca padrão.

    python -m biblioteca servidor            # http://localhost:8000

A web só traduz HTTP <-> serviços. Regras de negócio continuam em servicos.py.
"""

from __future__ import annotations

import json
import mimetypes
import re
import threading
from dataclasses import asdict
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .erros import DadosInvalidos, ErroBiblioteca, NaoEncontrado
from .modelos import Emprestimo
from .relogio import RelogioFixo, RelogioSistema
from .repositorio import Repositorio
from .servicos import PRAZO_EMPRESTIMO_DIAS, Biblioteca

PASTA_ESTATICA = Path(__file__).parent / "web"


class AppWeb:
    """Estado do servidor: o repositório e a data simulada (se houver)."""

    def __init__(self, repo: Repositorio):
        self.repo = repo
        self.data_simulada: date | None = None
        self.trava = threading.Lock()

    def biblioteca(self) -> Biblioteca:
        relogio = RelogioFixo(self.data_simulada) if self.data_simulada else RelogioSistema()
        return Biblioteca(self.repo, relogio)

    # ------------------------------------------------------------ serialização
    def estado(self) -> dict:
        bib = self.biblioteca()
        return {
            "hoje": bib.relogio.hoje().isoformat(),
            "data_simulada": self.data_simulada is not None,
            "prazo_dias": PRAZO_EMPRESTIMO_DIAS,
            "livros": [
                {**asdict(l), "disponiveis": bib.exemplares_disponiveis(l.id)}
                for l in bib.listar_livros()
            ],
            "membros": [
                {**asdict(m), "emprestimos_ativos": len(bib.emprestimos_ativos(m.id))}
                for m in bib.listar_membros()
            ],
            "emprestimos": [
                self._emprestimo(bib, e)
                for e in sorted(self.repo.emprestimos.values(), key=lambda e: e.id, reverse=True)
            ],
        }

    @staticmethod
    def _emprestimo(bib: Biblioteca, e: Emprestimo) -> dict:
        return {
            "id": e.id,
            "livro_id": e.livro_id,
            "membro_id": e.membro_id,
            "livro_titulo": bib.obter_livro(e.livro_id).titulo,
            "membro_nome": bib.obter_membro(e.membro_id).nome,
            "data_emprestimo": e.data_emprestimo.isoformat(),
            "data_prevista": e.data_prevista.isoformat(),
            "data_devolucao": e.data_devolucao.isoformat() if e.data_devolucao else None,
            "ativo": e.ativo,
        }

    # ------------------------------------------------------------ rotas
    def tratar(self, metodo: str, caminho: str, corpo: dict) -> tuple[int, dict]:
        bib = self.biblioteca()

        if metodo == "GET" and caminho == "/api/estado":
            return 200, self.estado()

        if metodo == "POST" and caminho == "/api/livros":
            l = bib.cadastrar_livro(
                str(corpo.get("titulo", "")),
                str(corpo.get("autor", "")),
                _inteiro(corpo, "ano"),
                _inteiro(corpo, "exemplares", padrao=1),
            )
            return 201, asdict(l)

        if metodo == "POST" and caminho == "/api/membros":
            m = bib.cadastrar_membro(str(corpo.get("nome", "")), str(corpo.get("email", "")))
            return 201, asdict(m)

        if metodo == "POST" and caminho == "/api/emprestimos":
            e = bib.emprestar(_inteiro(corpo, "livro_id"), _inteiro(corpo, "membro_id"))
            return 201, self._emprestimo(bib, e)

        if metodo == "POST" and (m := re.fullmatch(r"/api/emprestimos/(\d+)/devolver", caminho)):
            e = bib.devolver(int(m.group(1)))
            return 200, self._emprestimo(bib, e)

        if metodo == "PUT" and caminho == "/api/hoje":
            valor = corpo.get("hoje")
            try:
                self.data_simulada = date.fromisoformat(valor) if valor else None
            except (TypeError, ValueError):
                raise DadosInvalidos(f"Data inválida: {valor!r}. Use AAAA-MM-DD.") from None
            return 200, {"hoje": self.biblioteca().relogio.hoje().isoformat(),
                         "data_simulada": self.data_simulada is not None}

        raise NaoEncontrado(f"Rota {metodo} {caminho} não existe.")


def _inteiro(corpo: dict, campo: str, padrao: int | None = None) -> int:
    valor = corpo.get(campo, padrao)
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise DadosInvalidos(f"Campo '{campo}' deve ser um número inteiro.") from None


def _criar_handler(app: AppWeb):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # silencia o log padrão por requisição
            pass

        def do_GET(self):
            if self.path.startswith("/api/"):
                return self._api("GET")
            self._estatico()

        def do_POST(self):
            self._api("POST")

        def do_PUT(self):
            self._api("PUT")

        def _api(self, metodo: str) -> None:
            try:
                tamanho = int(self.headers.get("Content-Length") or 0)
                bruto = self.rfile.read(tamanho) if tamanho else b""
                corpo = json.loads(bruto) if bruto else {}
                if not isinstance(corpo, dict):
                    raise DadosInvalidos("O corpo da requisição deve ser um objeto JSON.")
                with app.trava:
                    status, dados = app.tratar(metodo, self.path.split("?")[0], corpo)
            except json.JSONDecodeError:
                status, dados = 400, {"erro": "JSON inválido."}
            except NaoEncontrado as erro:
                status, dados = 404, {"erro": str(erro)}
            except ErroBiblioteca as erro:
                status, dados = 422, {"erro": str(erro)}
            self._responder(status, json.dumps(dados, ensure_ascii=False).encode("utf-8"),
                            "application/json; charset=utf-8")

        def _estatico(self) -> None:
            nome = self.path.split("?")[0].lstrip("/") or "index.html"
            arquivo = (PASTA_ESTATICA / nome).resolve()
            if PASTA_ESTATICA.resolve() not in arquivo.parents or not arquivo.is_file():
                return self._responder(404, b"Nao encontrado", "text/plain")
            tipo = mimetypes.guess_type(arquivo.name)[0] or "application/octet-stream"
            if tipo.startswith("text/") or tipo.endswith("javascript"):
                tipo += "; charset=utf-8"
            self._responder(200, arquivo.read_bytes(), tipo)

        def _responder(self, status: int, corpo: bytes, tipo: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

    return Handler


def criar_servidor(repo: Repositorio, porta: int = 8000, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    servidor = ThreadingHTTPServer((host, porta), _criar_handler(AppWeb(repo)))
    servidor.daemon_threads = True
    return servidor

