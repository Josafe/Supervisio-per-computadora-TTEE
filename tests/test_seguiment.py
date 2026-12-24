import unittest

import numpy as np
import supervision as sv

from fauna.seguiment import crea_seguidor, es_pot_seguir, vota


class TestVota(unittest.TestCase):
    def test_un_sol_fotograma(self):
        self.assertEqual(vota([[("flamenc", 0.9), ("ibis", 0.1)]]), ("flamenc", 0.9))

    def test_un_vot_segur_pesa_mes_que_dos_de_dubtosos(self):
        especie, confianca = vota([[("ibis", 0.9)], [("flamenc", 0.3)], [("flamenc", 0.3)]])
        self.assertEqual(especie, "ibis")
        self.assertAlmostEqual(confianca, 0.3)

    def test_20_de_flamenc_i_10_de_dubtosos(self):
        especie, confianca = vota([[("flamenc", 0.95)]] * 20 + [[("anec", 0.2)]] * 10)
        self.assertEqual(especie, "flamenc")
        self.assertGreater(confianca, 0.6)

    def test_16_contra_14_queda_dubtos(self):
        especie, confianca = vota([[("flamenc", 0.95)]] * 16 + [[("ibis", 0.95)]] * 14)
        self.assertEqual(especie, "flamenc")
        self.assertLess(confianca, 0.6)

    def test_compta_tambe_les_segones_opcions(self):
        especie, _ = vota([[("a", 0.4), ("c", 0.35)], [("b", 0.4), ("c", 0.35)]])
        self.assertEqual(especie, "c")


class TestSeguidor(unittest.TestCase):
    def numeros(self, *fotogrames):
        """fotogrames: llistes de (caixa, confiança). Retorna els números que ha donat."""
        seguidor, vistos = crea_seguidor(25, 0.3), []
        for objectes in fotogrames:
            seguits = seguidor.update(sv.Detections(
                xyxy=np.array([caixa for caixa, _ in objectes], dtype=np.float32).reshape(-1, 4),
                confidence=np.array([confianca for _, confianca in objectes], dtype=np.float32)))
            vistos += [int(n) for n in seguits.tracker_id if n != -1]
        return set(vistos)

    def test_les_ales_canvien_la_caixa(self):
        amunt, avall = ((100, 40, 130, 100), 0.8), ((60, 102, 170, 115), 0.8)  # no se solapen
        self.assertEqual(len(self.numeros(*[[amunt]] * 5, *[[avall]] * 5)), 1)

    def test_dos_ocells_llunyans_son_dos(self):
        a, b = ((0, 0, 50, 50), 0.8), ((300, 0, 350, 50), 0.8)
        self.assertEqual(len(self.numeros(*[[a, b]] * 6)), 2)
        self.assertEqual(len(self.numeros(*[[a]] * 6, *[[b]] * 6)), 2)

    def test_una_deteccio_fluixa_continua_pero_no_comenca(self):
        be, fluix = ((0, 0, 50, 50), 0.8), ((0, 0, 50, 50), 0.22)
        self.assertEqual(len(self.numeros(*[[fluix]] * 10)), 0)
        self.assertEqual(len(self.numeros(*[[be]] * 5, *[[fluix]] * 60, *[[be]] * 5)), 1)

    def test_quines_passen_el_filtre(self):
        self.assertEqual([es_pot_seguir(c, 0.3) for c in (0.1, 0.2, 0.5)], [0.1, 0.3, 0.5])


if __name__ == "__main__":
    unittest.main()
