import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fauna import filtres, revisio
from fauna.filtres import DESCARTAT, Filtres, decideix, es_dins, per_que_descarta

MIDA = (1000, 500)
ESQUERRA = [[0, 0], [0.5, 0], [0.5, 1], [0, 1]]


def classifica_falsa(especie, mes, confianca, llista, confianca_minima=0.6, minim_recents=10):
    if confianca < confianca_minima:
        return "dubtosa"
    return "habitual" if llista.get(especie, 0) >= minim_recents else "inesperada"


class TestCaixa(unittest.TestCase):
    def test_per_defecte_nomes_mira_el_detector(self):
        self.assertIsNone(per_que_descarta((0, 0, 5, 5), 0.3, MIDA, Filtres()))
        self.assertIn("segur", per_que_descarta((0, 0, 5, 5), 0.29, MIDA, Filtres()))

    def test_mida(self):
        f = Filtres(mida_minima=0.01)  # 5.000 píxels
        self.assertIsNone(per_que_descarta((0, 0, 100, 50), 0.9, MIDA, f))
        self.assertEqual(per_que_descarta((0, 0, 100, 49), 0.9, MIDA, f), "massa petit")

    def test_zona_mira_el_centre_de_l_ocell(self):
        f = Filtres(zona=ESQUERRA)
        self.assertIsNone(per_que_descarta((400, 100, 580, 200), 0.9, MIDA, f))
        self.assertEqual(per_que_descarta((420, 100, 600, 200), 0.9, MIDA, f), "fora de la zona")

    def test_zona_amb_forma_de_l(self):
        ela = [[0, 0], [1, 0], [1, 0.5], [0.5, 0.5], [0.5, 1], [0, 1]]
        self.assertTrue(es_dins((0.25, 0.75), ela))
        self.assertTrue(es_dins((0.75, 0.25), ela))
        self.assertFalse(es_dins((0.75, 0.75), ela))


@mock.patch.object(revisio, "classifica", classifica_falsa)
class TestDecideix(unittest.TestCase):
    def test_els_llindars_arriben_a_classifica(self):
        llista = {"rara": 5}
        self.assertEqual(decideix("rara", 5, 0.7, Filtres(), llista, set()), "inesperada")
        self.assertEqual(decideix("rara", 5, 0.7, Filtres(minim_recents=5), llista, set()), "habitual")
        self.assertEqual(decideix("rara", 5, 0.7, Filtres(confianca_minima=0.8), llista, set()), "dubtosa")

    def test_especies_vigilades_i_ignorades(self):
        llista = {"gavina": 50}
        self.assertEqual(decideix("gavina", 5, 0.9, Filtres(vigilades=["gavina"]), llista, set()), "vigilada")
        self.assertEqual(decideix("gavina", 5, 0.9, Filtres(ignorades=["gavina"]), llista, set()), DESCARTAT)


class TestDesar(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = Path(carpeta.name)
        canvi = mock.patch.object(filtres, "CARPETA", self.carpeta)
        canvi.start()
        self.addCleanup(canvi.stop)

    def test_desar_i_carregar(self):
        f = Filtres(zona=ESQUERRA, linia=[0, 0, 1, 1], ignorades=["Anas platyrhynchos"], minim_recents=3)
        filtres.desa("llacuna-1", f)
        self.assertEqual(filtres.carrega("llacuna-1"), f)
        self.assertEqual(filtres.desats(), ["general", "llacuna-1"])

    def test_general_existeix_sempre_i_la_resta_no(self):
        self.assertEqual(filtres.carrega(), Filtres())
        with self.assertRaises(FileNotFoundError):
            filtres.carrega("no-hi-es")

    def test_noms_que_sortirien_de_la_carpeta(self):
        for nom in ("../fora", "a/b", "a\\b", "", "C:x", "nom.json"):
            with self.subTest(nom=nom), self.assertRaises(ValueError):
                filtres.desa(nom, Filtres())

    def test_fitxer_amb_valors_dolents(self):
        for dades in ({"confianca_minima": 2}, {"confianca_minima": "0.5"}, {"confianca_minima": float("nan")},
                      {"zona": [[0, 0], [1, 1]]}, {"zona": [[0, 0], [1, 1], [2, 0]]}, {"linia": [0, 1]},
                      {"minim_recents": -1}, {"minim_recents": 1.5}, {"inventat": 1}, [],
                      {"vigilades": ["a"], "ignorades": ["a"]}):
            (self.carpeta / "x.json").write_text(json.dumps(dades), encoding="utf-8")
            with self.subTest(dades=dades), self.assertRaises(ValueError):
                filtres.carrega("x")


if __name__ == "__main__":
    unittest.main()
