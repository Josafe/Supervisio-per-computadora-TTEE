import re
import unittest
from datetime import datetime, timezone
from unittest import mock

from fastapi.routing import APIRoute

from fauna import api, usuaris
from fauna.basedades import Conflicte, NoExisteix
from fauna.usuaris import ERRORS, ESPERA, MassaErrors, Porter, clau_correcta, resum_clau, resum_sessio
from scripts.usuaris import fes
from tests.test_api import ProvaAPI

CLAU = "una frase de prova"


class TestUsuaris(ProvaAPI):
    def setUp(self):
        canvi = mock.patch.object(usuaris, "N", 2 ** 4)  # el cost de veritat faria els tests lents
        canvi.start()
        self.addCleanup(canvi.stop)
        super().setUp()
        self.client.cookies.clear()
        self.bd.crea_usuari("Núria", resum_clau(CLAU))

    def entrada(self, codi=200, usuari="Núria", clau=CLAU, **opcions):
        return self.demana("POST", "/api/entrada", codi, json={"usuari": usuari, "clau": clau}, **opcions)

    def test_sense_entrar_no_es_veu_res(self):
        rutes = [r for r in self.client.app.routes if isinstance(r, APIRoute) and r.path not in api.SENSE_ENTRAR]
        self.assertGreater(len(rutes), 20)
        for ruta in rutes:
            cami = re.sub(r"\{\w+\}", "1", ruta.path)
            for metode in ruta.methods:
                with self.subTest(metode=metode, cami=cami):
                    self.demana(metode, cami, 401)
        self.demana("GET", "/api/sessio", 401, headers={"Cookie": f"{api.GALETA}=inventada"})

    def test_entrar_i_sortir(self):
        self.assertEqual(self.entrada(usuari=" NÚRIA "), {"nom": "Núria"})
        self.assertEqual(self.demana("GET", "/api/sessio"), {"nom": "Núria"})
        self.demana("GET", "/api/cataleg")
        sessio = self.client.cookies[api.GALETA]
        with self.bd._obre() as con:
            self.assertNotIn(sessio, str([tuple(f) for f in con.execute("SELECT * FROM sessions")]))
        self.demana("POST", "/api/sortida", 204)
        self.assertNotIn(api.GALETA, self.client.cookies)
        # Encara que algú se n'hagués guardat la galeta, ja no serveix.
        self.demana("GET", "/api/sessio", 401, headers={"Cookie": f"{api.GALETA}={sessio}"})

    def test_la_galeta(self):
        for base, segura in (("http://localhost", False), ("https://localhost", True)):
            galeta = self.client.post(f"{base}/api/entrada", json={"usuari": "Núria", "clau": CLAU}).headers["set-cookie"]
            self.assertIn("HttpOnly", galeta)
            self.assertIn("SameSite=strict", galeta)
            self.assertEqual("Secure" in galeta, segura)

    def test_una_altra_web_no_pot_entrar(self):
        self.entrada(403, headers={"Origin": "http://dolent.example"})

    def test_el_mateix_missatge_si_l_usuari_no_existeix(self):
        self.assertEqual(self.entrada(401, clau="no és aquesta"), self.entrada(401, usuari="ningú"))
        self.entrada(422, usuari="")

    def test_massa_errors(self):
        for _ in range(ERRORS):
            self.entrada(401, clau="no és aquesta")
        self.assertIn("massa intents", self.entrada(429)["detail"].lower())  # ni amb la bona
        self.bd.crea_usuari("Pau", resum_clau(CLAU))
        self.entrada(usuari="Pau")  # els altres poden entrar

    def test_els_errors_caduquen(self):
        hora = [0]
        porter = Porter(self.bd, lambda: hora[0])
        for _ in range(ERRORS):
            self.assertIsNone(porter.entra("núria", "dolenta"))
        hora[0] = ESPERA - 1
        with self.assertRaises(MassaErrors):
            porter.entra("Núria", CLAU)
        hora[0] = ESPERA
        self.assertEqual(porter.entra("Núria", CLAU)[1], "Núria")
        self.assertEqual(porter.errors, {})

    def test_una_sessio_caduca(self):
        self.bd.obre_sessio("vella", self.bd.usuari("Núria")["id"], 0)
        self.assertIsNone(self.bd.qui_es("vella"))
        self.bd.obre_sessio("nova", self.bd.usuari("Núria")["id"], 1)
        self.assertEqual(self.bd.qui_es("nova"), "Núria")
        with self.bd._obre() as con:
            ara = datetime.now(timezone.utc).timestamp()
            self.assertEqual(con.execute("SELECT count(*) FROM sessions WHERE caduca <= ?", (ara,)).fetchone()[0], 0)

    def test_sense_cap_usuari_diu_que_cal_fer(self):
        for usuari in self.bd.usuaris():
            self.bd.esborra_usuari(usuari["nom"])
        self.assertIn("scripts/usuaris.py", self.entrada(409)["detail"])

    def test_la_contrasenya(self):
        resum = resum_clau(CLAU)
        self.assertNotIn(CLAU, resum)
        self.assertNotEqual(resum, resum_clau(CLAU))  # dues d'iguals no es veuen iguals
        self.assertTrue(clau_correcta(CLAU, resum))
        self.assertFalse(clau_correcta(CLAU + " ", resum))
        for dolenta in ("curta", "x" * 201):
            with self.assertRaises(ValueError):
                resum_clau(dolenta)

    def test_l_script(self):
        respon = lambda *claus: (lambda _pregunta, cua=iter(claus): next(cua))  # noqa: E731
        self.assertIn("Pau", fes(self.bd, "crea", " Pau ", respon(CLAU, CLAU)))
        self.assertIn("Pau", fes(self.bd, None, None))
        with self.assertRaises(Conflicte):
            fes(self.bd, "crea", "PAU")
        with self.assertRaises(ValueError):
            fes(self.bd, "crea", "Joan", respon(CLAU, "una altra frase"))
        self.assertIsNone(self.bd.usuari("Joan"))
        for accio in ("clau", "treu"):
            with self.assertRaises(NoExisteix):
                fes(self.bd, accio, "Joan")

        self.bd.obre_sessio("a", self.bd.usuari("Pau")["id"], 1)
        fes(self.bd, "clau", "pau", respon("una frase nova", "una frase nova"))
        self.assertIsNone(self.bd.qui_es("a"))
        self.assertTrue(clau_correcta("una frase nova", self.bd.usuari("Pau")["clau"]))
        self.bd.obre_sessio("b", self.bd.usuari("Pau")["id"], 1)
        fes(self.bd, "treu", "Pau")
        self.assertIsNone(self.bd.qui_es("b"))


class TestSessio(unittest.TestCase):
    def test_el_resum_no_es_la_clau(self):
        self.assertNotEqual(resum_sessio("a"), "a")


if __name__ == "__main__":
    unittest.main()
