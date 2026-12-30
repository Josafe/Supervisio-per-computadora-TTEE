"""Configurar des de l'aplicació una càmera que es mou, moure-la a mà i fer-la recórrer el paisatge (RF-51)."""
import base64
import io
import json
import time
from unittest import mock

from PIL import Image

from fauna import ronda
from scripts.camera_simulada import CameraViva
from scripts.camera_simulada_ptz import CameraPtz
from tests.test_api import ProvaAPI

MOVIMENT = {"adreca": "http://10.0.0.5/onvif/device_service", "alcada": 10, "a_prop": 40, "lluny": 60, "des": -10, "fins": 10}


def color(on):
    """Cada lloc es veu d'un color diferent."""
    return Image.new("RGB", (640, 360), tuple(int(127 + 127 * v) for v in (on[0], on[1], on[2] * 2 - 1)))


class TestRonda(ProvaAPI):
    def setUp(self):
        super().setUp()
        models = self.treballador.models()
        models.detector.deteccions = lambda imatge, *_: [("ocell", (300, 150, 360, 200), 0.9)]
        self.una = self.demana("POST", "/api/cameres", 201, json={"nom": "Àtic", "filtres": {}})["id"]
        self.cami = f"/api/cameres/{self.una}"

    def simula(self, **ptz):
        self.camera = CameraPtz(velocitat=9, **ptz)
        self.addCleanup(self.camera.tanca)
        self.viva = CameraViva(self.camera.on, color, mida=(640, 360), ritme=20)
        self.addCleanup(self.viva.tanca)
        self.demana("PATCH", self.cami, json={"font": self.viva.adreca})

    def posa(self, codi=200, **canvis):
        return self.demana("PUT", f"{self.cami}/moviment", codi, json={**MOVIMENT, **canvis})

    def fins(self, que, segons=25):
        fi = time.monotonic() + segons
        while time.monotonic() < fi:
            if resultat := que():
                return resultat
            time.sleep(0.05)
        self.fail("no ha passat a temps")

    def connexio(self):
        return self.demana("GET", self.cami)["connexio"]

    def test_la_contrasenya_no_surt_i_no_va_a_una_altra_adreca(self):
        feta = self.posa(usuari="admin", clau="moltsecreta")
        self.assertEqual((feta["moviment"]["clau"], feta["moviment"]["te_clau"], feta["recorre"]), (None, True, False))
        self.assertNotIn("moltsecreta", json.dumps(self.demana("GET", "/api/cameres")))
        self.posa(usuari="admin", alcada=12)
        self.assertEqual(self.bd.connexio(self.una)[1]["clau"], "moltsecreta")
        self.posa(422, usuari="admin", adreca="http://10.0.0.66/onvif/device_service")
        self.posa(422, usuari="un altre")
        self.posa(usuari="admin", clau="nova", adreca="http://10.0.0.66/onvif/device_service")
        self.assertEqual(self.bd.connexio(self.una)[1]["clau"], "nova")

    def test_el_que_no_te_sentit_no_es_desa(self):
        for dolent in ({"adreca": "ftp://10.0.0.5"}, {"adreca": "http://u:c@10.0.0.5/"}, {"adreca": "http://10.0.0.5/ x"}, {"a_prop": 60}, {"des": 10}, {"fins": 400},
                       {"pan": [-5, 5]}, {"pan": [3, 3]}, {"focal": [120, 5]}, {"alcada": 0}, {"alcada": "NaN"}, {"vetades": [[-180, -90, 180, 90]]},
                       {"vetades": [[0, 0, 0]]}, {"focal": [5, 2000], "lluny": 5000, "des": -180, "fins": 180}, {"mes": 1}):
            with self.subTest(dolent):
                self.posa(422, **dolent)
        self.assertIsNone(self.demana("GET", self.cami)["moviment"])

    def test_no_recorre_res_si_no_se_sap_com_es_mou(self):
        self.demana("PATCH", self.cami, 409, json={"recorre": True})
        self.posa()
        self.demana("PATCH", self.cami, 409, json={"recorre": True})  # falta l'adreça del vídeo
        self.demana("POST", f"{self.cami}/moviment/mira", 409)
        self.assertEqual([self.demana("GET", self.cami)[k] for k in ("directe", "recorre")], [False, False])

    def test_moure_la_a_ma(self):
        self.simula(usuari="u", clau="c")
        self.posa(adreca=self.camera.adreca, usuari="u", clau="dolenta")
        self.assertIn("contrasenya", self.demana("POST", f"{self.cami}/moviment/mira", 409)["detail"])
        self.posa(adreca=self.camera.adreca, usuari="u", clau="c")
        aqui = self.demana("POST", f"{self.cami}/moviment/mira")
        self.assertEqual((aqui["pan"], self.camera.ordres), (0, []))
        alla = self.demana("POST", f"{self.cami}/moviment/mira", json={"pan": 90, "tilt": 45, "focal": 10})
        self.assertEqual((alla["pan"], alla["tilt"]), (90, 0))  # no puja més amunt del topall
        self.assertTrue(alla["tros"][0] < 90 < alla["tros"][2])
        imatge = Image.open(io.BytesIO(base64.b64decode(alla["imatge"].split(",")[1]))).convert("RGB")
        self.assertTrue(all(abs(a - b) < 12 for a, b in zip(imatge.getpixel((9, 9)), color(self.camera.on()).getpixel((9, 9)))))

    def test_recorre_desa_el_que_troba_i_s_atura(self):
        self.simula()
        self.posa(adreca=self.camera.adreca, des=-30, fins=30, vetades=[[5, -90, 30, 90]])
        engegada = self.demana("PATCH", self.cami, json={"recorre": True})
        self.assertEqual((engegada["directe"], engegada["recorre"]), (True, True))
        self.demana("POST", f"{self.cami}/moviment/mira", 409)
        self.fins(lambda: self.bd.objectes(camera=self.una)[0])
        ara = self.fins(lambda: (c := self.connexio())["ronda"]["imatges"] and c)
        self.assertEqual((ara["estat"], ara["error"], ara["ronda"]["llocs"] > 0), ("connectada", None, True))
        self.fins(lambda: self.demana("GET", self.cami)["foto"]["estat"] == "feta")  # la primera imatge fa de foto del lloc
        aturada = self.demana("PATCH", self.cami, json={"directe": False})
        self.assertEqual((aturada["recorre"], aturada["connexio"]), (False, None))
        time.sleep(1.5)
        ordres = len(self.camera.ordres)
        time.sleep(1.5)
        self.assertEqual(len(self.camera.ordres), ordres)
        self.assertTrue(ordres and all(pan * 180 < 5 for pan, *_ in self.camera.ordres))  # mai cap al lloc vetat

    def test_si_falla_es_diu_i_en_treure_ho_queda_desconnectada(self):
        self.simula(usuari="u", clau="c")
        self.posa(adreca=self.camera.adreca, usuari="u", clau="dolenta")
        self.demana("PATCH", self.cami, json={"recorre": True})
        ara = self.fins(lambda: (c := self.connexio())["estat"] == "tallada" and c)
        self.assertEqual(ara["error"], "la càmera no accepta l'usuari o la contrasenya")
        self.demana("DELETE", f"{self.cami}/moviment", 204)
        sense = self.demana("GET", self.cami)
        self.assertEqual([sense[k] for k in ("moviment", "recorre", "directe", "connexio")], [None, False, False, None])

    def test_si_no_arriba_mai_al_lloc_es_diu(self):
        una = mock.Mock(spec=ronda.Ronda, falles={})
        for be, vegades in ((False, 0), (False, 0), (True, 0), (False, 0), (False, 0), (False, 1)):
            ronda.Ronda._compta(una, ronda.NO_HI_ARRIBA, be)
            self.assertEqual(una._falla.call_count, vegades)

    def test_tots_els_animals_nomes_si_es_mou(self):
        self.simula()
        self.posa(adreca=self.camera.adreca)
        self.demana("PATCH", self.cami, json={"filtres": {"mira": "animals"}})
        self.demana("PATCH", self.cami, 409, json={"directe": True})
        self.demana("PATCH", self.cami, json={"recorre": True})


if __name__ == "__main__":
    import unittest
    unittest.main()
