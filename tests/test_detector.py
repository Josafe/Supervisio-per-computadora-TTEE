import unittest

from fauna.detector import quadrat, sense_repetits, solapament


class TestQuadrat(unittest.TestCase):
    def test_centrat_amb_marge(self):
        self.assertEqual(quadrat((400, 450, 500, 550), 1000, 1000), (380, 430, 520, 570))

    def test_caixa_allargada_dona_un_quadrat(self):
        x1, y1, x2, y2 = quadrat((300, 480, 500, 520), 1000, 1000)
        self.assertEqual((x2 - x1, y2 - y1), (280, 280))

    def test_a_la_vora_es_desplaca_i_no_surt(self):
        self.assertEqual(quadrat((0, 0, 100, 100), 1000, 1000), (0, 0, 140, 140))
        self.assertEqual(quadrat((900, 900, 1000, 1000), 1000, 1000), (860, 860, 1000, 1000))

    def test_ocell_mes_gran_que_un_costat(self):
        self.assertEqual(quadrat((0, 0, 800, 300), 800, 300), (0, 0, 800, 300))

    def test_mai_es_buit(self):
        x1, y1, x2, y2 = quadrat((10, 10, 10.1, 10.1), 100, 100)
        self.assertTrue(x2 > x1 and y2 > y1)


class TestSenseRepetits(unittest.TestCase):
    CAIXA, GAIREBE, LLUNY = (0, 0, 100, 100), (0, 0, 100, 95), (500, 500, 600, 600)

    def queden(self, *objectes):
        return [objectes[i][0] for i in sense_repetits(objectes)]

    def test_solapament(self):
        self.assertEqual(solapament(self.CAIXA, self.CAIXA), 1)
        self.assertEqual(solapament(self.CAIXA, self.LLUNY), 0)
        self.assertAlmostEqual(solapament((0, 0, 10, 10), (5, 0, 15, 10)), 1 / 3)

    def test_guanya_el_nom_mes_segur(self):
        self.assertEqual(self.queden(("ovella", self.CAIXA, 0.4), ("vaca", self.GAIREBE, 0.6)), ["vaca"])
        self.assertEqual(self.queden(("ovella", self.CAIXA, 0.4), ("ocell", self.GAIREBE, 0.9)), ["ocell"])

    def test_un_ocell_no_es_perd_mai(self):
        self.assertEqual(self.queden(("ocell", self.CAIXA, 0.3), ("gos", self.GAIREBE, 0.9)), ["ocell", "gos"])

    def test_no_treu_ni_els_llunyans_ni_els_del_mateix_tipus(self):
        self.assertEqual(self.queden(("gos", self.CAIXA, 0.4), ("ocell", self.LLUNY, 0.9)), ["gos", "ocell"])
        self.assertEqual(self.queden(("gos", self.CAIXA, 0.4), ("gos", self.GAIREBE, 0.9)), ["gos", "gos"])


if __name__ == "__main__":
    unittest.main()
