import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

from fauna.filtres import Filtres
from fauna.junts import noms_de_sols, tocats
from fauna.passada import mira_video, prepara

PELICA, BLAU = [("Pelecanus onocrotalus", 0.9)], [("Bubulcus ibis", 0.9)]
A, B, LLUNY = (100, 100, 180, 200), (150, 100, 230, 200), (400, 100, 480, 200)


class TestTocats(unittest.TestCase):
    def test_qui_en_toca_un_altre(self):
        self.assertEqual(tocats([A, B, LLUNY]).tolist(), [True, True, False])

    def test_de_refilo_no_compta(self):
        self.assertEqual(tocats([A, (175, 100, 255, 200)]).tolist(), [False, False])

    def test_un_de_petit_davant_d_un_de_gros(self):
        """Al retall del gros, el petit gairebé no s'hi nota. Al del petit, el gros ho tapa tot."""
        self.assertEqual(tocats([(0, 0, 400, 400), (100, 100, 150, 150)]).tolist(), [False, True])

    def test_cap(self):
        self.assertEqual(tocats([]).tolist(), [])


class TestNomsDeSols(unittest.TestCase):
    """Deu fotogrames per segon i un vot cada cinc."""

    def noms(self, caixes, *propostes, minima=0.6):
        ocells = {n: {"propostes": list(p), "moments": [5 * k for k in range(len(p))], "fotogrames": len(caixes)} for n, p in enumerate(propostes)}
        return noms_de_sols(ocells, caixes, 10, minima)

    def test_si_sempre_es_toquen_no_n_hi_ha_cap(self):
        self.assertEqual(self.noms([{0: A, 1: B}] * 20, [PELICA] * 4, [PELICA] * 4), set())

    def test_sol_si(self):
        self.assertEqual(self.noms([{0: A, 1: LLUNY}] * 20, [PELICA] * 4, [BLAU] * 4), {"Pelecanus onocrotalus", "Bubulcus ibis"})

    def test_una_sola_caixa_de_tots_dos_no_val(self):
        """El vot del fotograma 5 sembla d'un ocell sol, però l'altre hi era fins al 4 i torna al 8."""
        caixes = [{0: A, 1: B} if i < 5 or i > 7 else {0: A} for i in range(10)]
        self.assertEqual(self.noms(caixes, [PELICA] * 2, [BLAU]), set())

    def test_quan_se_separen_val(self):
        self.assertEqual(self.noms([{0: A, 1: B}] * 5 + [{0: A, 1: LLUNY}] * 15, [PELICA, PELICA, BLAU, BLAU], [PELICA]), {"Bubulcus ibis"})

    def test_ni_dubtos_ni_vist_un_moment(self):
        self.assertEqual(self.noms([{0: A}] * 20, [PELICA] * 4, minima=0.95), set())
        self.assertEqual(self.noms([{0: A}] * 4, [PELICA]), set())


class TestVideo(unittest.TestCase):
    """Un vídeo de dos segons on l'identificador veu un pelicà a tots els retalls."""

    def mira(self, *caixes, que="inesperada", confirma=True):
        with tempfile.TemporaryDirectory() as carpeta:
            video, desti = Path(carpeta) / "v.mp4", Path(carpeta) / "desti"
            sortida = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), 10, (600, 400))
            for _ in range(20):
                sortida.write(np.random.default_rng(0).integers(0, 255, (400, 600, 3), np.uint8))
            sortida.release()
            prepara(desti)
            analitzador = SimpleNamespace(
                detector=SimpleNamespace(deteccions=lambda _: [("ocell", tuple(map(float, c)), 0.9) for c in caixes], confirma=lambda _: confirma),
                identificador=SimpleNamespace(identifica=lambda retalls: [PELICA for _ in retalls]), decideix=lambda *_: que)
            files = mira_video(video, "v.mp4", "", analitzador, Filtres(), desti, mes=5)[0]
            self.assertTrue(all((desti / f["retall"]).is_file() for f in files))
            return [(f["resultat"], f["alhora"], f["retall"].split("/")[0]) for f in files]

    def test_dos_que_es_toquen_van_a_repas(self):
        self.assertEqual(self.mira(A, B), [("dubtosa", "", "cua")] * 2)

    def test_no_es_perden_encara_que_de_prop_no_semblin_un_ocell(self):
        self.assertEqual(self.mira(A, B, confirma=False), [("dubtosa", "", "cua")] * 2)

    def test_si_un_de_sol_diu_el_mateix_avisen_tots(self):
        self.assertEqual(self.mira(A, B, LLUNY), [("inesperada", 3, "avisos")] * 3)

    def test_un_de_sol_avisa(self):
        self.assertEqual(self.mira(A), [("inesperada", 1, "avisos")])

    def test_una_vigilada_avisa_sempre(self):
        self.assertEqual(self.mira(A, B, que="vigilada"), [("vigilada", 2, "avisos")] * 2)


if __name__ == "__main__":
    unittest.main()
