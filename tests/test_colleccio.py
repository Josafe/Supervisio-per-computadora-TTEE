"""La col·lecció de cadascú (RF-37)."""
import io
import sqlite3
from unittest import mock

from fastapi.testclient import TestClient
from PIL import Image

from fauna import api, basedades
from fauna.basedades import BaseDades
from fauna.usuaris import resum_sessio
from tests.test_api import DetectorFals, ProvaAPI, foto

MARTINET, CAIXA = "/api/colleccio/Egretta garzetta", {"x1": 0, "y1": 0, "x2": 0.5, "y2": 1}


class AmbDetector(ProvaAPI):
    def setUp(self):
        super().setUp()
        sense_gent = mock.patch.object(DetectorFals, "numeros", lambda _, imatges, llindar: [[]] * len(imatges), create=True)
        sense_gent.start()
        self.addCleanup(sense_gent.stop)

    def meva(self):
        return self.demana("GET", "/api/colleccio")


class TestColleccio(AmbDetector):
    def test_apuntar_i_treure(self):
        self.assertEqual(self.meva(), [])
        self.demana("PUT", "/api/colleccio/Draco dracarys", 404)
        for quan, dies in (("2026-05-03T10:00:00", 1), ("2026-05-03T19:00:00", 1), ("2026-05-04T08:00:00", 2)):
            with mock.patch.object(basedades, "ara", lambda quan=quan: quan):
                self.demana("PUT", MARTINET, 204)
            self.assertEqual(self.meva(), [{"especie": "Egretta garzetta", "primera": "2026-05-03T10:00:00", "ultima": quan, "dies": dies, "versio": 0}])
        self.demana("DELETE", MARTINET, 204)
        self.assertEqual(self.meva(), [])

    def test_la_foto(self):
        self.demana("PUT", f"{MARTINET}/foto", 404, content=foto(), params=CAIXA)  # primer s'ha d'apuntar
        self.demana("PUT", MARTINET, 204)
        self.demana("GET", f"{MARTINET}/foto", 404)
        self.demana("PUT", f"{MARTINET}/foto", 204, content=foto(), params=CAIXA)
        with Image.open(io.BytesIO(foto())) as sencera, Image.open(io.BytesIO(self.demana("GET", f"{MARTINET}/foto"))) as desada:
            self.assertEqual((desada.format, desada.width / desada.height), ("JPEG", sencera.width / 2 / sencera.height))
        self.demana("PUT", f"{MARTINET}/foto", 422, content=b"no", params=CAIXA)
        self.demana("PUT", f"{MARTINET}/foto", 422, content=foto(), params={**CAIXA, "x2": 0.001})
        self.demana("PUT", MARTINET, 204)  # tornar-lo a veure no en perd la foto
        self.assertEqual(self.meva()[0]["versio"], 1)

    def test_cadascu_te_la_seva(self):
        self.demana("PUT", MARTINET, 204)
        self.demana("PUT", f"{MARTINET}/foto", 204, content=foto(), params=CAIXA)
        self.bd.tanca_sessio(resum_sessio("sessio-de-prova"))
        self.entra(self.client, "Una altra")
        self.assertEqual(self.meva(), [])
        self.demana("GET", f"{MARTINET}/foto", 404)
        self.demana("DELETE", MARTINET, 204)
        self.assertEqual(len(self.bd.colleccio(("usuari", "Prova"))), 1)
        self.bd.esborra_usuari("Prova")  # amb l'usuari se'n va tot, també les fotos
        with self.bd._obre() as con:
            self.assertEqual(con.execute("SELECT count(*) FROM vistos").fetchone()[0], 0)

    def test_la_base_de_dades_d_abans_dels_convidats(self):
        self.demana("PUT", MARTINET, 204)  # crea l'usuari i prova que les taules noves hi són
        with self.bd._obre() as con:
            con.executescript(f"DROP TABLE vistos; DROP TABLE colleccions; {basedades.COLLECCIO_USUARIS} ALTER TABLE cameres DROP COLUMN punt; ALTER TABLE cameres DROP COLUMN moviment; ALTER TABLE cameres DROP COLUMN recorre; ALTER TABLE objectes DROP COLUMN alhora; PRAGMA user_version = 10;")
            con.execute("INSERT INTO colleccio SELECT id, 'Egretta garzetta', '2026-05-03', '2026-05-04', 2, x'ff', 3 FROM usuaris")
        nova, meu = BaseDades(self.bd.cami), ("usuari", "Prova")
        self.assertEqual(nova.colleccio(meu), [{"especie": "Egretta garzetta", "primera": "2026-05-03", "ultima": "2026-05-04", "dies": 2, "versio": 3}])
        self.assertEqual(nova.foto_vist(meu, "Egretta garzetta"), b"\xff")
        with self.assertRaises(sqlite3.IntegrityError):
            nova.apunta_vist(("usuari", "Ningú"), "Egretta garzetta")


class TestConvidats(AmbDetector):
    """Molts poden entrar amb un sol enllaç."""

    def setUp(self):
        super().setUp()
        self.codi = self.demana("POST", "/api/invitacions", 201, json={"nom": "Colla", "dies": 1})["codi"]

    def convidat(self, client=None):
        client = client or TestClient(self.client.app, base_url="http://localhost")
        self.assertEqual(client.post("/api/convidat", json={"codi": self.codi}).status_code, 200)
        return client

    def quants(self, client):
        return len(client.get("/api/colleccio").json())

    def test_cada_aparell_te_la_seva(self):
        self.demana("PUT", MARTINET, 204)
        un, altre = self.convidat(), self.convidat()
        self.assertEqual((self.quants(un), un.get(f"{MARTINET}/foto").status_code), (0, 404))
        self.assertNotIn(api.GALETA_COLLECCIO, un.cookies)  # si no en desa cap, no se li posa cap clau
        self.assertEqual(un.put(MARTINET).status_code, 204)
        self.assertEqual(un.put(f"{MARTINET}/foto", content=foto(), params=CAIXA).status_code, 204)
        self.assertEqual((self.quants(un), self.quants(altre), len(self.meva())), (1, 0, 1))
        self.assertEqual((un.get(f"{MARTINET}/foto").status_code, altre.get(f"{MARTINET}/foto").status_code), (200, 404))
        self.assertEqual(altre.delete("/api/colleccio").status_code, 204)
        self.assertEqual(self.quants(un), 1)
        self.assertEqual(un.delete("/api/colleccio").status_code, 204)
        self.assertEqual((self.quants(un), len(self.meva())), (0, 1))

    def test_la_troba_quan_torna_a_entrar(self):
        un = self.convidat()
        un.put(MARTINET)
        un.post("/api/sortida")
        self.assertEqual(un.get("/api/colleccio").status_code, 401)  # la clau de la col·lecció no serveix per entrar
        self.assertEqual(self.quants(self.convidat(un)), 1)
        with self.bd._obre() as con:
            con.execute("UPDATE colleccions SET usada = usada - ?", (basedades.DIES_COLLECCIO * 24 * 3600 + 60,))
        self.demana("PUT", MARTINET, 204)
        self.assertEqual(self.quants(self.convidat(un)), 0)  # ha passat massa temps
        self.assertEqual(len(self.meva()), 1)

    def test_els_limits(self):
        with mock.patch.object(basedades, "COLLECCIONS_CONVIDAT", 1), mock.patch.object(basedades, "VISTOS_CONVIDAT", 1):
            un, altre = self.convidat(), self.convidat()
            self.assertEqual([un.put(MARTINET).status_code, un.put(MARTINET).status_code, un.put("/api/colleccio/Pelophylax perezi").status_code,
                              altre.put(MARTINET).status_code], [204, 204, 409, 409])
            for especie in ("Egretta garzetta", "Pelophylax perezi"):  # els usuaris no en tenen
                self.demana("PUT", f"/api/colleccio/{especie}", 204)
