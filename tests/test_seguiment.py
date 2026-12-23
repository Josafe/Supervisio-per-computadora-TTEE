import unittest

from fauna.seguiment import vota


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


if __name__ == "__main__":
    unittest.main()
