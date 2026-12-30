"""Moure una càmera per ONVIF, amb una de simulada (RF-51)."""
import base64
import unittest
from datetime import datetime, timezone
from threading import Event

from fauna.ptz import Abast, NoEsMou, Ptz, seguretat
from fauna.recorregut import Mirada, Optica, Recorregut, recorre
from scripts.camera_simulada_ptz import CameraPtz

OPTICA, ABAST = Optica(), Abast()


class AmbCamera(unittest.TestCase):
    def camera(self, **opcions):
        camera = CameraPtz(**{"velocitat": 20, **opcions})
        self.addCleanup(camera.tanca)
        return camera


class TestAbast(unittest.TestCase):
    def test_anar_i_tornar(self):
        for mirada in (Mirada(0, -45, 4.8), Mirada(-90, -1.5, 120), Mirada(135, -90, 50)):
            torna = ABAST.cap_a_graus(*ABAST.cap_a_la_camera(mirada, OPTICA), OPTICA)
            for camp in ("pan", "tilt", "focal"):
                self.assertAlmostEqual(getattr(torna, camp), getattr(mirada, camp))

    def test_una_volta_sencera_i_els_topalls(self):
        self.assertEqual(ABAST.cap_a_la_camera(Mirada(270, -45, 4.8), OPTICA), ABAST.cap_a_la_camera(Mirada(-90, -45, 4.8), OPTICA))
        self.assertEqual(ABAST.cap_a_la_camera(Mirada(0, 20, 900), OPTICA)[1:], (1, 1))


class TestPtz(AmbCamera):
    def test_hi_va_i_ho_diu(self):
        camera = self.camera(usuari="prova", clau="clau&<de>prova")
        ptz = Ptz(camera.adreca, "prova", "clau&<de>prova").connecta()
        self.assertEqual(ptz.perfil, "gira")  # l'altre perfil no es mou
        self.assertTrue(ptz.servei.startswith(camera.adreca[:20]))  # i no a l'adreça interna que dona la càmera
        mirada = Mirada(30, -5, 60)
        ptz.mou(mirada)
        self.assertTrue(ptz.espera(mirada, Event(), enfoca=0))
        on, es_mou = ptz.on_es()
        self.assertFalse(es_mou)
        self.assertAlmostEqual(on.pan, 30, places=2)

    def test_no_diu_que_hi_es_si_encara_es_mou(self):
        ptz = Ptz(self.camera(velocitat=0.01).adreca).connecta()
        ptz.mou(Mirada(90, -5, 60))
        self.assertTrue(ptz.on_es()[1])
        self.assertFalse(ptz.espera(Mirada(90, -5, 60), Event(), segons=0.4, enfoca=0))

    def test_quan_no_pot_ser(self):
        with self.assertRaisesRegex(NoEsMou, "contrasenya"):
            Ptz(self.camera(usuari="prova", clau="bona").adreca, "prova", "dolenta").connecta()
        with self.assertRaisesRegex(NoEsMou, "no sap girar"):
            Ptz(self.camera(es_mou=False).adreca).connecta()
        with self.assertRaisesRegex(NoEsMou, "no contesta"):
            Ptz("http://127.0.0.1:9/onvif", termini=1).connecta()
        with self.assertRaises(ValueError):
            Ptz("file:///c:/res")

    def test_la_contrasenya_no_viatja(self):
        text = seguretat("prova", "secreta-de-prova", datetime(2026, 12, 30, tzinfo=timezone.utc), b"0" * 16)
        self.assertNotIn("secreta-de-prova", text)
        self.assertNotIn(base64.b64encode(b"secreta-de-prova").decode(), text)


class TestRecorre(AmbCamera):
    def test_busca_troba_i_s_hi_acosta(self):
        camera, plega, vistes = self.camera(), Event(), []
        ptz = Ptz(camera.adreca).connecta()
        espera, ptz.espera = ptz.espera, lambda mirada, plega: espera(mirada, plega, enfoca=0)

        def mira(mirada, a_prop):
            vistes.append((round(mirada.pan), round(mirada.focal), a_prop))
            if len(vistes) == 4:
                plega.set()
            return [(0.49, 0.49, 0.51, 0.51)] if mirada.pan == 10 and not a_prop else []

        recorre(ptz, Recorregut(OPTICA, [Mirada(-10, -3, 20), Mirada(10, -3, 20)]), mira, plega)
        self.assertEqual(vistes, [(-10, 20, False), (10, 20, False), (10, 83, True), (-10, 20, False)])
        self.assertEqual(len(camera.ordres), 4)


if __name__ == "__main__":
    unittest.main()
