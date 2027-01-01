import unittest
from threading import Lock
from types import SimpleNamespace

from PIL import Image

from fauna.animals import ajunta_animals
from fauna.detector import SOLAPEN, TROS, Detector, a_dins, ajunta, quadrat, sense_repetits, solapament, tallat, trossos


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


class TestAjuntaAnimals(unittest.TestCase):
    def test_un_animal_de_cada_i_sense_gent(self):
        lluny, mateix = (500, 500, 600, 600), (0, 0, 100, 95)
        nous = [("animal", (0, 0, 100, 100), 0.5), ("animal", mateix, 0.4)]
        self.assertEqual(ajunta_animals(nous, [("vaca", mateix, 0.9), ("ocell", lluny, 0.3), ("persona", (0, 0, 9, 9), 0.9)]),
                         [("animal", mateix, 0.9), ("animal", lluny, 0.3)])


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


class TestTrossos(unittest.TestCase):
    ESQUERRA, DRETA, MIDA = (0, 0, 1280, 1080), (640, 0, 1920, 1080), (1920, 1080)

    def test_una_imatge_petita_no_es_talla(self):
        self.assertEqual(trossos(1280, 1280), [])
        self.assertEqual(trossos(1920, 1080), [self.ESQUERRA, self.DRETA])

    def test_cobreixen_tota_la_imatge_i_se_solapen(self):
        for llarg in range(1281, 6000, 37):
            talls = [(x1, x2) for x1, _, x2, _ in trossos(llarg, 100)]
            self.assertEqual((talls[0][0], talls[-1][1]), (0, llarg))
            self.assertTrue(all(x2 - x1 == TROS for x1, x2 in talls))
            self.assertTrue(all(a[1] - b[0] >= SOLAPEN - 1 for a, b in zip(talls, talls[1:])), llarg)

    def test_mes_petits(self):
        talls = trossos(1920, 1080, 640, 96)
        self.assertEqual((len(talls), talls[0], talls[-1]), (8, (0, 0, 640, 640), (1280, 440, 1920, 1080)))
        self.assertEqual(trossos(640, 480, 640, 96), [])

    def test_tallat_nomes_per_les_vores_de_dins(self):
        self.assertTrue(tallat((1200, 5, 1279, 50), self.ESQUERRA, self.MIDA))
        self.assertTrue(tallat((640, 5, 700, 50), self.DRETA, self.MIDA))
        self.assertFalse(tallat((0, 0, 50, 1080), self.ESQUERRA, self.MIDA))
        self.assertFalse(tallat((1800, 0, 1920, 1080), self.DRETA, self.MIDA))

    def test_a_dins(self):
        self.assertEqual(a_dins((0, 0, 100, 100), (10, 10, 20, 20)), 1)
        self.assertEqual(a_dins((0, 0, 10, 10), (5, 0, 15, 10)), 0.5)
        self.assertEqual(a_dins((0, 0, 10, 10), (20, 0, 30, 10)), 0)

    def ajunta(self, sencera, esquerra=(), dreta=()):
        return ajunta(list(sencera), [(self.ESQUERRA, list(esquerra)), (self.DRETA, list(dreta))], self.MIDA)

    def test_l_ocell_petit_que_nomes_es_veu_al_tros(self):
        gran, petit = ("ocell", (0, 0, 400, 400), 0.9), ("ocell", (900, 900, 930, 930), 0.4)
        self.assertEqual(self.ajunta([gran], [petit]), [gran, petit])

    def test_no_es_compta_dues_vegades(self):
        ocell, quasi = ("ocell", (700, 100, 760, 160), 0.6), ("ocell", (702, 101, 761, 160), 0.8)
        un = [("ocell", ocell[1], 0.8)]  # la caixa més gran i la confiança més alta
        self.assertEqual(self.ajunta([ocell], [quasi], [quasi]), un)
        self.assertEqual(self.ajunta([], [ocell], [quasi]), un)

    def test_un_tros_d_un_ocell_gran_no_es_un_altre_ocell(self):
        gran, cap = ("ocell", (500, 100, 1500, 900), 0.5), ("ocell", (700, 150, 900, 300), 0.9)
        self.assertEqual(self.ajunta([gran], [cap]), [("ocell", gran[1], 0.9)])
        self.assertEqual(self.ajunta([], [("ocell", (1000, 100, 1280, 900), 0.9)]), [])

    def test_el_coll_i_el_cos_son_un_sol_ocell(self):
        cos, coll = ("ocell", (100, 100, 200, 160), 0.5), ("ocell", (170, 100, 199, 150), 0.6)
        self.assertEqual(self.ajunta([], [cos, coll]), [("ocell", cos[1], 0.6)])

    def test_dos_ocells_junts_d_una_mateixa_mirada_es_queden(self):
        junts = [("ocell", (100, 100, 200, 200), 0.8), ("ocell", (130, 110, 230, 190), 0.6)]
        self.assertEqual(self.ajunta([], junts), junts)

    def test_una_caixa_dubtosa_no_fa_fora_les_bones(self):
        ocells = [("ocell", (100, 100, 150, 150), 0.7), ("ocell", (200, 100, 250, 150), 0.6)]
        self.assertEqual(self.ajunta([("ocell", (95, 95, 155, 155), 0.2)], ocells[:1])[0][2], 0.7)
        self.assertEqual(self.ajunta([("ocell", (90, 90, 260, 160), 0.2)], ocells), ocells)  # tot el grup

    def test_una_persona_es_tapa_tota(self):
        meitat, altra = ("persona", (1000, 100, 1280, 900), 0.5), ("persona", (1100, 100, 1500, 900), 0.3)
        self.assertEqual(self.ajunta([], [meitat]), [meitat])  # tallada, però hi és
        self.assertEqual(self.ajunta([], [meitat], [altra]), [("persona", (1000, 100, 1500, 900), 0.5)])

    def test_mig_ocell_no_es_una_persona(self):
        ocell, mig = ("ocell", (1100, 100, 1500, 900), 0.8), ("persona", (1100, 100, 1280, 900), 0.4)
        self.assertEqual(self.ajunta([ocell], [mig]), [ocell])
        for persona in (("persona", mig[1], 0.9),  # més segura que l'ocell
                        ("persona", (1000, 100, 1280, 900), 0.4),  # surt de l'ocell
                        ("persona", (1110, 100, 1200, 900), 0.4)):  # no està tallada
            self.assertIn(persona, self.ajunta([ocell], [persona]), persona)
        self.assertIn(mig, self.ajunta([ocell, mig]))  # vista a la imatge sencera

    def test_el_detector_situa_les_caixes_a_la_imatge(self):
        mides = []

        class Model:
            def predict(self, imatges, threshold):
                buit, ple = (SimpleNamespace(class_id=c, xyxy=x, confidence=p) for c, x, p in
                             (([], [], []), ([16, 77], [(100, 50, 140, 90)] * 2, [0.7, 0.9])))
                llista = imatges if isinstance(imatges, list) else [imatges]
                mides.append([i.size for i in llista])
                return [buit, buit, ple] if len(llista) == 3 else ple

        detector = Detector.__new__(Detector)
        detector.model, detector.llindar, detector.pany = Model(), 0.3, Lock()
        self.assertEqual(detector.deteccions(Image.new("RGB", self.MIDA)), [("ocell", (740, 50, 780, 90), 0.7)])
        self.assertEqual(detector.deteccions(Image.new("RGB", (640, 480))), [("ocell", (100, 50, 140, 90), 0.7)])
        self.assertEqual(mides, [[self.MIDA, (1280, 1080), (1280, 1080)], [(640, 480)]])
        self.assertEqual(sorted(o[0] for o in detector.deteccions(Image.new("RGB", (640, 480)), noms={16: "ocell", 77: "telèfon"})), ["ocell", "telèfon"])


class TestConfirma(unittest.TestCase):
    def test_nomes_es_torna_a_mirar_el_que_es_gros(self):
        detector, vistes = Detector.__new__(Detector), []
        detector.numeros = lambda imatges, llindar: vistes.append(imatges[0].size) or [self.troba]
        self.troba = [(47, (0, 0, 9, 9), 0.9)]
        self.assertTrue(detector.confirma(Image.new("RGB", (249, 249))))
        self.assertFalse(detector.confirma(Image.new("RGB", (250, 250))))
        self.troba = [(16, (0, 0, 9, 9), 0.4)]
        self.assertTrue(detector.confirma(Image.new("RGB", (900, 900))))
        self.assertEqual(vistes, [(576, 576)] * 2)


if __name__ == "__main__":
    unittest.main()
