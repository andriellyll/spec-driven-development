import unittest
from datetime import date

from biblioteca.erros import DadosInvalidos, NaoEncontrado, RegraViolada
from biblioteca.relogio import RelogioFixo
from biblioteca.repositorio import Repositorio
from biblioteca.servicos import PRAZO_EMPRESTIMO_DIAS, Biblioteca


class BaseBiblioteca(unittest.TestCase):
    def setUp(self):
        self.relogio = RelogioFixo(date(2026, 3, 10))
        self.bib = Biblioteca(Repositorio(), self.relogio)
        self.livro = self.bib.cadastrar_livro("Dom Casmurro", "Machado de Assis", 1899, exemplares=2)
        self.ana = self.bib.cadastrar_membro("Ana", "ana@exemplo.com")
        self.bruno = self.bib.cadastrar_membro("Bruno", "bruno@exemplo.com")


class TestLivros(BaseBiblioteca):
    def test_cadastro_gera_ids_sequenciais(self):
        outro = self.bib.cadastrar_livro("Vidas Secas", "Graciliano Ramos", 1938)
        self.assertEqual(outro.id, self.livro.id + 1)

    def test_titulo_obrigatorio(self):
        with self.assertRaises(DadosInvalidos):
            self.bib.cadastrar_livro("   ", "Alguém", 2000)

    def test_exemplares_minimo_um(self):
        with self.assertRaises(DadosInvalidos):
            self.bib.cadastrar_livro("Livro", "Autor", 2000, exemplares=0)

    def test_busca_por_titulo_ou_autor_ignora_maiusculas(self):
        self.bib.cadastrar_livro("Vidas Secas", "Graciliano Ramos", 1938)
        self.assertEqual([l.titulo for l in self.bib.buscar_livros("MACHADO")], ["Dom Casmurro"])
        self.assertEqual([l.titulo for l in self.bib.buscar_livros("secas")], ["Vidas Secas"])

    def test_livro_inexistente(self):
        with self.assertRaises(NaoEncontrado):
            self.bib.obter_livro(999)


class TestMembros(BaseBiblioteca):
    def test_email_duplicado_nao_permitido(self):
        with self.assertRaises(RegraViolada):
            self.bib.cadastrar_membro("Outra Ana", "ANA@exemplo.com")

    def test_email_invalido(self):
        with self.assertRaises(DadosInvalidos):
            self.bib.cadastrar_membro("Zé", "ze.exemplo.com")


class TestEmprestimos(BaseBiblioteca):
    def test_emprestimo_define_prazo(self):
        e = self.bib.emprestar(self.livro.id, self.ana.id)
        self.assertEqual(e.data_emprestimo, date(2026, 3, 10))
        self.assertEqual((e.data_prevista - e.data_emprestimo).days, PRAZO_EMPRESTIMO_DIAS)
        self.assertTrue(e.ativo)

    def test_emprestimo_reduz_disponibilidade(self):
        self.bib.emprestar(self.livro.id, self.ana.id)
        self.assertEqual(self.bib.exemplares_disponiveis(self.livro.id), 1)

    def test_sem_exemplares_disponiveis(self):
        self.bib.emprestar(self.livro.id, self.ana.id)
        self.bib.emprestar(self.livro.id, self.bruno.id)
        carla = self.bib.cadastrar_membro("Carla", "carla@exemplo.com")
        with self.assertRaises(RegraViolada):
            self.bib.emprestar(self.livro.id, carla.id)

    def test_membro_nao_pega_mesmo_livro_duas_vezes(self):
        self.bib.emprestar(self.livro.id, self.ana.id)
        with self.assertRaises(RegraViolada):
            self.bib.emprestar(self.livro.id, self.ana.id)

    def test_devolucao_registra_data_e_libera_exemplar(self):
        e = self.bib.emprestar(self.livro.id, self.ana.id)
        self.relogio.avancar(5)
        self.bib.devolver(e.id)
        self.assertEqual(e.data_devolucao, date(2026, 3, 15))
        self.assertEqual(self.bib.exemplares_disponiveis(self.livro.id), 2)

    def test_nao_devolve_duas_vezes(self):
        e = self.bib.emprestar(self.livro.id, self.ana.id)
        self.bib.devolver(e.id)
        with self.assertRaises(RegraViolada):
            self.bib.devolver(e.id)

    def test_emprestimos_ativos_filtra_por_membro(self):
        self.bib.emprestar(self.livro.id, self.ana.id)
        self.bib.emprestar(self.livro.id, self.bruno.id)
        self.assertEqual(len(self.bib.emprestimos_ativos()), 2)
        self.assertEqual([e.membro_id for e in self.bib.emprestimos_ativos(self.ana.id)], [self.ana.id])


if __name__ == "__main__":
    unittest.main()
