import unittest

from fauna.recompte import alhora, falten, llegeix_ocells, resum


def fila(numero, ocells, trobats=0, fitxer="a.webm"):
    return {"numero": str(numero), "fitxer": fitxer, "ocells": ocells, "trobats": trobats}


class TestRecompte(unittest.TestCase):
    def test_nombre_exacte_o_aproximat(self):
        for text, ocells in (("0", 0), (" 7 ", 7), ("~25", 25), ("~ 25", 25)):
            self.assertEqual(llegeix_ocells(text), ocells)
        for dolent in ("", "~", "-1", "2,5", "molts", "²"):
            with self.assertRaises(ValueError, msg=dolent):
                llegeix_ocells(dolent)

    def test_quants_alhora_en_un_video(self):
        for comptes, junts in (([], 0), ([2], 2), ([1] * 10 + [3] + [1] * 10, 1), ([1] * 10 + [3] * 6 + [1] * 10, 3),
                               ([2] * 30 + [5] * 30 + [0] * 30, 5), ([3, 2], 2)):
            self.assertEqual(alhora(comptes, 10), junts, comptes)

    def test_zero_ocells_no_es_que_falti(self):
        self.assertEqual(falten([fila(1, "0"), fila(2, ""), fila(3, " ")]), ["2", "3"])

    def test_els_errors_no_es_compensen_entre_imatges(self):
        video = resum([fila(1, "5", 3), fila(2, "~1", 3)])["a.webm"]
        self.assertEqual(video, dict(imatges=2, ocells=6, trobats=6, perduts=2, sobren=2))

    def test_un_resum_per_video(self):
        self.assertEqual(list(resum([fila(1, "1"), fila(2, "1", fitxer="b.webm")])), ["a.webm", "b.webm"])
