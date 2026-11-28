import json
import threading
import unittest
import urllib.error
import urllib.request

from biblioteca.repositorio import Repositorio
from biblioteca.web import criar_servidor


class TestWeb(unittest.TestCase):
    def setUp(self):
        self.servidor = criar_servidor(Repositorio(), porta=0)
        self.base = f"http://127.0.0.1:{self.servidor.server_address[1]}"
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.chamar("PUT", "/api/hoje", {"hoje": "2026-03-10"})

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()

    def chamar(self, metodo, caminho, corpo=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(self.base + caminho, data=dados, method=metodo,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as erro:
            return erro.code, json.loads(erro.read())

    def test_fluxo_emprestimo_pela_api(self):
        self.assertEqual(self.chamar("POST", "/api/livros", {"titulo": "Vidas Secas", "autor": "Graciliano Ramos", "ano": 1938})[0], 201)
        self.assertEqual(self.chamar("POST", "/api/membros", {"nome": "Ana", "email": "ana@exemplo.com"})[0], 201)

        status, e = self.chamar("POST", "/api/emprestimos", {"livro_id": 1, "membro_id": 1})
        self.assertEqual(status, 201)
        self.assertEqual(e["data_prevista"], "2026-03-24")
        self.assertEqual(e["livro_titulo"], "Vidas Secas")

        _, estado = self.chamar("GET", "/api/estado")
        self.assertEqual(estado["hoje"], "2026-03-10")
        self.assertTrue(estado["data_simulada"])
        self.assertEqual(estado["livros"][0]["disponiveis"], 0)
        self.assertEqual(estado["membros"][0]["emprestimos_ativos"], 1)

        status, e = self.chamar("POST", "/api/emprestimos/1/devolver")
        self.assertEqual(status, 200)
        self.assertFalse(e["ativo"])

    def test_erro_de_regra_retorna_422_com_mensagem(self):
        self.chamar("POST", "/api/livros", {"titulo": "Livro", "autor": "Autor", "ano": 2000})
        status, corpo = self.chamar("POST", "/api/emprestimos", {"livro_id": 1, "membro_id": 99})
        self.assertEqual(status, 404)
        self.assertIn("Membro 99", corpo["erro"])
        status, corpo = self.chamar("POST", "/api/livros", {"titulo": "", "autor": "X", "ano": 2000})
        self.assertEqual(status, 422)

    def test_campo_numerico_invalido(self):
        status, corpo = self.chamar("POST", "/api/livros", {"titulo": "T", "autor": "A", "ano": "abc"})
        self.assertEqual(status, 422)
        self.assertIn("ano", corpo["erro"])

    def test_data_simulada_pode_ser_removida(self):
        _, r = self.chamar("PUT", "/api/hoje", {"hoje": None})
        self.assertFalse(r["data_simulada"])
        status, _ = self.chamar("PUT", "/api/hoje", {"hoje": "31/12/2026"})
        self.assertEqual(status, 422)

    def test_pagina_inicial_e_servida(self):
        with urllib.request.urlopen(self.base + "/") as resp:
            self.assertIn("Biblioteca", resp.read().decode("utf-8"))

    def test_nao_serve_arquivos_fora_da_pasta_web(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(self.base + "/../servicos.py")
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
