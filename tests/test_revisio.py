import unittest
from unittest import mock

from fauna import revisio
from fauna.identificador import carrega_llistes, carrega_vigilats, noms_possibles


def classifica_falsa(especie, mes, confianca, llista):
    """Substitueix classifica() per provar només el que passa sense data."""
    if especie == "estiuenca":
        return "habitual" if 4 <= mes <= 8 else "inesperada"
    return especie


@mock.patch.object(revisio, "classifica", classifica_falsa)
class TestSenseData(unittest.TestCase):
    def test_amb_mes_fa_el_mateix_que_classifica(self):
        self.assertEqual(revisio.resultat("estiuenca", 5, 0.9, {}, set()), "habitual")
        self.assertEqual(revisio.resultat("estiuenca", 1, 0.9, {}, set()), "inesperada")

    def test_sense_mes_si_la_data_no_hi_fa_res(self):
        self.assertEqual(revisio.resultat("inesperada", None, 0.9, {}, set()), "inesperada")
        self.assertEqual(revisio.resultat("dubtosa", None, 0.1, {}, set()), "dubtosa")

    def test_sense_mes_si_depen_del_mes(self):
        self.assertEqual(revisio.resultat("estiuenca", None, 0.9, {}, set()), revisio.SENSE_DATA)

    def test_vigilada_avisa_encara_que_sigui_habitual(self):
        for mes in (5, 1, None):
            with self.subTest(mes=mes):
                self.assertEqual(revisio.resultat("estiuenca", mes, 0.9, {}, {"estiuenca"}), revisio.VIGILADA)

    def test_vigilada_dubtosa_va_a_la_cua(self):
        for mes in (5, None):
            with self.subTest(mes=mes):
                self.assertEqual(revisio.resultat("dubtosa", mes, 0.1, {}, {"dubtosa"}), "dubtosa")

    def test_cap_resultat_avisa_i_va_a_la_cua_alhora(self):
        self.assertFalse(revisio.AVISEN & revisio.A_LA_CUA)


class TestAltresAnimals(unittest.TestCase):
    """RF-23: el mes no hi compta, i una espècie poc vista va a la cua en lloc d'avisar."""

    LLISTA = {"granota": {"recents": 50, "mesos": [0] * 12, "grup": "amfibi"},
              "anguila": {"recents": 2, "mesos": [0] * 12, "grup": "peix"}}

    def test_cada_cas(self):
        for especie, confianca, vigilats, que in (
                ("granota", 0.9, set(), "habitual"), ("anguila", 0.9, set(), revisio.POC_VISTA),
                ("granota", 0.9, {"granota"}, revisio.VIGILADA), ("granota", 0.5, {"granota"}, "dubtosa")):
            for mes in (1, None):
                with self.subTest(especie=especie, confianca=confianca, vigilats=vigilats, mes=mes):
                    self.assertEqual(revisio.resultat(especie, mes, confianca, self.LLISTA, vigilats), que)

    def test_els_llindars_de_la_camera_hi_valen(self):
        self.assertEqual(revisio.resultat("anguila", 5, 0.7, self.LLISTA, set(), minim_recents=2), "habitual")
        self.assertEqual(revisio.resultat("anguila", 5, 0.7, self.LLISTA, set(), confianca_minima=0.8), "dubtosa")


class TestNoms(unittest.TestCase):
    def test_afegeix_vigilats_sense_repetir(self):
        self.assertEqual(noms_possibles({"b": 1, "a": 1}, {"c", "a"}), ["b", "a", "c"])

    def test_vigilats_reals(self):
        vigilats = carrega_vigilats()
        self.assertIn("Threskiornis aethiopicus", vigilats)
        self.assertIn("Acridotheres tristis", vigilats)

    def test_les_llistes_de_debo(self):
        llistes = carrega_llistes()
        self.assertFalse(set(llistes.ocells) & set(llistes.altres))
        self.assertEqual(set(llistes.ocells) | set(llistes.altres), set(llistes.llista) | llistes.vigilats)
        self.assertNotIn("grup", llistes.llista["Egretta garzetta"])
        self.assertEqual(llistes.llista["Anguilla anguilla"]["grup"], "peix")
        self.assertEqual({e: e in llistes.vigilats for e in
                          ("Lithobates catesbeianus", "Trachemys scripta", "Callinectes sapidus", "Mauremys leprosa")},
                         {"Lithobates catesbeianus": True, "Trachemys scripta": True, "Callinectes sapidus": True,
                          "Mauremys leprosa": False})


if __name__ == "__main__":
    unittest.main()
