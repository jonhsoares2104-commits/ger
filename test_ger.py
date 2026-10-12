import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from ger import Repositorio, Tarefa, filtrar_e_ordenar, parse_data, texto_prazo


class TestParseData(unittest.TestCase):
    def test_formatos_validos(self):
        self.assertEqual(parse_data("25/12/2026"), "2026-12-25")
        self.assertEqual(parse_data("25/12/26"), "2026-12-25")
        self.assertEqual(parse_data("  "), None)

    def test_sem_ano_usa_ano_atual(self):
        self.assertTrue(parse_data("01/03").startswith(str(date.today().year)))

    def test_invalida(self):
        for ruim in ("abc", "32/01/2026", "10/13/2026"):
            with self.assertRaises(ValueError):
                parse_data(ruim)


class TestTarefa(unittest.TestCase):
    def test_atrasada_e_alternar(self):
        ontem = (date.today() - timedelta(days=1)).isoformat()
        t = Tarefa("x", prazo=ontem)
        self.assertTrue(t.atrasada())
        self.assertIn("atrasada 1d", texto_prazo(t))
        t.alternar()
        self.assertTrue(t.concluida and t.concluida_em)
        self.assertFalse(t.atrasada())
        t.alternar()
        self.assertIsNone(t.concluida_em)


class TestRepositorio(unittest.TestCase):
    def test_salvar_e_carregar(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = Path(d) / "t.json"
            r = Repositorio(caminho)
            r.tarefas.append(Tarefa("Estudar Python", "Alta", "Estudos", "2026-12-01"))
            r.salvar()
            r2 = Repositorio(caminho)
            self.assertEqual(len(r2.tarefas), 1)
            self.assertEqual(r2.tarefas[0].titulo, "Estudar Python")
            self.assertEqual(r2.categorias(), ["Estudos"])

    def test_arquivo_corrompido_vira_backup(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = Path(d) / "t.json"
            caminho.write_text("{quebrado", encoding="utf-8")
            r = Repositorio(caminho)
            self.assertEqual(r.tarefas, [])
            self.assertIsNotNone(r.aviso)
            self.assertTrue(caminho.with_suffix(".json.bak").exists())


class TestFiltro(unittest.TestCase):
    def setUp(self):
        hoje = date.today()
        self.a = Tarefa("Pagar boleto", "Alta", "Casa", (hoje - timedelta(days=2)).isoformat())
        self.b = Tarefa("Estudar", "Baixa", "Estudos", (hoje + timedelta(days=5)).isoformat())
        self.c = Tarefa("Mercado", "Média", "Casa")
        self.c.alternar()
        self.todas = [self.c, self.b, self.a]

    def test_filtros(self):
        self.assertEqual(filtrar_e_ordenar(self.todas, status="Atrasadas"), [self.a])
        self.assertEqual(filtrar_e_ordenar(self.todas, status="Concluídas"), [self.c])
        self.assertEqual(filtrar_e_ordenar(self.todas, categoria="Estudos"), [self.b])
        self.assertEqual(filtrar_e_ordenar(self.todas, busca="merc"), [self.c])

    def test_ordenacao_pendentes_primeiro(self):
        self.assertEqual(filtrar_e_ordenar(self.todas, ordem="Prazo"), [self.a, self.b, self.c])
        self.assertEqual(filtrar_e_ordenar(self.todas, ordem="Prioridade"), [self.a, self.b, self.c])


if __name__ == "__main__":
    unittest.main()