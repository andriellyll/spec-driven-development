"""Visualizador do /sdd — mostra as demandas de specs/ e seus artefatos, ao vivo.

    python .claude/skills/sdd/visualizador/servidor.py            # http://localhost:8765
    python .claude/skills/sdd/visualizador/servidor.py --specs outra/pasta --porta 9000

Somente leitura. As aprovações continuam acontecendo no Claude Code.
Usa apenas a biblioteca padrão do Python.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PASTA = Path(__file__).parent

FASES = [
    # (chave, nome exibido, arquivo, é portão?)
    ("1", "Pesquisa", "01-pesquisa.md", False),
    ("1.5", "Clarificação", "00-status.md", False),
    ("2", "Spec", "02-spec.md", True),
    ("3", "Plano", "03-plano.md", True),
    ("4", "Implementação", "04-implementacao.md", False),
    ("5", "Code review", "05-review.md", False),
    ("6", "Entrega", "06-entrega.md", True),
]

RE_DEMANDA = re.compile(r"^\d{3}-[\w-]+$")
RE_ARQUIVO = re.compile(r"^\d{2}-[\w-]+\.md$")
RE_LINHA_FASE = re.compile(r"^\|\s*([\d.]+)\s*\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|", re.M)


def _situacao(texto: str) -> str:
    t = texto.lower()
    if "❌" in texto or "cancel" in t:
        return "cancelada"
    if "👍" in texto or "aprovad" in t:
        return "aprovada"
    if "✅" in texto or "conclu" in t:
        return "concluida"
    if "🔄" in texto or "andamento" in t:
        return "andamento"
    return "pendente"


def _ler(caminho: Path) -> str:
    try:
        return caminho.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def resumo_demanda(pasta: Path) -> dict:
    arquivos = sorted(p for p in pasta.glob("*.md") if RE_ARQUIVO.match(p.name))
    nomes = {p.name for p in arquivos}
    status = _ler(pasta / "00-status.md")
    spec = _ler(pasta / "02-spec.md")
    plano = _ler(pasta / "03-plano.md")
    review = _ler(pasta / "05-review.md")

    # Situação de cada fase: tabela de 00-status.md; se ausente, infere pela existência do arquivo.
    da_tabela = {m.group(1): (_situacao(m.group(3)), m.group(4)) for m in RE_LINHA_FASE.finditer(status)}
    fases = []
    for chave, nome, arquivo, portao in FASES:
        situacao, quando = da_tabela.get(chave, ("pendente", ""))
        if situacao == "pendente" and arquivo in nomes and arquivo != "00-status.md":
            situacao = "concluida"
        fases.append({"chave": chave, "nome": nome, "arquivo": arquivo, "portao": portao,
                      "situacao": situacao, "quando": quando})

    titulo = pasta.name
    if m := re.search(r"^#\s+Spec\s+—\s+(.+)$", spec, re.M):
        if "<" not in m.group(1):
            titulo = m.group(1).strip()

    vereditos = re.findall(r"\*\*Veredito:\*\*\s*([^\n]+)", review)
    veredito = vereditos[-1].strip() if vereditos else None
    if veredito and "|" in veredito:  # ainda é o texto do template
        veredito = None

    return {
        "id": pasta.name,
        "titulo": titulo,
        "fases": fases,
        "arquivos": [{"nome": p.name, "mtime": p.stat().st_mtime, "tamanho": p.stat().st_size} for p in arquivos],
        "atualizado": max((p.stat().st_mtime for p in arquivos), default=pasta.stat().st_mtime),
        "metricas": {
            "requisitos": len(set(re.findall(r"\*\*RF-\d+\*\*", spec))),
            "criterios": len(set(re.findall(r"\*\*CA-\d+\*\*", spec))),
            "tarefas_feitas": len(re.findall(r"^\s*- \[[xX]\] \*\*T-", plano, re.M)),
            "tarefas_total": len(re.findall(r"^\s*- \[[ xX]\] \*\*T-", plano, re.M)),
            "rodadas_review": len(re.findall(r"^## Rodada", review, re.M)),
            "veredito": veredito,
        },
    }


def criar_handler(pasta_specs: Path):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/api/saude":
                return self._json({"ok": True, "specs": str(pasta_specs.resolve())})
            if url.path == "/api/demandas":
                pastas = [p for p in pasta_specs.glob("*") if p.is_dir() and RE_DEMANDA.match(p.name)] \
                    if pasta_specs.is_dir() else []
                demandas = sorted((resumo_demanda(p) for p in pastas), key=lambda d: d["id"], reverse=True)
                return self._json({"specs": str(pasta_specs.resolve()), "demandas": demandas})
            if url.path == "/api/arquivo":
                q = parse_qs(url.query)
                demanda, nome = q.get("demanda", [""])[0], q.get("nome", [""])[0]
                if not (RE_DEMANDA.match(demanda) and RE_ARQUIVO.match(nome)):
                    return self._enviar(400, b"parametros invalidos", "text/plain")
                arquivo = pasta_specs / demanda / nome
                if not arquivo.is_file():
                    return self._enviar(404, b"nao encontrado", "text/plain")
                return self._enviar(200, arquivo.read_bytes(), "text/markdown; charset=utf-8")
            self._estatico(url.path)

        def _estatico(self, caminho: str) -> None:
            nome = caminho.lstrip("/") or "index.html"
            arquivo = (PASTA / nome).resolve()
            permitido = arquivo.suffix in {".html", ".js", ".css"} and PASTA.resolve() in arquivo.parents
            if not permitido or not arquivo.is_file():
                return self._enviar(404, b"nao encontrado", "text/plain")
            tipos = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}
            self._enviar(200, arquivo.read_bytes(), tipos[arquivo.suffix] + "; charset=utf-8")

        def _json(self, dados) -> None:
            self._enviar(200, json.dumps(dados, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _enviar(self, status: int, corpo: bytes, tipo: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

    return Handler


def main() -> None:
    p = argparse.ArgumentParser(description="Visualizador das demandas do /sdd")
    p.add_argument("--specs", default="specs", help="pasta com as demandas (padrão: ./specs)")
    p.add_argument("--porta", type=int, default=8765)
    p.add_argument("--abrir", action="store_true", help="abre o navegador")
    args = p.parse_args()

    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")

    servidor = ThreadingHTTPServer(("127.0.0.1", args.porta), criar_handler(Path(args.specs)))
    servidor.daemon_threads = True
    url = f"http://localhost:{args.porta}"
    print(f"📖 Visualizador SDD em {url}  (lendo {Path(args.specs).resolve()})")
    if args.abrir:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
