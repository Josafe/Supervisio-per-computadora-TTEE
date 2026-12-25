import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import cv2
import numpy as np

from fauna import directe, vigila
from fauna.vigila import BORROSA, CANVIADA, MOGUDA, TALLADA, TAPADA, Compte, Ull
from tests.test_directe import TestDirecte as BaseDirecte

MIGDIA = datetime(2026, 5, 3, 12, 0, tzinfo=timezone(timedelta(hours=2)))


def lloc(llavor=1):
    """Un paisatge inventat, amb formes que es poden reconèixer."""
    atzar = np.random.default_rng(llavor)
    imatge = np.full((480, 800, 3), 120, np.uint8)
    for _ in range(150):
        x, y, a, b = (int(v) for v in atzar.integers((0, 0, 8, 8), (800, 480, 70, 50)))
        cv2.rectangle(imatge, (x, y), (x + a, y + b), atzar.integers(20, 240, 3).tolist(), -1)
    return imatge


def mou(imatge, x):
    return cv2.warpAffine(imatge, np.float32([[1, 0, x], [0, 1, 0]]), imatge.shape[1::-1], borderMode=cv2.BORDER_REFLECT)


class TestUll(unittest.TestCase):
    def setUp(self):
        self.ull = Ull()
        self.ull.canvia_foto("1.jpg", lloc())

    def test_cada_problema(self):
        fosca = np.clip((lloc() / 255) ** 1.6 * 150, 0, 255).astype(np.uint8)
        ocells = lloc()
        ocells[200:, 100:500] = lloc(9)[200:, 100:500]
        for nom, imatge, problema in (("igual", lloc(), None), ("més fosca", fosca, None), ("un ramat al davant", ocells, None),
                                      ("vent", mou(lloc(), 8), None), ("moguda", mou(lloc(), 60), MOGUDA),
                                      ("bruta", cv2.GaussianBlur(lloc(), (0, 0), 6), BORROSA),
                                      ("tapada", np.full_like(lloc(), 60), TAPADA)):
            self.assertEqual(self.ull.mira(imatge, MIGDIA), (True, problema), nom)

    def test_un_altre_lloc_nomes_si_aqui_sempre_es_reconeix(self):
        self.assertEqual(self.ull.mira(lloc(2), MIGDIA), (False, None))
        self.ull.canvia_foto("2.jpg", lloc())
        for _ in range(10):
            self.assertEqual(self.ull.mira(lloc(), MIGDIA), (True, None))
        for _ in range(3):
            self.assertEqual(self.ull.mira(lloc(2), MIGDIA), (True, CANVIADA))
        self.assertEqual(self.ull.mira(lloc(2), MIGDIA + timedelta(hours=5)), (False, None))  # a aquella hora no se sap com és

    def test_de_nit_no_es_jutja(self):
        self.assertEqual(self.ull.mira(np.zeros_like(lloc()), MIGDIA + timedelta(hours=11)), (False, None))
        for quan, minim, maxim in ((datetime(2026, 6, 21, 12, tzinfo=timezone.utc), 71, 74), (datetime(2026, 12, 21, 12, tzinfo=timezone.utc), 24, 27),
                                   (datetime(2026, 12, 21, 18, tzinfo=timezone.utc), -20, -8)):
            self.assertTrue(minim < vigila.sol(quan) < maxim, vigila.sol(quan))


class TestCompte(unittest.TestCase):
    def passa(self, compte, problema, minut):
        return compte.apunta(problema, 60 * minut, MIGDIA + timedelta(minutes=minut))

    def test_nomes_avisa_si_dura_i_un_sol_cop(self):
        compte = Compte()
        self.assertEqual([m for m in range(0, 60) if self.passa(compte, TALLADA, m)], [10])
        self.assertEqual(vigila.avis(compte, MIGDIA)[0], "sense connexió")
        self.assertTrue(self.passa(compte, None, 60))
        self.assertEqual(vigila.avis(compte, MIGDIA), ("torna a anar bé", "No hi anava des de les 12:00."))
        self.assertFalse(self.passa(compte, None, 61))
        self.assertFalse(any(self.passa(compte, TALLADA if m % 5 else None, m) for m in range(62, 120)))

    def test_per_dir_que_s_ha_arreglat_calen_unes_quantes(self):
        compte = Compte(bones=3)
        self.assertEqual([m for m in range(0, 40) if self.passa(compte, BORROSA, m)], [30])
        self.assertEqual([self.passa(compte, *que) for que in ((None, 40), (None, 41), (BORROSA, 42), (None, 43), (None, 44), (None, 45))],
                         [False] * 5 + [True])

    def test_el_temps_sense_mirar_no_compta(self):
        compte = Compte()
        self.assertFalse(self.passa(compte, TALLADA, 0))
        self.assertFalse(self.passa(compte, TALLADA, 12 * 60))  # tota la nit
        self.assertTrue(self.passa(compte, TALLADA, 12 * 60 + 5))


class TestAvisosDeCamera(BaseDirecte):
    """Amb una càmera simulada i els minuts fets segons."""

    def setUp(self):
        super().setUp()
        rapids = {que: (minuts / 600, *textos) for que, (minuts, *textos) in vigila.PROBLEMES.items()}
        for canvi in (mock.patch.object(vigila, "PROBLEMES", rapids), mock.patch.object(vigila, "sol", lambda _: 45),
                      mock.patch.object(directe, "SEGONS_BE", 1)):
            canvi.start()
            self.addCleanup(canvi.stop)
        self.escriu(lloc())

    def escriu(self, imatge):
        sortida = cv2.VideoWriter(str(self.video), cv2.VideoWriter_fourcc(*"mp4v"), 10, (800, 480))
        for _ in range(30):
            sortida.write(imatge)
        sortida.release()

    def avisos(self):
        rebuts = []
        canvi = mock.patch.object(self.client.app.state.missatger, "_reparteix",
                                  lambda que: que["etiqueta"].startswith("camera-") and rebuts.append(que))
        canvi.start()
        self.addCleanup(canvi.stop)
        return rebuts

    def test_avisa_si_es_talla_si_torna_i_si_s_ha_mogut(self):
        rebuts, simulada = self.avisos(), self.simula()
        una, port = self.camera(simulada), simulada.server_address[1]
        self.fins(lambda: self.demana("GET", f"/api/cameres/{una}")["foto"]["versio"])
        rebuts.clear()
        simulada.tanca()
        self.fins(lambda: rebuts)
        self.assertEqual((rebuts[0]["titol"], rebuts[0]["cami"]), ("Llacuna: sense connexió", f"/cameres/{una}"))
        self.escriu(mou(lloc(), 120))
        self.simula(port=port)
        self.fins(lambda: len(rebuts) == 3)
        self.assertEqual({r["titol"] for r in rebuts[1:]}, {"Llacuna: torna a anar bé", "Llacuna: s'ha mogut"})
        self.assertEqual(self.connexio(una)["problema"]["titol"], "s'ha mogut")
        self.demana("POST", f"/api/cameres/{una}/foto/directe", 204)  # la nova foto és el lloc d'ara
        self.fins(lambda: self.connexio(una)["problema"] is None)

    def test_si_es_desconnecta_expressament_no_avisa(self):
        una = self.camera(self.simula())
        self.fins(lambda: self.connexio(una)["mirats"] > 1)
        rebuts = self.avisos()
        self.demana("PATCH", f"/api/cameres/{una}", json={"directe": False})
        self.fins(lambda: not self.entrades())
        self.assertEqual(rebuts, [])


# Els de la classe base ja es passen al seu fitxer.
for nom in [n for n in dir(BaseDirecte) if n.startswith("test_")]:
    setattr(TestAvisosDeCamera, nom, None)
del BaseDirecte

if __name__ == "__main__":
    unittest.main()
