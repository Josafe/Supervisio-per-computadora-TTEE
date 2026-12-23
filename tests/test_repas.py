import csv
import tempfile
import unittest
from pathlib import Path

from fauna.filtres import Filtres, Regla, escriu
from fauna.repas import Repas

LLISTA = {"Egretta garzetta": {"recents": 500, "mesos": [9] * 12},
          "Hivernant petita": {"recents": 50, "mesos": [9] + [0] * 11}}
VIGILATS = {"Threskiornis aethiopicus"}
FILES = [("cua/1.jpg", "Egretta garzetta", 0.3, "dubtosa", 5),
         ("avisos/2.jpg", "Threskiornis aethiopicus", 0.8, "vigilada", 5),
         ("avisos/3.jpg", "Threskiornis aethiopicus", 0.9, "vigilada", 5),
         ("", "Egretta garzetta", 0.9, "habitual", 5),
         ("cua/4.jpg", "Hivernant petita", 0.9, "sense_data", "")]


class TestRepas(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = Path(carpeta.name)
        self.taula(["retall", "proposada", "confianca", "resultat", "mes"], FILES)
        escriu(self.carpeta / "filtres.json", Filtres())
        self.repas = self.obre()

    def taula(self, columnes, files):
        with (self.carpeta / "taula.csv").open("w", encoding="utf-8", newline="") as fitxer:
            csv.writer(fitxer).writerows([columnes, *files])

    def obre(self):
        return Repas(self.carpeta, LLISTA, VIGILATS)

    def resultat(self, i):
        return self.repas.fets[self.repas.casos[i]["retall"]]["resultat"]

    def test_primer_els_avisos_mes_segurs_i_sense_els_habituals(self):
        self.assertEqual([c["retall"] for c in self.repas.casos],
                         ["avisos/3.jpg", "avisos/2.jpg", "cua/4.jpg", "cua/1.jpg"])

    def test_resum(self):
        self.repas.apunta(0, "confirmada")
        self.repas.apunta(1, "corregida", "Egretta garzetta")  # avís fals
        self.repas.apunta(3, "corregida", "Threskiornis aethiopicus")  # era a la cua i havia d'avisar
        self.assertEqual(self.repas.resum(), {
            "total": 4, "repassats": 3, "identificats": 3, "encerts": 1, "avisos": 2, "avisos_certs": 1, "de_la_cua": 1,
            "especies": [("Threskiornis aethiopicus", 2)]})

    def test_no_ho_se_no_compta_com_a_error(self):
        self.repas.apunta(0, "no_se")
        self.assertEqual((self.repas.resum()["repassats"], self.repas.resum()["avisos"]), (1, 0))

    def test_no_es_cap_ocell_es_un_avis_fals(self):
        self.repas.apunta(0, "no_ocell")
        self.assertEqual((self.repas.resum()["avisos"], self.repas.resum()["avisos_certs"]), (1, 0))

    def test_la_persona_treu_el_dubte_pero_no_la_falta_de_data(self):
        self.repas.apunta(3, "confirmada")
        self.repas.apunta(2, "confirmada")
        self.assertEqual((self.resultat(3), self.resultat(2)), ("habitual", "sense_data"))

    def test_una_especie_que_no_es_a_cap_llista_es_inesperada(self):
        self.repas.apunta(0, "corregida", "Pelecanus onocrotalus")
        self.assertEqual(self.resultat(0), "inesperada")

    def test_objectes_que_no_son_ocells(self):
        self.taula(["retall", "objecte", "proposada", "confianca", "resultat", "mes"],
                   [("avisos/1.jpg", "gos", "gos", 0.8, "objecte", "")])
        escriu(self.carpeta / "filtres.json", Filtres(objectes={"gos": Regla("avisa"), "barca": Regla("registra")}))
        self.repas = self.obre()
        for veredicte, especie, que in (("confirmada", "", "objecte"), ("corregida", "barca", "registrat"),
                                        ("corregida", "gat", "descartat"), ("corregida", "Egretta garzetta", "habitual")):
            with self.subTest(especie=especie):
                self.repas.apunta(0, veredicte, especie)
                self.assertEqual(self.resultat(0), que)

    def test_es_desa_i_es_pot_esborrar(self):
        self.repas.apunta(0, "confirmada")
        self.assertEqual(self.obre().fets, self.repas.fets)
        self.repas.apunta(0, None)
        self.assertEqual(self.obre().fets, {})

    def test_rebutja_dades_dolentes_sense_perdre_res(self):
        self.repas.apunta(0, "confirmada")
        for veredicte, especie in (("inventat", ""), ("corregida", ""), ("corregida", "ibis"), ("corregida", "=1+1")):
            with self.subTest(veredicte=veredicte, especie=especie), self.assertRaises(ValueError):
                self.repas.apunta(0, veredicte, especie)
        self.assertEqual(self.obre().fets["avisos/3.jpg"]["veredicte"], "confirmada")

    def test_resultats_d_una_versio_anterior(self):
        self.taula(["proposada", "resultat"], [])
        with self.assertRaises(ValueError):
            self.obre()


if __name__ == "__main__":
    unittest.main()
