import tempfile
import unittest
from datetime import date
from pathlib import Path

from biblioteca.relogio import RelogioFixo
from biblioteca.repositorio import Repositorio
from biblioteca.servicos import Biblioteca


class TestRepositorio(unittest.TestCase):
    def test_dados_sobrevivem_a_reabertura(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "dados.json"
            bib = Biblioteca(Repositorio(caminho), RelogioFixo(date(2026, 1, 5)))
            livro = bib.cadastrar_livro("Torto Arado", "Itamar Vieira Junior", 2019)
            membro = bib.cadastrar_membro("Ana", "ana@exemplo.com")
            e = bib.emprestar(livro.id, membro.id)
            bib.devolver(e.id)

            reaberto = Repositorio(caminho)
            self.assertEqual(reaberto.livros[livro.id].titulo, "Torto Arado")
            self.assertEqual(reaberto.membros[membro.id].email, "ana@exemplo.com")
            self.assertEqual(reaberto.emprestimos[e.id].data_devolucao, date(2026, 1, 5))

    def test_repositorio_em_memoria_nao_grava(self):
        repo = Repositorio()
        repo.salvar()  # não deve falhar
        self.assertIsNone(repo.caminho)


if __name__ == "__main__":
    unittest.main()
