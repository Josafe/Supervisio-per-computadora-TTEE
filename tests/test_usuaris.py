import asyncio
import re
import unittest
from argparse import ArgumentTypeError
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from time import monotonic, sleep
from unittest import mock

import httpx
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from fauna import api, so, usuaris, viu
from fauna.analisi import Analitzador
from fauna.basedades import Conflicte, NoExisteix
from fauna.proteccio import COS_MAXIM, REBEN_FITXERS, fitxer_web
from fauna.usuaris import ERRORS, ESPERA, MassaErrors, Porter, clau_correcta, resum_clau, resum_sessio
from scripts.serveix import nom_de_tailscale, nom_valid
from scripts.usuaris import fes
from tests.test_api import DetectorFals, ProvaAPI, foto
from tests.test_so import gravacio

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
        self.assertEqual(self.entrada(usuari=" NÚRIA "), {"nom": "Núria", "convidat": False})
        self.assertEqual(self.demana("GET", "/api/sessio"), {"nom": "Núria", "convidat": False})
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

    def test_des_del_telefon(self):
        nom = "pc.xarxa.ts.net"
        app = api.crea_app(self.bd, self.treballador, {}, nom_privat=nom)
        cos = {"usuari": "Núria", "clau": CLAU}
        # L'intermediari parla amb nosaltres per http i conserva el nom.
        client = TestClient(app, base_url=f"http://{nom}")
        for origen, codi in ((f"https://{nom}", 200), (f"http://{nom}", 403), ("https://altre.xarxa.ts.net", 403)):
            resposta = client.post("/api/entrada", json=cos, headers={"Origin": origen})
            self.assertEqual(resposta.status_code, codi, origen)
            self.assertEqual("Secure" in resposta.headers.get("set-cookie", ""), codi == 200)
        for base, origen, codi in (("http://localhost", "http://localhost", 200), ("http://altre.xarxa.ts.net", None, 400)):
            resposta = TestClient(app, base_url=base).post("/api/entrada", json=cos, headers={"Origin": origen} if origen else {})
            self.assertEqual(resposta.status_code, codi, base)
        for cami in ("/docs", "/redoc", "/openapi.json"):
            self.assertEqual(client.get(cami).status_code, 404, cami)
        # Sense dir el nom, no s'hi arriba.
        self.assertEqual(self.client.get("/", headers={"Host": nom}).status_code, 400)

    def test_el_nom_de_l_ordinador(self):
        for text in ("pc.xarxa.ts.net", " https://PC.xarxa.ts.net/ ", "pc.xarxa.ts.net."):
            self.assertEqual(nom_valid(text), "pc.xarxa.ts.net")
        for dolent in ("*", "*.ts.net", "pc", "http://pc.ts.net", "pc.ts.net:443", "a b.net", "", "127.0.0.1"):
            with self.assertRaises(ArgumentTypeError, msg=dolent):
                nom_valid(dolent)

    def test_el_nom_el_diu_tailscale(self):
        estat = {"Web": {"pc.xarxa.ts.net:443": {"Handlers": {"/": {"Proxy": "http://127.0.0.1:8770"}}}}}
        self.assertEqual(nom_de_tailscale(estat, 8770), "pc.xarxa.ts.net")
        publicat = {**estat, "AllowFunnel": {"pc.xarxa.ts.net:443": True}}
        for dolent, port in ((estat, 8771), ({}, 8770), ({"Web": None}, 8770), (publicat, 8770)):
            with self.assertRaises(ValueError):
                nom_de_tailscale(dolent, port)

    def test_el_mateix_missatge_si_l_usuari_no_existeix(self):
        self.assertEqual(self.entrada(401, clau="no és aquesta"), self.entrada(401, usuari="ningú"))
        self.entrada(422, usuari="")

    def test_massa_errors(self):
        for _ in range(ERRORS):
            self.entrada(401, clau="no és aquesta")
        self.assertIn("massa intents", self.entrada(429)["detail"].lower())  # ni amb la bona
        self.bd.crea_usuari("Pau", resum_clau(CLAU))
        self.entrada(usuari="Pau")  # els altres poden entrar

    def test_els_errors_d_un_altre_no_em_deixen_fora(self):
        porter = Porter(self.bd, lambda: 0)
        for _ in range(ERRORS):
            porter.entra("Núria", "dolenta", "100.64.0.9")
        with self.assertRaises(MassaErrors):
            porter.entra("Núria", CLAU, "100.64.0.9")
        self.assertEqual(porter.entra("Núria", CLAU, "100.64.0.1")[1], "Núria")
        # Canviar d'aparell cada cop tampoc no permet provar-ne moltes.
        for i in range(usuaris.ERRORS_NOM - ERRORS):
            self.assertIsNone(porter.entra("Núria", "dolenta", f"lloc{i}"))
        with self.assertRaises(MassaErrors):
            porter.entra("Núria", CLAU, "100.64.0.1")

    def test_molts_alhora_no_aturen_l_aplicacio(self):
        porter = Porter(self.bd)
        with porter.pany, ThreadPoolExecutor() as fils:
            esperen = [fils.submit(porter.entra, "Núria", CLAU) for _ in range(usuaris.ALHORA + 3)]
            fets, fi = [], monotonic() + 10
            while len(fets) < 3 and monotonic() < fi:
                fets = [f for f in esperen if f.done()]
                sleep(0.01)
            self.assertEqual([type(f.exception()) for f in fets], [MassaErrors] * 3)
            porter.pany.release()
            self.assertEqual({f.result()[1] for f in esperen if f not in fets}, {"Núria"})
            porter.pany.acquire()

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


class TestConvidats(ProvaAPI):
    """El client de ProvaAPI ja ha entrat com a usuari; el convidat en fa servir un altre."""

    def convida(self, nom="Colla", dies=1):
        return self.demana("POST", "/api/invitacions", 201, json={"nom": nom, "dies": dies})

    def convidat(self, codi, espera=200):
        client = TestClient(self.client.app, base_url="http://localhost")
        resposta = client.post("/api/convidat", json={"codi": codi})
        self.assertEqual(resposta.status_code, espera, resposta.text)
        return client

    def test_nomes_pot_fer_la_prova_en_viu(self):
        client = self.convidat(self.convida()["codi"])
        self.assertEqual(client.get("/api/sessio").json(), {"nom": "Colla", "convidat": True})
        rutes = [r for r in client.app.routes if isinstance(r, APIRoute) and r.path not in api.SENSE_ENTRAR | api.PER_CONVIDATS]
        self.assertGreater(len(rutes), 20)
        for ruta in rutes:
            for metode in ruta.methods:
                with self.subTest(metode=metode, cami=ruta.path):
                    self.assertEqual(client.request(metode, re.sub(r"\{\w+\}", "1", ruta.path)).status_code, 403)
        with mock.patch.object(DetectorFals, "numeros", lambda _, imatges, llindar: [[(47, (0, 0, 10, 10), 0.6)]], create=True):
            self.assertEqual(client.post("/api/viu", content=foto()).json()["objectes"][0]["nom"], "tassa")
        with mock.patch.object(so, "hi_es", lambda: True), mock.patch.object(Analitzador, "escolta_en_viu", lambda *_: [{"Egretta garzetta": 0.6}]):
            for _ in range(api.ESCOLTEN + 1):  # cada un deixa el lloc en acabar
                self.assertEqual(client.post("/api/viu/so", content=gravacio(3, canals=1)).json()["trossos"], [[["Egretta garzetta", 0.6]]])
        for dolent in ("camera=1", "coses=tot"):
            self.assertEqual(client.post(f"/api/viu?{dolent}", content=foto()).status_code, 403)

    def test_per_molts_convidats_que_hi_hagi_tothom_te_resposta(self):
        """RF-57: s'esperen, per ordre, i un usuari hi passa abans que els convidats que ja feien cua."""
        codi, passen, miren, maxim = self.convida()["codi"], [], 0, 0
        pany, noms = Lock(), ["c1", "c2", "c3", "c4", "c5", "c6", "c7", "u1"]
        claus = {nom: self.client.cookies[api.GALETA] if nom == "u1" else self.convidat(codi).cookies[api.GALETA] for nom in noms}

        def mira(_, imatge, *__):
            nonlocal miren, maxim
            with pany:
                miren, maxim = miren + 1, max(maxim, miren + 1)
                passen.append(imatge.width)
            sleep(0.1)
            with pany:
                miren -= 1
            return []

        async def tots():
            # Tots al mateix bucle, com al servidor de veritat.
            transport = httpx.ASGITransport(app=self.client.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
                async def un(i, nom):
                    await asyncio.sleep(0.01 * i)
                    return (await client.post("/api/viu", content=foto(mida=(100 + i, 100)), headers={"Cookie": f"{api.GALETA}={claus[nom]}"})).status_code
                return await asyncio.gather(*(un(i, nom) for i, nom in enumerate(noms)))

        with mock.patch.object(viu, "mira", mira):
            self.assertEqual(asyncio.run(tots()), [200] * len(noms))
        self.assertEqual(maxim, api.MIREN)
        self.assertLess(passen.index(107), 6)  # ha arribat l'últim, amb quatre convidats esperant

    def test_treure_la_invitacio_els_fa_fora(self):
        una = self.convida()
        client = self.convidat(una["codi"])
        self.convidat("inventat", 404)
        llista, = self.demana("GET", "/api/invitacions")["invitacions"]
        self.assertEqual((llista["nom"], llista["aparells"]), ("Colla", 1))
        self.assertNotIn(una["codi"], str(llista))
        self.demana("DELETE", f"/api/invitacions/{una['id']}", 204)
        self.assertEqual(client.get("/api/cataleg").status_code, 401)
        self.convidat(una["codi"], 404)
        self.demana("DELETE", f"/api/invitacions/{una['id']}", 404)

    def test_caduca(self):
        una = self.convida()
        client = self.convidat(una["codi"])
        with self.bd._obre() as con:
            con.execute("UPDATE invitacions SET caduca = 1")
        self.assertEqual(client.get("/api/sessio").status_code, 401)
        self.convidat(una["codi"], 404)
        self.assertEqual(self.demana("GET", "/api/invitacions")["invitacions"], [])
        self.demana("POST", "/api/invitacions", 422, json={"nom": "Colla", "dies": 400})

    def test_un_maxim_d_aparells(self):
        codi = self.convida()["codi"]
        with mock.patch.object(api, "APARELLS", 2):
            primer = self.convidat(codi)
            self.convidat(codi)
            self.convidat(codi, 409)
            self.assertEqual(primer.post("/api/sortida").status_code, 204)
            self.convidat(codi)


class TestProteccio(ProvaAPI):
    def setUp(self):
        super().setUp()
        self.web = self.arrel / "web"
        (self.web / "assets").mkdir(parents=True)
        (self.web / "index.html").write_text("inici", "utf-8")
        (self.web / "assets" / "a.js").write_text("codi", "utf-8")
        (self.arrel / "secret.txt").write_text("secret", "utf-8")

    def test_les_adreces_de_fitxers(self):
        self.assertEqual(fitxer_web(self.web, "assets/a.js").read_text("utf-8"), "codi")
        with mock.patch.object(Path, "resolve", side_effect=AssertionError("ha tocat el disc")):
            for dolent in (r"\\altre\carpeta\x", "//altre/carpeta/x", "/etc/passwd", "C:/Windows/win.ini", "index.html:x",
                           "../secret.txt", r"assets\..\..\secret.txt", "assets/../../secret.txt", ".env", "", "a\0b"):
                self.assertIsNone(fitxer_web(self.web, dolent), dolent)
        app = api.crea_app(self.bd, self.treballador, {}, web=self.web)
        client = TestClient(app, base_url="http://localhost")
        self.assertEqual(client.get("/assets/a.js").text, "codi")
        for dolent in ("/%5C%5Caltre%5Ccarpeta%5Cx", "/..%2Fsecret.txt", "/..%5Csecret.txt"):
            self.assertEqual(client.get(dolent).text, "inici")

    def test_un_cos_massa_gran(self):
        self.client.cookies.clear()
        gros = b'{"usuari": "a", "clau": "' + b"x" * COS_MAXIM + b'"}'
        for cami in ("/api/entrada", "/api/convidat", "/api/cameres"):
            for cos in (gros, iter([gros[:1000], gros[1000:]])):  # dient quant fa, i sense dir-ho
                resposta = self.client.post(cami, content=cos, headers={"Content-Type": "application/json"})
                self.assertEqual(resposta.status_code, 413, cami)
                self.assertIn("massa gran", resposta.json()["detail"])

    def test_les_que_reben_fitxers_miren_abans_qui_es(self):
        """Són les úniques sense aquest límit: no poden llegir res si no s'ha entrat."""
        self.client.cookies.clear()
        for metode, cami in (("POST", "/api/viu"), ("PUT", "/api/cameres/1/foto"), ("PUT", "/api/colleccio/Egretta garzetta/foto"),
                             ("PUT", "/api/analisis/1/fitxers/a.mp4")):
            self.assertTrue(REBEN_FITXERS.fullmatch(cami))
            self.assertEqual(self.client.request(metode, cami, content=b"x" * 2 * COS_MAXIM).status_code, 401)

    def test_les_capcaleres(self):
        for cami in ("/api/sessio", "/api/no_hi_es", "/api/cataleg"):
            capcaleres = self.client.get(cami).headers
            self.assertIn("frame-ancestors 'none'", capcaleres["content-security-policy"])
            self.assertEqual(capcaleres["x-content-type-options"], "nosniff")
        self.assertNotIn("content-security-policy", self.client.get("/docs").headers)


class TestSessio(unittest.TestCase):
    def test_el_resum_no_es_la_clau(self):
        self.assertNotEqual(resum_sessio("a"), "a")


if __name__ == "__main__":
    unittest.main()
