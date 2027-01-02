import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
from PIL import Image

from fauna.filtres import Filtres
from fauna.passada import mira_video, prepara
from fauna.reflexos import Seguits, es_simetric, reflexos

AIGUA = (120, 150, 160)


def ocell(ample=90, alt=100):
    """Un ocell dibuixat: cos fosc, pit clar, coll i cap a un costat, i dues cames."""
    tros = np.full((alt, ample, 3), AIGUA, np.uint8)
    cv2.ellipse(tros, (45, 45), (38, 18), 15, 0, 360, (40, 40, 45), -1)
    cv2.ellipse(tros, (30, 55), (16, 9), 15, 0, 360, (235, 235, 230), -1)
    cv2.line(tros, (20, 35), (10, 12), (40, 40, 45), 8)
    cv2.circle(tros, (10, 10), 8, (235, 235, 230), -1)
    for x in (40, 55):
        cv2.line(tros, (x, 60), (x, alt), (150, 60, 50), 2)
    return tros


def escena(*trossos):
    """Una llacuna amb aquests trossos, cada un a la seva (x, y). Retorna (imatge, caixes)."""
    imatge, caixes = np.full((500, 600, 3), AIGUA, np.uint8), []
    for tros, x, y in trossos:
        alt, ample = tros.shape[:2]
        imatge[y:y + alt, x:x + ample] = tros
        caixes.append((x, y, x + ample, y + alt))
    return imatge, caixes


def reflectit(tros):
    """Com es veu a l'aigua: del revés, més apagat i borrós."""
    return cv2.addWeighted(cv2.GaussianBlur(tros[::-1], (7, 7), 0), 0.7, np.full_like(tros, 130), 0.3, 0)


class TestReflexos(unittest.TestCase):
    def test_el_reflex_no_es_un_altre_ocell(self):
        imatge, caixes = escena((ocell(), 200, 100), (reflectit(ocell()), 200, 200))
        self.assertEqual(reflexos(imatge, caixes), {1})
        self.assertEqual(reflexos(imatge, caixes[::-1]), {0})

    def test_sense_les_cames_tampoc(self):
        imatge, ((x1, y1, x2, y2), sota) = escena((ocell(), 200, 100), (reflectit(ocell()), 200, 200))
        self.assertEqual(reflexos(imatge, [(x1, y1, x2, y2), (sota[0], sota[1] + 35, sota[2], sota[3])]), {1})

    def test_un_altre_ocell_a_sota_es_queda(self):
        for altre in (ocell(), ocell()[:, ::-1]):
            imatge, caixes = escena((ocell(), 200, 100), (altre, 205, 205))
            self.assertEqual(reflexos(imatge, caixes), set())

    def test_un_ocell_dins_del_reflex_d_un_altre_es_queda(self):
        """Al vídeo dels becs d'alena, una fredeluga s'hi passejava."""
        altre = np.full((70, 84, 3), AIGUA, np.uint8)
        cv2.ellipse(altre, (50, 35), (30, 16), 0, 0, 360, (250, 250, 250), -1)
        cv2.circle(altre, (14, 20), 10, (20, 20, 20), -1)
        imatge, caixes = escena((ocell(), 200, 100), (reflectit(ocell()), 200, 200), (altre, 203, 225))
        self.assertEqual(reflexos(imatge, [caixes[0], caixes[2]]), set())

    def test_lluny_de_costat_o_massa_petit(self):
        imatge, caixes = escena((ocell(), 200, 50), (reflectit(ocell()), 200, 300), (reflectit(ocell()), 300, 150))
        self.assertEqual(reflexos(imatge, caixes), set())
        petit = cv2.resize(ocell(), (30, 33))
        self.assertEqual(reflexos(*escena((petit, 200, 100), (reflectit(petit), 200, 133))), set())

    def test_a_la_vora_de_la_imatge(self):
        imatge, caixes = escena((ocell(), 0, 300), (reflectit(ocell()), 0, 400))
        self.assertEqual(reflexos(imatge, caixes), {1})


class TestSeguits(unittest.TestCase):
    def test_es_recorda_un_segon_i_prou(self):
        bo, caixes = escena((ocell(), 200, 100), (reflectit(ocell()), 200, 200))
        mogut, _ = escena((ocell(), 200, 100), (np.full((100, 90, 3), 140, np.uint8), 200, 200))
        seguits = Seguits(fps=10)
        self.assertEqual(seguits.mira(mogut, caixes), set())
        self.assertEqual(seguits.mira(bo, caixes), {1})
        self.assertEqual([seguits.mira(mogut, caixes) for _ in range(12)], [{1}] * 10 + [set()] * 2)


class TestSimetric(unittest.TestCase):
    def test_una_illeta_amb_el_seu_reflex(self):
        illeta = np.full((100, 100, 3), AIGUA, np.uint8)
        cv2.ellipse(illeta, (50, 50), (40, 18), 0, 180, 360, (90, 80, 60), -1)
        cv2.circle(illeta, (35, 40), 9, (40, 40, 40), -1)
        illeta[50:] = illeta[:50][::-1]
        self.assertTrue(es_simetric(Image.fromarray(illeta)))

    def test_un_ocell(self):
        self.assertFalse(es_simetric(Image.fromarray(ocell())))


class TestVideo(unittest.TestCase):
    """Un vídeo d'un segon i mig, amb un detector i un identificador que contesten sempre el mateix."""

    def mira(self, imatge, caixes, confianca, fotogrames=15):
        with tempfile.TemporaryDirectory() as carpeta:
            video, desti = Path(carpeta) / "v.mp4", Path(carpeta) / "desti"
            sortida = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), 10, imatge.shape[1::-1])
            for _ in range(fotogrames):
                sortida.write(imatge[:, :, ::-1])
            sortida.release()
            prepara(desti)
            analitzador = SimpleNamespace(
                detector=SimpleNamespace(deteccions=lambda _: [("ocell", tuple(map(float, c)), 0.9) for c in caixes], confirma=lambda _: True),
                identificador=SimpleNamespace(identifica=lambda retalls: [[("Egretta garzetta", confianca)] for _ in retalls]),
                decideix=lambda tipus, proposta, mes, filtres: "dubtosa" if proposta[1] < filtres.confianca_minima else "inesperada")
            return mira_video(video, "v.mp4", "", analitzador, Filtres(), desti, mes=5)[0]

    def test_un_ocell_i_el_seu_reflex_son_un(self):
        fila, = self.mira(*escena((ocell(), 200, 100), (reflectit(ocell()), 200, 200)), 0.9)
        self.assertEqual((fila["resultat"], fila["alhora"]), ("inesperada", 1))

    def test_dos_ocells_continuen_sent_dos(self):
        files = self.mira(*escena((ocell(), 200, 100), (ocell(), 205, 205)), 0.9)
        self.assertEqual([f["alhora"] for f in files], [2, 2])

    def test_un_dubte_massa_petit_no_va_a_repas(self):
        petit = cv2.resize(ocell(), (28, 30))
        self.assertEqual(self.mira(*escena((petit, 200, 100)), 0.2)[0]["resultat"], "descartat")
        self.assertEqual(self.mira(*escena((ocell(), 200, 100)), 0.2)[0]["resultat"], "dubtosa")
        # Amb nom, no es perd: avisa, o va a Repàs si només s'ha vist un moment.
        self.assertEqual(self.mira(*escena((petit, 200, 100)), 0.9)[0]["resultat"], "inesperada")
        self.assertEqual(self.mira(*escena((petit, 200, 100)), 0.9, fotogrames=6)[0]["resultat"], "dubtosa")


if __name__ == "__main__":
    unittest.main()
