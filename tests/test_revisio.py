import unittest
from unittest import mock

from fauna import revisio
from fauna.identificador import carrega_vigilats, noms_possibles


def classifica_falsa(especie, mes, confianca, llista):
    """Substitueix classifica() per provar només el que passa sense data."""
    if especie == "estiuenca":
        return "habitual" if 4 <= mes <= 8 else "inesperada"
    return especie


@mock.patch.object(revisio, "classifica", classifica_falsa)
class TestSenseData(unittest.TestCase):
    def test_amb_mes_fa_el_mateix_que_classifica(self):
        self.assertEqual(revisio.resultat("estiuenca", 5, 0.9, {}), "habitual")
        self.assertEqual(revisio.resultat("estiuenca", 1, 0.9, {}), "inesperada")

    def test_sense_mes_si_la_data_no_hi_fa_res(self):
        self.assertEqual(revisio.resultat("inesperada", None, 0.9, {}), "inesperada")
        self.assertEqual(revisio.resultat("dubtosa", None, 0.1, {}), "dubtosa")

    def test_sense_mes_si_depen_del_mes(self):
        self.assertEqual(revisio.resultat("estiuenca", None, 0.9, {}), revisio.SENSE_DATA)


class TestNoms(unittest.TestCase):
    def test_afegeix_vigilats_sense_repetir(self):
        self.assertEqual(noms_possibles({"b": 1, "a": 1}, {"c", "a"}), ["b", "a", "c"])

    def test_vigilats_reals(self):
        vigilats = carrega_vigilats()
        self.assertIn("Threskiornis aethiopicus", vigilats)
        self.assertIn("Acridotheres tristis", vigilats)


if __name__ == "__main__":
    unittest.main()
