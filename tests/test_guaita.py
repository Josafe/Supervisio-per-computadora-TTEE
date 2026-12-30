"""Què es dona per bo i on s'acosta una càmera que recorre el paisatge (RF-51)."""
import unittest

from PIL import Image

from fauna.guaita import COSTAT, SOLAPEN, Guaita
from fauna.recorregut import Mirada

MIRADA = Mirada(0, -3, 20)
LLISTA = {"Ardea alba": {"recents": 3}, "Sus scrofa": {"grup": "animal"}, "Nymphaea alba": {"grup": "planta"}, "Ulva lactuca": {"grup": "alga"}}


class Models:
    """Fa de tots els models: trobats és [(tipus, llarg en píxels, espècie, seguretat)]."""

    def __init__(self, *trobats):
        self.trobats, self.detector, self.identificador, self.trossos = trobats, self, self, None

    def jutgen(self, _):
        return LLISTA, set()

    def deteccions(self, imatge, costat, solapen):
        self.trossos = costat, solapen
        return [(tipus, (100 * i, 500, 100 * i + llarg, 500 + llarg / 2), 0.5) for i, (tipus, llarg, *_) in enumerate(self.trobats)]

    def identifica(self, retalls, plantes):
        assert plantes and all(r.width == r.height for r in retalls)
        return [[(especie, seguretat), ("Egretta garzetta", 0.1)] for tipus, _, especie, seguretat in self.trobats if tipus not in ("persona", "cotxe")]


class TestGuaita(unittest.TestCase):
    def mira(self, *trobats):
        noms, models = [], Models(*trobats)
        dubtes = Guaita(models, lambda: Image.new("RGB", (1920, 1080)), lambda mirada, o: noms.append((mirada, o["propostes"][0][0]))).mira(MIRADA, False)
        self.assertEqual(models.trossos, (COSTAT, SOLAPEN))
        return [especie for mirada, especie in noms if mirada == MIRADA], dubtes

    def test_gros_i_segur_es_dona_per_bo_i_no_cal_acostar_s_hi(self):
        self.assertEqual(self.mira(("ocell", 60, "Ardea alba", 0.9)), (["Ardea alba"], []))

    def test_petit_o_dubtos_s_hi_ha_d_acostar(self):
        for llarg, seguretat in ((30, 0.99), (60, 0.6)):
            noms, dubtes = self.mira(("ocell", llarg, "Ardea alba", seguretat))
            self.assertEqual((noms, len(dubtes)), ([], 1))
        self.assertEqual(dubtes[0], (0, 500 / 1080, 60 / 1920, 530 / 1080))  # de 0 a 1, com vol el recorregut

    def test_una_planta_segura_no_fa_perdre_temps_pero_una_de_dubtosa_si(self):
        self.assertEqual(self.mira(("ocell", 60, "Nymphaea alba", 0.9), ("ocell", 60, "Ulva lactuca", 0.6)), ([], []))
        noms, dubtes = self.mira(("ocell", 60, "Nymphaea alba", 0.4))
        self.assertEqual((noms, len(dubtes)), ([], 1))

    def test_no_diu_res_de_la_gent_i_un_animal_pot_sortir_amb_un_altre_tipus(self):
        self.assertEqual(self.mira(("persona", 200, "", 0), ("cotxe", 200, "", 0), ("vaca", 90, "Sus scrofa", 0.95)), (["Sus scrofa"], []))

    def test_si_no_hi_ha_res(self):
        self.assertEqual(self.mira(), ([], []))


if __name__ == "__main__":
    unittest.main()
