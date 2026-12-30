"""Agafar la imatge del vídeo quan la càmera ja és quieta, amb una càmera simulada que envia el vídeo tard (RF-51)."""
import time
import unittest
from threading import Event, Thread
from unittest import mock

import numpy as np
from PIL import Image

from fauna import video
from fauna.ptz import Ptz
from fauna.recorregut import Mirada, Optica
from fauna.video import CameraAmbVideo, Video
from scripts.camera_simulada import CameraViva
from scripts.camera_simulada_ptz import CameraPtz

FONS = np.random.default_rng(1).integers(0, 255, (18, 400, 3), np.uint8)
MIDA = 320, 180


def dibuixa(on):
    """Un paisatge llarg de quadres de colors: a cada pan se'n veu un tros."""
    inici = round((on[0] + 1) / 2 * 360)
    return Image.fromarray(FONS[:, inici:inici + 32]).resize(MIDA, Image.NEAREST)


class TestVideo(unittest.TestCase):
    def camera(self, retard=0.0, velocitat=0.5, segons_maxim=5):
        self.ptz = CameraPtz(velocitat=velocitat)
        self.addCleanup(self.ptz.tanca)
        viva = CameraViva(self.ptz.on, dibuixa, MIDA, 20, retard)
        self.addCleanup(viva.tanca)
        vista = Video(viva.adreca)
        self.addCleanup(vista.tanca)
        self.assertIsNotNone(vista.imatge())  # ja arriba
        vista.segons_maxim = segons_maxim
        return CameraAmbVideo(Ptz(self.ptz.adreca, abast=mock.Mock(cap_a_la_camera=lambda m, _: (m.pan, 0, 0), cap_a_graus=lambda x, y, z, _: Mirada(x, 0, 4.8))).connecta(), vista), vista

    def es_a(self, imatge, pan):
        diferencia = np.abs(np.asarray(imatge.convert("L"), np.int16) - np.asarray(dibuixa((pan,)).convert("L"), np.int16)).mean()
        self.assertLess(diferencia, 8, "la imatge és d'un altre lloc")

    def va(self, camera, pan):
        camera.mou(Mirada(pan, 0, 4.8))
        with mock.patch.object(Optica, "camp", lambda *_: (0.1, 0.1)):
            self.assertTrue(camera.ptz.espera(Mirada(pan, 0, 4.8), Event(), enfoca=0))

    def test_espera_que_el_video_hi_arribi_encara_que_vagi_tard(self):
        camera, vista = self.camera(retard=0.8)
        for pan in (0.4, -0.3):
            self.va(camera, pan)
            with vista.hi_ha:
                d_ara = vista.ultima.to_image()
            with self.assertRaises(AssertionError):  # la càmera ja diu que hi és, i el vídeo encara no
                self.es_a(d_ara, pan)
            self.es_a(vista.imatge(), pan)

    def test_si_no_canvia_res_no_s_hi_queda(self):
        camera, vista = self.camera(segons_maxim=1)
        self.va(camera, 0)
        inici = time.monotonic()
        self.es_a(vista.imatge(), 0)
        self.assertLess(time.monotonic() - inici, 2)

    def test_mentre_es_mou_no_en_dona_cap(self):
        camera, vista = self.camera(velocitat=0.05, segons_maxim=0.5)
        camera.mou(Mirada(1, 0, 4.8))
        self.assertIsNone(vista.imatge())

    def test_sense_video(self):
        adreca = "rtsp://prova:clau@127.0.0.1:9/res"
        with mock.patch.object(video.av, "open", side_effect=OSError(f"no es pot obrir {adreca}")), self.assertLogs("fauna", "WARNING") as escrit:
            vista = Video(adreca, segons_maxim=0.5)
            self.addCleanup(vista.tanca)
            self.assertIsNone(vista.imatge())
        self.assertNotIn("clau", "".join(escrit.output))

    def test_en_plegar_no_es_queda_esperant(self):
        _, vista = self.camera(segons_maxim=30)
        vista.es_moura()
        Thread(target=lambda: (time.sleep(0.2), vista.plega.set()), daemon=True).start()
        inici = time.monotonic()
        self.assertIsNone(vista.imatge())
        self.assertLess(time.monotonic() - inici, 2)

    def test_nomes_adreces_de_cameres(self):
        with self.assertRaises(ValueError):
            video.Video("file:///C:/res.mp4")


if __name__ == "__main__":
    unittest.main()
