"""La mida de les aus (RF-44)."""
import unittest

from fauna.avisos import carrega_noms
from fauna.fitxes import carrega_fitxes, mida
from scripts.classifica_fauna import sinonims_segurs


class TestMida(unittest.TestCase):
    def test_els_quatre_grups(self):
        self.assertEqual([mida(p) for p in ("", None, "5.2", "29.9", "30", "199", "200", "999", "1000", "10500")],
                         ["", "", "molt petita", "molt petita", "petita", "petita", "mitjana", "mitjana", "gran", "gran"])

    def test_aus_conegudes(self):
        fitxes = carrega_fitxes()
        for especie, grup in (("Erithacus rubecula", "molt petita"), ("Turdus merula", "petita"), ("Chroicocephalus ridibundus", "mitjana"),
                              ("Ichthyaetus audouinii", "mitjana"), ("Saxicola rubicola", "molt petita"), ("Ardea cinerea", "gran"),
                              ("Pavo cristatus", "gran"), ("Curruca melanocephala", "molt petita")):
            self.assertEqual(mida(fitxes[especie]["pes"]), grup, especie)

    def test_la_mida_no_es_la_d_una_especie_veina(self):
        """GBIF dona per sinònim de Larus cachinnans l'argentatus, que és una altra gavina."""
        self.assertEqual(sinonims_segurs("Larus cachinnans", {"Larus cachinnans": ["Larus argentatus"]}), [])
        self.assertEqual(sinonims_segurs("Spatula clypeata", {"Spatula clypeata": ["Anas clypeata"]}), ["Anas clypeata"])

    def test_la_gallina_es_diu_gallina(self):
        """I no se'n diu el pes: a la font només hi ha el del gall salvatge."""
        self.assertEqual(carrega_fitxes()["Gallus gallus"]["pes"], "")
        self.assertEqual(carrega_noms()["Gallus gallus"], "Gall i gallina")


if __name__ == "__main__":
    unittest.main()
