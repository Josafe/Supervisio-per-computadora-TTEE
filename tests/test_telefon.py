import json
import time
import unittest
from unittest import mock

import httpx
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from fauna import telefon
from fauna.filtres import Filtres
from fauna.telefon import a_text, de_text
from tests.test_api import ProvaAPI, foto

# L'exemple oficial de l'RFC 8291, apartat 5.
APARELL = {"p256dh": "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4",
           "auth": "BTBZMqHH6r4Tts7J_aSIgg"}
XIFRAT = ("DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_"
          "yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN")
FCM = "https://fcm.googleapis.com/fcm/send/prova"


class TestXifrar(unittest.TestCase):
    def test_l_exemple_oficial(self):
        efimera = telefon._privada("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw")
        cos = telefon.xifra(b"When I grow up, I want to be a watermelon", **APARELL, efimera=efimera, sal=de_text("DGv6ra1nlYgDCS1FRnbzlw"))
        self.assertEqual(a_text(cos), XIFRAT)
        self.assertNotEqual(telefon.xifra(b"a", **APARELL), telefon.xifra(b"a", **APARELL))

    def test_la_signatura(self):
        clau = telefon.nova_clau()
        tros, _, publica = telefon.autoritza(FCM, clau, ara=1000).removeprefix("vapid t=").partition(", k=")
        self.assertEqual(publica, telefon.clau_publica(clau))
        cap, cos, firma = tros.split(".")
        self.assertEqual(json.loads(de_text(cos)), {"aud": "https://fcm.googleapis.com", "exp": 44200, "sub": telefon.CONTACTE})
        r, s = (int.from_bytes(de_text(firma)[i:i + 32]) for i in (0, 32))
        telefon._privada(clau).public_key().verify(encode_dss_signature(r, s), f"{cap}.{cos}".encode(), ec.ECDSA(hashes.SHA256()))

    def test_nomes_als_serveis_coneguts(self):
        for bona in (FCM, "https://web.push.apple.com/a", "https://wns2-par02p.notify.windows.com/w/?token=a"):
            telefon.valida(bona, **APARELL)
        for dolenta in ("http://fcm.googleapis.com/a", "https://127.0.0.1/a", "https://fcm.googleapis.com.dolent.com/a", "https://u@fcm.googleapis.com/",
                        "https://fcm.googleapis.com:22/", "https://dolentnotify.windows.com/", "https://notify.windows.com.x/", ""):
            with self.assertRaises(ValueError, msg=dolenta):
                telefon.valida(dolenta, **APARELL)
        for claus in ({**APARELL, "auth": "aaaa"}, {**APARELL, "p256dh": "aaaa"}, {**APARELL, "auth": "ñ"}):
            with self.assertRaises(ValueError):
                telefon.valida(FCM, **claus)


class TestMissatge(unittest.TestCase):
    ANALISI = {"id": 7, "nom": "Matí", "camera_nom": "Llacuna", "directe": True, "creada": "2026-05-03T07:42:10+02:00"}

    def fila(self, especie="Threskiornis aethiopicus", confianca=0.9, resultat="vigilada", objecte="ocell"):
        return {"proposada": especie, "confianca": confianca, "resultat": resultat, "objecte": objecte}

    def test_que_diu(self):
        noms = {"Threskiornis aethiopicus": "ibis sagrat"}
        self.assertIsNone(telefon.missatge(self.ANALISI, [self.fila(resultat="dubtosa"), self.fila(resultat="habitual")], noms))
        self.assertEqual(telefon.missatge(self.ANALISI, [self.fila(confianca=0.7), self.fila(), self.fila("Bubo bubo", 0.8, "inesperada")], noms), {
            "titol": "Ibis sagrat i 1 més", "text": "Llacuna, 07:42. Espècie vigilada. Seguretat: 90 %.", "cami": "/repas?analisi=7", "etiqueta": "analisi-7"})
        pujada = {**self.ANALISI, "directe": False, "camera_nom": None}
        self.assertEqual(telefon.missatge(pujada, [self.fila("gos", 0.8, "objecte", "gos")], {})["text"], "Matí. Ha avisat la seva regla.")
        self.assertIn("només s'ha sentit", telefon.missatge(pujada, [self.fila(objecte="cant")], {})["text"])


class TestTelefons(ProvaAPI):
    def setUp(self):
        super().setUp()
        self.respostes, self.enviats = [], []
        for que in (mock.patch.object(telefon.httpx, "post", self.rep), mock.patch.object(telefon, "ESPERES", (0, 0))):
            que.start()
            self.addCleanup(que.stop)

    def rep(self, adreca, content, headers, timeout):
        self.enviats.append((adreca, headers))
        que = self.respostes.pop(0) if self.respostes else 201
        if isinstance(que, Exception):
            raise que
        return httpx.Response(que)

    def apunta(self, adreca=FCM, codi=201):
        return self.demana("POST", "/api/telefons", codi, json={"adreca": adreca, **APARELL, "nom": "Chrome a Android"})

    def telefons(self):
        return self.demana("GET", "/api/telefons")["telefons"]

    def espera_enviats(self, quants):
        for _ in range(300):
            if len(self.enviats) >= quants:
                break
            time.sleep(0.01)
        time.sleep(0.05)
        self.assertEqual(len(self.enviats), quants)

    def test_apuntar_provar_i_treure(self):
        una = self.apunta()["id"]
        self.assertEqual(self.apunta()["id"], una)  # el mateix aparell no surt dos cops
        self.demana("POST", f"/api/telefons/{una}/prova", 204)
        (adreca, capceleres), = self.enviats
        self.assertEqual((adreca, capceleres["Content-Encoding"]), (FCM, "aes128gcm"))
        self.assertIn(f"k={self.demana('GET', '/api/telefons')['clau']}", capceleres["Authorization"])  # sempre la mateixa clau
        self.assertTrue(self.telefons()[0]["avisat"])
        self.apunta("https://exemple.com/a", 422)
        self.demana("DELETE", f"/api/telefons/{una}", 204)
        self.demana("DELETE", f"/api/telefons/{una}", 404)
        self.assertEqual(self.telefons(), [])

    def test_un_avis_arriba_i_el_que_no_avisa_no(self):
        self.apunta()
        self.apunta("https://web.push.apple.com/a")
        self.espera(self.nova({"a.jpg": foto()}))
        self.espera_enviats(2)
        with mock.patch("tests.test_api.IdentificadorFals.identifica", lambda *_, **__: [[("Egretta garzetta", 0.9)]]):
            self.espera(self.nova({"a.jpg": foto("2026:05:03 07:45:00")}))
        self.espera_enviats(2)

    def test_en_directe_nomes_el_que_es_nou(self):
        una = self.bd.crea_camera("Llacuna", Filtres())
        rebuts = []
        self.treballador.avisa = lambda analisi, files: rebuts.append((analisi["camera_nom"], len(files)))
        for _ in range(2):
            analisi = self.bd.crea("tros", "", Filtres(), camera=una, directe=True)
            numero = self.bd.afegeix_fitxer(analisi, "a.jpg")
            cami = self.arrel / "entrades" / str(analisi) / f"{numero:05d}.jpg"
            cami.parent.mkdir(parents=True)
            cami.write_bytes(foto())
            self.bd.fitxer_rebut(analisi, numero)
            self.bd.encua(analisi)
            quants = len(rebuts) + 1
            self.treballador.desperta()
            for _ in range(500):
                if len(rebuts) == quants:
                    break
                time.sleep(0.01)
        self.assertEqual(rebuts, [("Llacuna", 1), ("Llacuna", 0)])

    def test_si_falla_ho_torna_a_provar(self):
        self.apunta()
        self.respostes = [httpx.ConnectError("sense internet"), 503, 201]
        self.espera(self.nova({"a.jpg": foto()}))
        self.espera_enviats(3)
        self.assertIsNone(self.telefons()[0]["error"])
        self.respostes = [403]
        self.espera(self.nova({"b.jpg": foto()}))
        self.espera_enviats(4)  # un 403 no s'arregla sol
        self.assertEqual(self.telefons()[0]["error"], "el servei d'avisos ha respost 403")
        self.respostes = [410]
        self.assertIn("ja no vol avisos", str(self.demana("POST", f"/api/telefons/{self.telefons()[0]['id']}/prova", 502)))
        self.assertEqual(self.telefons(), [])

    def test_cadascu_els_seus(self):
        una = self.apunta()["id"]
        self.bd.crea_usuari("Altra", "scrypt$2$8$1$00$00")
        altre = self.bd.afegeix_telefon("Altra", "https://web.push.apple.com/b", APARELL["p256dh"], APARELL["auth"], "Safari")
        self.assertEqual([t["id"] for t in self.telefons()], [una])
        self.demana("DELETE", f"/api/telefons/{altre}", 404)
        self.demana("POST", f"/api/telefons/{altre}/prova", 404)
        self.bd.canvia_clau("Altra", "scrypt$2$8$1$00$01")  # si es perd el telèfon
        self.assertEqual([t["id"] for t in self.bd.telefons()], [una])
        self.bd.esborra_usuari("Prova")
        self.assertEqual(self.bd.telefons(), [])




if __name__ == "__main__":
    unittest.main()
