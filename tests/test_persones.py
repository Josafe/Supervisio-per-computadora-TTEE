import unittest

from PIL import Image

from fauna.persones import GRIS, a_prop, part_tapada, persones, tapa

BLANC = (255, 255, 255)


class TestPersones(unittest.TestCase):
    def test_nomes_persones_prou_segures(self):
        self.assertEqual(persones([("persona", (0, 0, 1, 1), 0.2), ("persona", (0, 0, 2, 2), 0.19),
                                   ("ocell", (0, 0, 3, 3), 0.9)]), [(0, 0, 1, 1)])

    def test_quina_part_queda_tapada(self):
        self.assertEqual(part_tapada((100, 100), []), 0)
        self.assertEqual(part_tapada((100, 100), [(500, 0, 900, 900)], (500, 0)), 1)
        self.assertAlmostEqual(part_tapada((100, 100), [(0, 0, 50, 100), (0, 0, 40, 100)]), 0.53)

    def test_tapa_la_caixa_i_no_toca_l_original(self):
        foto = Image.new("RGB", (100, 100), BLANC)
        tapada = tapa(foto, [(20, 20, 40, 60)])
        self.assertEqual([tapada.getpixel(p) for p in ((20, 20), (39, 59), (30, 40))], [GRIS] * 3)
        self.assertEqual([tapada.getpixel(p) for p in ((10, 40), (50, 40), (30, 70))], [BLANC] * 3)
        self.assertEqual(foto.getpixel((30, 40)), BLANC)

    def test_en_un_retall_es_tapa_al_lloc_que_toca(self):
        foto = Image.new("RGB", (100, 100), BLANC)
        lloc, caixes = (30, 30, 80, 80), [(20, 20, 50, 50), (95, 95, 99, 99)]
        self.assertEqual(tapa(foto.crop(lloc), caixes, lloc[:2], marge=0).tobytes(),
                         tapa(foto, caixes, marge=0).crop(lloc).tobytes())

    def test_a_prop_agafa_els_fotogrames_del_voltant(self):
        per_fotograma = [["a"], [], ["b"], [], ["c"]]
        self.assertEqual(a_prop(per_fotograma, 0, 1), ["a"])
        self.assertEqual(a_prop(per_fotograma, 3, 1), ["b", "c"])


if __name__ == "__main__":
    unittest.main()
