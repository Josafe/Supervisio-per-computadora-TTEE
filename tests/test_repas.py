import unittest

from fauna.filtres import Filtres, Regla
from fauna.repas import jutja

LLISTA = {"Egretta garzetta": {"recents": 500, "mesos": [9] * 12},
          "Hivernant petita": {"recents": 50, "mesos": [9] + [0] * 11}}
VIGILATS = {"Threskiornis aethiopicus"}


class TestJutja(unittest.TestCase):
    def jutja(self, veredicte, especie="", proposada="Egretta garzetta", mes=5, filtres=None):
        return jutja(proposada, mes, veredicte, especie, filtres or Filtres(), LLISTA, VIGILATS)

    def test_confirmar_i_corregir(self):
        self.assertEqual(self.jutja("confirmada"), ("Egretta garzetta", "habitual"))
        self.assertEqual(self.jutja("corregida", "Threskiornis aethiopicus"), ("Threskiornis aethiopicus", "vigilada"))
        for veredicte in ("no_ocell", "no_se"):
            self.assertEqual(self.jutja(veredicte), ("", veredicte))

    def test_la_persona_treu_el_dubte_pero_no_la_falta_de_data(self):
        self.assertEqual(self.jutja("confirmada", proposada="Hivernant petita", mes=None)[1], "sense_data")

    def test_una_especie_que_no_es_a_cap_llista_es_inesperada(self):
        self.assertEqual(self.jutja("corregida", "Pelecanus onocrotalus")[1], "inesperada")

    def test_objectes_que_no_son_ocells(self):
        seus = Filtres(objectes={"gos": Regla("avisa"), "barca": Regla("registra")})
        for veredicte, especie, que in (("confirmada", "", "objecte"), ("corregida", "barca", "registrat"),
                                        ("corregida", "gat", "descartat"), ("corregida", "Egretta garzetta", "habitual")):
            with self.subTest(especie=especie):
                self.assertEqual(self.jutja(veredicte, especie, "gos", None, seus)[1], que)

    def test_rebutja_respostes_dolentes(self):
        for veredicte, especie in (("inventat", ""), ("corregida", ""), ("corregida", "ibis"), ("corregida", "=1+1")):
            with self.subTest(veredicte=veredicte, especie=especie), self.assertRaises(ValueError):
                self.jutja(veredicte, especie)


if __name__ == "__main__":
    unittest.main()
