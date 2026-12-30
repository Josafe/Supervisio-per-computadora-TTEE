"""Cap on mira una càmera que gira i fa zoom (RF-51)."""
import math
import unittest

from fauna.recorregut import MEMORIA, OCELL, Mirada, Optica, Recorregut, fila, per_franges

OPTICA = Optica()


def caixa(x, y, pixels):
    ample, alt = pixels / OPTICA.ample, pixels / 2 / OPTICA.alt
    return x - ample / 2, y - alt / 2, x + ample / 2, y + alt / 2


class TestOptica(unittest.TestCase):
    def test_el_que_diu_la_fitxa_d_un_zoom_de_25(self):
        self.assertAlmostEqual(OPTICA.camp(4.8)[0], 60.5, delta=0.5)
        self.assertAlmostEqual(OPTICA.camp(120)[0], 2.7, delta=0.1)
        self.assertAlmostEqual(OPTICA.pixels(0.3, 180, 120), 69, delta=1)

    def test_la_focal_no_passa_dels_topalls(self):
        self.assertAlmostEqual(OPTICA.pixels(0.3, 100, OPTICA.focal_per(24, 0.3, 100)), 24)
        self.assertEqual((OPTICA.focal_per(24, 0.3, 1), OPTICA.focal_per(24, 0.3, 5000)), (4.8, 120))


class TestRecorregut(unittest.TestCase):
    def test_una_fila_ho_cobreix_tot(self):
        mirades, ample = fila(OPTICA, 0, 20, -90, 90), OPTICA.camp(20)[0]
        self.assertAlmostEqual(mirades[0].pan - ample / 2, -90)
        self.assertAlmostEqual(mirades[-1].pan + ample / 2, 90)
        self.assertTrue(all(b.pan - a.pan < ample for a, b in zip(mirades, mirades[1:])))
        self.assertEqual(fila(OPTICA, 0, 4.8, -20, 20), [Mirada(0, 0, 4.8)])

    def test_cada_distancia_surt_en_alguna_franja_amb_prou_zoom(self):
        mirades = per_franges(OPTICA, 10, 400, 10, -60, 60)
        for distancia in range(11, 400, 7):
            tilt = -math.degrees(math.atan(10 / distancia))
            for pan in (-59, 0, 33):
                veuen = [m.focal for m in mirades if abs(m.tilt - tilt) <= OPTICA.camp(m.focal)[1] / 2 and abs(m.pan - pan) <= OPTICA.camp(m.focal)[0] / 2]
                self.assertTrue(veuen, distancia)
                self.assertGreaterEqual(OPTICA.pixels(OCELL, distancia, max(veuen)), 23, distancia)

    def test_un_recorregut_sense_sentit(self):
        for dades in ((0, 400, 10, -60, 60), (10, 10, 400, -60, 60), (10, 400, 10, 60, -60)):
            with self.assertRaises(ValueError):
                per_franges(OPTICA, *dades)

    def test_on_es_una_caixa(self):
        recorregut = Recorregut(OPTICA, [Mirada(0, 0, 4.8)])
        pan, tilt, _ = recorregut.on_es(Mirada(30, -10, 20), caixa(0.5, 0.5, 40))
        self.assertAlmostEqual(pan, 30)
        self.assertAlmostEqual(tilt, -10)
        ample, alt = OPTICA.camp(20)
        pan, tilt, _ = recorregut.on_es(Mirada(0, 0, 20), (1, 0.5, 1, 0.5))
        self.assertAlmostEqual(pan, ample / 2)
        pan, tilt, _ = recorregut.on_es(Mirada(0, -10, 20), (0.5, 0, 0.5, 0))
        self.assertAlmostEqual(tilt, -10 + alt / 2)

    def test_s_hi_acosta_i_continua_on_era(self):
        a, b = Mirada(-10, -3, 20), Mirada(10, -3, 20)
        recorregut = Recorregut(OPTICA, [a, b])
        self.assertEqual(recorregut.seguent(0), (a, False))
        recorregut.ha_vist(a, [caixa(0.5, 0.5, 40)], 1)
        prop, acosta = recorregut.seguent(2)
        self.assertTrue(acosta)
        self.assertAlmostEqual(prop.pan, -10)
        self.assertAlmostEqual(prop.focal, 80)  # de 40 píxels a 160
        recorregut.ha_vist(prop, [caixa(0.5, 0.5, 160)], 3)  # de prop encara no se sap: no s'hi queda encallada
        self.assertEqual(recorregut.seguent(4), (b, False))
        self.assertEqual(recorregut.voltes, 1)

    def test_no_torna_al_mateix_ocell_fins_al_cap_d_una_estona(self):
        a = Mirada(0, -3, 20)
        recorregut = Recorregut(OPTICA, [a])
        for ara, acosta in ((0, True), (60, False), (MEMORIA + 1, True)):
            self.assertEqual(recorregut.seguent(ara), (a, False))
            recorregut.ha_vist(a, [caixa(0.5, 0.5, 40)], ara)
            if acosta:
                self.assertTrue(recorregut.seguent(ara)[1])

    def test_no_s_acosta_si_no_hi_guanya_res(self):
        lluny = Mirada(0, -1, 120)
        recorregut = Recorregut(OPTICA, [lluny])
        recorregut.ha_vist(lluny, [caixa(0.5, 0.5, 30)], 0)  # ja és al màxim
        recorregut.ha_vist(Mirada(0, -30, 20), [caixa(0.5, 0.5, 900)], 0)  # ja ocupa mitja imatge
        self.assertEqual(recorregut.seguent(1), (lluny, False))

    def test_no_mira_mai_una_zona_vetada(self):
        casa = (20, -20, 40, 5)
        mirades = per_franges(OPTICA, 10, 300, 10, -60, 60)
        recorregut = Recorregut(OPTICA, mirades, vetades=[casa])
        self.assertLess(len(recorregut.mirades), len(mirades))
        for m in recorregut.mirades:
            ample, alt = OPTICA.camp(m.focal)
            self.assertFalse(m.pan + ample / 2 > 20 and m.pan - ample / 2 < 40 and m.tilt + alt / 2 > -20 and m.tilt - alt / 2 < 5, m)
        vora = Mirada(10, -3, 40)  # hi veu fins a 14 graus: l'ocell és a la vora, però acostar-s'hi no hi arriba
        recorregut.ha_vist(vora, [caixa(0.99, 0.5, 60)], 0)
        self.assertEqual(len(recorregut.pendents), 1)
        recorregut = Recorregut(OPTICA, mirades, vetades=[(13.5, -20, 40, 5)])
        recorregut.ha_vist(vora, [caixa(0.99, 0.5, 60)], 0)
        self.assertEqual(len(recorregut.pendents), 0)

    def test_les_zones_vetades_donen_la_volta(self):
        recorregut = Recorregut(OPTICA, [Mirada(0, -45, 20)], vetades=[(170, -20, 190, 0)])
        self.assertFalse(recorregut.permesa(Mirada(-175, -10, 20)))
        self.assertTrue(recorregut.permesa(Mirada(100, -10, 20)))
        with self.assertRaises(ValueError):
            Recorregut(OPTICA, [Mirada(0, -10, 20)], vetades=[(-5, -20, 5, 0)])


if __name__ == "__main__":
    unittest.main()
