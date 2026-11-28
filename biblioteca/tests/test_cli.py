import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from biblioteca.cli import main


class TestCLI(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self._tmp.name) / "db.json")

    def tearDown(self):
        self._tmp.cleanup()

    def rodar(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            codigo = main(["--db", self.db, "--hoje", "2026-03-10", *args])
        return codigo, out.getvalue(), err.getvalue()

    def test_fluxo_emprestimo_e_devolucao(self):
        self.rodar("livro", "adicionar", "--titulo", "Vidas Secas", "--autor", "Graciliano Ramos", "--ano", "1938")
        self.rodar("membro", "adicionar", "--nome", "Ana", "--email", "ana@exemplo.com")

        codigo, saida, _ = self.rodar("emprestar", "1", "1")
        self.assertEqual(codigo, 0)
        self.assertIn("devolver até 24/03/2026", saida)

        _, saida, _ = self.rodar("emprestimos")
        self.assertIn("Vidas Secas", saida)

        codigo, saida, _ = self.rodar("devolver", "1")
        self.assertEqual(codigo, 0)
        self.assertIn("devolvido em 10/03/2026", saida)

    def test_erro_de_negocio_retorna_codigo_1(self):
        codigo, _, erro = self.rodar("emprestar", "42", "1")
        self.assertEqual(codigo, 1)
        self.assertIn("Livro 42 não encontrado", erro)

    def test_exemplo_popula_acervo(self):
        self.rodar("exemplo")
        _, saida, _ = self.rodar("livro", "buscar", "machado")
        self.assertIn("Dom Casmurro", saida)
        self.assertIn("Memórias Póstumas", saida)


if __name__ == "__main__":
    unittest.main()
