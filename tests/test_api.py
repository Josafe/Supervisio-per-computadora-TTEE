import csv
import io
import tempfile
import time
import unittest
from pathlib import Path
from threading import Event
from unittest import mock

import cv2
import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from fauna import api, filtres
from fauna.analisi import Analitzador
from fauna.basedades import BaseDades, Conflicte
from fauna.cua import Treballador
from fauna.filtres import Filtres, Regla, escriu
from fauna.importa import JaHiEs, importa
from fauna.passada import COLUMNES_FOTO

LLISTA = {"Egretta garzetta": {"recents": 500, "mesos": [9] * 12}}
VIGILATS = {"Threskiornis aethiopicus"}
IBIS = [("Threskiornis aethiopicus", 0.9), ("Egretta garzetta", 0.05)]


class DetectorFals:
    """Troba sempre el mateix. porta: si està tancada, espera, per poder cancel·lar a mitges."""

    llindar = 0.2

    def __init__(self):
        self.porta, self.ha_entrat = Event(), Event()
        self.porta.set()

    def deteccions(self, imatge):
        self.ha_entrat.set()
        self.porta.wait(10)
        w, h = imatge.size
        return [("ocell", (w * 0.1, h * 0.1, w * 0.4, h * 0.4), 0.9), ("persona", (w * 0.6, 0, w * 0.9, h * 0.9), 0.8)]


class IdentificadorFals:
    def identifica(self, imatges):
        return [IBIS for _ in imatges]


def analitzador_fals(detector):
    analitzador = object.__new__(Analitzador)
    analitzador.llista, analitzador.vigilats = LLISTA, VIGILATS
    analitzador.detector, analitzador.identificador = detector, IdentificadorFals()
    analitzador.models = {"detector": "fals"}
    return analitzador


def foto(data=None, format="JPEG"):
    imatge, sortida = Image.new("RGB", (200, 100), (255, 255, 255)), io.BytesIO()
    exif = Image.Exif()
    if data:
        exif[0x0132] = data
    imatge.save(sortida, format, exif=exif)
    return sortida.getvalue()


class ProvaAPI(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.arrel = Path(carpeta.name)
        canvi = mock.patch.object(filtres, "CARPETA", self.arrel / "filtres")
        canvi.start()
        self.addCleanup(canvi.stop)
        self.detector = DetectorFals()
        self.bd = BaseDades(self.arrel / "resultats" / "fauna.db")
        self.treballador = Treballador(self.bd, self.arrel / "entrades", self.arrel / "resultats",
                                       lambda: analitzador_fals(self.detector))
        app = api.crea_app(self.bd, self.treballador, LLISTA, VIGILATS, list(LLISTA))
        client = TestClient(app, base_url="http://localhost")
        self.client = client.__enter__()
        self.addCleanup(client.__exit__, None, None, None)
        self.addCleanup(self.detector.porta.set)

    def demana(self, metode, cami, codi=200, **opcions):
        resposta = self.client.request(metode, cami, **opcions)
        self.assertEqual(resposta.status_code, codi, resposta.text)
        return resposta.json() if resposta.headers.get("content-type") == "application/json" else resposta.content

    def nova(self, fitxers, comenca=True, **camps):
        id_analisi = self.demana("POST", "/api/analisis", 201, json={"nom": "prova", **camps})["id"]
        for nom, cos in fitxers.items():
            self.demana("PUT", f"/api/analisis/{id_analisi}/fitxers/{nom}", 201, content=cos)
        if comenca:
            self.demana("POST", f"/api/analisis/{id_analisi}/comenca")
        return id_analisi

    def espera(self, id_analisi, *estats):
        for _ in range(500):
            analisi = self.demana("GET", f"/api/analisis/{id_analisi}")
            if analisi["estat"] in (estats or ("feta", "fallada", "cancellada")):
                return analisi
            time.sleep(0.01)
        self.fail(f"l'anàlisi no acaba: {analisi}")

    def entrades(self):
        return [f for f in self.arrel.glob("entrades/**/*") if f.is_file()]


class TestAnalisi(ProvaAPI):
    def test_una_foto_de_punta_a_punta(self):
        analisi = self.espera(self.nova({"a.jpg": foto("2026:05:03 07:45:00")}))
        self.assertEqual((analisi["estat"], analisi["objectes"], analisi["avisos"], analisi["per_repassar"]),
                         ("feta", 1, 1, 1), analisi)
        self.assertEqual((analisi["fet"], analisi["total"], analisi["models"]), (1, 1, {"detector": "fals"}))
        self.assertEqual(self.entrades(), [])  # RF-16

        resposta = self.demana("GET", "/api/objectes?grup=repas&repassat=false")
        objecte = resposta["objectes"][0]
        self.assertEqual((resposta["total"], objecte["proposada"], objecte["resultat"], objecte["data"], objecte["mes"],
                          objecte["caixa"], objecte["altres"]),
                         (1, "Threskiornis aethiopicus", "vigilada", "2026-05-03", 5, [20, 10, 80, 40], ["Egretta garzetta"]))
        self.assertNotIn("retall", objecte)
        retall = self.demana("GET", f"/api/objectes/{objecte['id']}/retall")
        self.assertEqual(Image.open(io.BytesIO(retall)).size, (84, 84))

    def test_un_video(self):
        cami = self.arrel / "prova.mp4"
        sortida = cv2.VideoWriter(str(cami), cv2.VideoWriter_fourcc(*"mp4v"), 10, (200, 100))
        for _ in range(12):
            sortida.write(np.full((100, 200, 3), 255, np.uint8))
        sortida.release()
        analisi = self.espera(self.nova({"v.mp4": cami.read_bytes(), "f.jpg": foto()}, data="2026-05-03"))
        self.assertEqual((analisi["estat"], analisi["total"], analisi["avisos"], analisi["mes"]), ("feta", 13, 2, 5), analisi)
        objectes = {o["fitxer"]: o for o in self.demana("GET", f"/api/objectes?analisi={analisi['id']}")["objectes"]}
        self.assertEqual((objectes["v.mp4"]["data"], objectes["f.jpg"]["data"]), ("2026-05-03", "2026-05-03"))
        self.assertGreater(objectes["v.mp4"]["vots"], 0)
        numero = next(f["numero"] for f in analisi["fitxers"] if f["nom"] == "v.mp4")
        cami.write_bytes(self.demana("GET", f"/api/analisis/{analisi['id']}/videos/{numero}"))
        ok, fotograma = cv2.VideoCapture(str(cami)).read()
        self.assertTrue(ok)
        self.assertTrue(np.all(np.abs(fotograma[45, 150].astype(int) - 128) < 12), fotograma[45, 150])  # persona tapada
        self.demana("GET", f"/api/analisis/{analisi['id']}/videos/99", 404)
        self.assertEqual(self.entrades(), [])

    def test_un_fitxer_dolent_no_atura_la_resta(self):
        analisi = self.espera(self.nova({"mal.jpg": b"hola", "mal.mp4": b"hola", "be.png": foto(format="PNG")}))
        self.assertEqual((analisi["estat"], analisi["objectes"]), ("feta", 1))
        self.assertEqual({f["nom"]: bool(f["error"]) for f in analisi["fitxers"]},
                         {"mal.jpg": True, "mal.mp4": True, "be.png": False})

    def test_si_tots_son_dolents_falla(self):
        analisi = self.espera(self.nova({"mal.jpg": b"hola"}))
        self.assertEqual((analisi["estat"], analisi["error"]), ("fallada", "no s'ha pogut obrir cap fitxer"))

    def test_un_error_no_deixa_res_i_la_cua_continua(self):
        with mock.patch.object(IdentificadorFals, "identifica", side_effect=RuntimeError("sense memòria")), \
                self.assertLogs("fauna", "ERROR"):
            analisi = self.espera(self.nova({"a.jpg": foto()}))
        self.assertEqual((analisi["estat"], analisi["error"], analisi["objectes"]), ("fallada", "sense memòria", 0))
        self.assertEqual(self.entrades(), [])
        self.assertEqual(list(self.arrel.glob("resultats/analisi_*")), [])
        self.assertEqual(self.espera(self.nova({"a.jpg": foto()}))["estat"], "feta")

    def test_canviar_un_filtre_no_canvia_el_que_ja_hi_ha(self):
        self.demana("PUT", "/api/filtres/llacuna", json={"objectes": {"persona": {"accio": "registra"}}})
        analisi = self.espera(self.nova({"a.jpg": foto()}, filtres="llacuna"))
        self.assertEqual(analisi["objectes"], 2)
        self.demana("PUT", "/api/filtres/llacuna", json={"objectes": {"ocell": {"accio": "ignora"}}})
        self.assertEqual(self.demana("GET", f"/api/analisis/{analisi['id']}")["filtres"], analisi["filtres"])

    def test_cancellar_en_marxa_i_en_espera(self):
        self.detector.porta.clear()
        una = self.nova({f"{i}.jpg": foto() for i in range(3)})
        self.assertTrue(self.detector.ha_entrat.wait(5))
        altra = self.nova({"b.jpg": foto()})
        for id_analisi in (una, altra):
            self.assertEqual(self.demana("POST", f"/api/analisis/{id_analisi}/cancella")["estat"], "cancellada")
        self.detector.porta.set()
        self.assertEqual(self.espera(self.nova({"c.jpg": foto()}))["estat"], "feta")  # la cua segueix viva
        for id_analisi in (una, altra):
            analisi = self.demana("GET", f"/api/analisis/{id_analisi}")
            self.assertEqual((analisi["estat"], analisi["objectes"]), ("cancellada", 0))
            self.demana("POST", f"/api/analisis/{id_analisi}/cancella", 409)
        self.assertEqual(self.entrades(), [])
        self.assertEqual(len(list(self.arrel.glob("resultats/analisi_*"))), 1)


class TestPujades(ProvaAPI):
    def test_no_es_pot_comencar_sense_fitxers_ni_tocar_despres(self):
        id_analisi = self.nova({}, comenca=False)
        self.demana("POST", f"/api/analisis/{id_analisi}/comenca", 409)
        id_analisi = self.nova({"a.jpg": foto()})
        self.demana("PUT", f"/api/analisis/{id_analisi}/fitxers/b.jpg", 409, content=foto())
        self.demana("POST", f"/api/analisis/{id_analisi}/comenca", 409)

    def test_fitxers_que_no_s_accepten(self):
        id_analisi = self.nova({"a.jpg": foto()}, comenca=False)
        cami = f"/api/analisis/{id_analisi}/fitxers/"
        self.demana("PUT", cami + "a.exe", 415, content=b"x")
        self.demana("PUT", cami + "a.jpg", 409, content=b"x")  # repetit
        self.demana("PUT", cami + "buit.jpg", 422, content=b"")
        self.demana("PUT", cami + "x" * 200 + ".jpg", 415, content=b"x")
        self.demana("PUT", cami + "a%0A.jpg", 415, content=b"x")
        self.demana("PUT", cami + "..%2F..%2Ffora.jpg", 404, content=b"x")
        self.demana("PUT", "/api/analisis/99/fitxers/a.jpg", 404, content=b"x")
        with mock.patch.object(api, "MIDA_MAXIMA", 10):
            self.demana("PUT", cami + "gran.jpg", 413, content=b"x" * 11)
            self.demana("PUT", cami + "gran2.jpg", 413, content=iter([b"x" * 6, b"x" * 6]))  # no diu la mida
        self.assertEqual([f.name for f in self.entrades()], ["00001.jpg"])
        self.assertEqual([f["nom"] for f in self.demana("GET", f"/api/analisis/{id_analisi}")["fitxers"]], ["a.jpg"])

    def test_un_nom_estrany_es_nomes_un_text(self):
        analisi = self.espera(self.nova({"..%5C..%5CNUL.jpg": foto()}))
        self.assertEqual((analisi["estat"], analisi["fitxers"][0]["nom"]), ("feta", "..\\..\\NUL.jpg"))

    def test_dades_dolentes(self):
        for dades in ({}, {"nom": ""}, {"nom": "a", "mes": 13}, {"nom": "a", "data": "ahir"}, {"nom": "a", "x": 1}):
            with self.subTest(dades=dades):
                self.demana("POST", "/api/analisis", 422, json=dades)
        self.demana("POST", "/api/analisis", 404, json={"nom": "a", "filtres": "no-hi-es"})
        self.demana("POST", "/api/analisis", 422, json={"nom": "a", "filtres": "../fora"})


class TestRepas(ProvaAPI):
    def setUp(self):
        super().setUp()
        self.espera(self.nova({"a.jpg": foto("2026:05:03 07:45:00"), "b.jpg": foto("2025:05:03 07:45:00")}))
        self.ids = [o["id"] for o in self.demana("GET", "/api/objectes")["objectes"]]

    def test_confirmar_corregir_i_esborrar(self):
        cami = f"/api/objectes/{self.ids[0]}/repas"
        self.assertEqual(self.demana("PUT", cami, json={"veredicte": "confirmada"})["resultat_repas"], "vigilada")
        fet = self.demana("PUT", cami, json={"veredicte": "corregida", "especie": "Egretta garzetta"})
        self.assertEqual((fet["especie"], fet["resultat_repas"], fet["resultat"]), ("Egretta garzetta", "habitual", "vigilada"))
        self.assertEqual(self.demana("GET", "/api/objectes?repassat=false")["total"], 1)
        self.assertEqual(self.demana("GET", "/api/objectes?especie=Egretta garzetta")["total"], 1)
        self.demana("DELETE", cami, 204)
        self.assertEqual(self.demana("GET", "/api/objectes?repassat=false")["total"], 2)

    def test_respostes_dolentes(self):
        cami = f"/api/objectes/{self.ids[0]}/repas"
        for dades in ({"veredicte": "inventat"}, {"veredicte": "corregida"}, {"veredicte": "corregida", "especie": "=1+1"}):
            with self.subTest(dades=dades):
                self.demana("PUT", cami, 422, json=dades)
        self.demana("PUT", "/api/objectes/999/repas", 404, json={"veredicte": "no_se"})
        self.demana("GET", "/api/objectes/999/retall", 404)
        self.demana("GET", "/api/objectes?grup=tot", 422)
        self.demana("GET", "/api/objectes?limit=1000", 422)

    def test_especies(self):
        self.assertEqual(self.demana("GET", "/api/especies"), [
            {"especie": "Threskiornis aethiopicus", "vegades": 2, "confirmades": 0,
             "primera": "2025-05-03", "ultima": "2026-05-03"}])
        self.demana("PUT", f"/api/objectes/{self.ids[0]}/repas", json={"veredicte": "no_ocell"})
        self.demana("PUT", f"/api/objectes/{self.ids[1]}/repas", json={"veredicte": "corregida", "especie": "gos"})
        self.assertEqual(self.demana("GET", "/api/especies"), [])


class TestSeguretat(ProvaAPI):
    def test_altres_webs_no_hi_poden_fer_canvis(self):
        for origen, codi in (("http://dolent.example", 403), ("null", 403), ("http://localhost:3000", 403),
                             ("http://localhost", 201)):
            with self.subTest(origen=origen):
                self.demana("POST", "/api/analisis", codi, json={"nom": "a"}, headers={"Origin": origen})
        self.demana("GET", "/api/analisis", 400, headers={"Host": "dolent.example"})

    def test_filtres(self):
        self.assertEqual(self.demana("GET", "/api/filtres"), ["general"])
        self.demana("PUT", "/api/filtres/llacuna", 422, json={"inventat": 1})
        self.demana("PUT", "/api/filtres/llacuna", 422, json={"objectes": {"gos": {"accio": []}}})
        self.demana("PUT", "/api/filtres/Amb%20espais", 422, json={})
        self.demana("GET", "/api/filtres/no-hi-es", 404)
        self.demana("GET", "/api/cataleg")


class TestBaseDades(ProvaAPI):
    def test_el_que_queda_a_mitges_en_tancar(self):
        self.treballador.atura()
        a_mitges, en_espera = self.nova({"a.jpg": foto()}), self.nova({"b.jpg": foto()})
        preparant = self.nova({"c.jpg": foto()}, comenca=False)
        self.assertEqual(self.bd.seguent(), a_mitges)
        tallada = self.arrel / "resultats" / f"analisi_{a_mitges:06d}" / "avisos"
        tallada.mkdir(parents=True)
        self.treballador.engega()
        self.assertEqual(self.espera(en_espera)["estat"], "feta")
        for id_analisi in (a_mitges, preparant):
            self.assertEqual(self.bd.analisi(id_analisi)["estat"], "fallada")
        self.assertEqual(self.entrades(), [])
        self.assertFalse(tallada.parent.exists())

    def test_importa_una_carpeta_amb_el_seu_repas(self):
        carpeta = self.arrel / "resultats" / "revisio_1"
        (carpeta / "avisos").mkdir(parents=True)
        (carpeta / "avisos" / "1.jpg").write_bytes(foto())
        escriu(carpeta / "filtres.json", Filtres(objectes={"gos": Regla("avisa")}))
        fila = dict.fromkeys(COLUMNES_FOTO, "") | {
            "foto": "a/1.jpg", "numero": 1, "objecte": "ocell", "proposada": "Egretta garzetta", "confianca": 0.9,
            "resultat": "vigilada", "altres": "Ardea alba; Ardea cinerea", "retall": "avisos/1.jpg"}
        for nom, files in (("taula.csv", [fila, fila | {"numero": 2, "retall": "../../fauna.db"}]),
                           ("repas.csv", [{"retall": "avisos/1.jpg", "veredicte": "confirmada",
                                           "especie": "Egretta garzetta", "resultat": "habitual"}])):
            with (carpeta / nom).open("w", encoding="utf-8", newline="") as fitxer:
                taula = csv.DictWriter(fitxer, fieldnames=list(files[0]))
                taula.writeheader()
                taula.writerows(files)
        self.assertEqual(importa(self.bd, carpeta, self.arrel / "resultats"), 2)
        with self.assertRaises(JaHiEs):
            importa(self.bd, carpeta, self.arrel / "resultats")
        with self.assertRaises(ValueError):
            importa(self.bd, self.arrel, self.arrel / "resultats")
        un, dos = sorted(self.demana("GET", "/api/objectes")["objectes"], key=lambda o: o["numero"])
        self.assertEqual((un["veredicte"], un["altres"], un["mes"], un["caixa"]),
                         ("confirmada", ["Ardea alba", "Ardea cinerea"], None, None))
        self.demana("GET", f"/api/objectes/{un['id']}/retall")
        self.demana("GET", f"/api/objectes/{dos['id']}/retall", 404)  # un camí que surt de la carpeta

    def test_una_base_de_dades_d_una_altra_versio(self):
        with self.bd._obre() as con:
            con.execute("PRAGMA user_version = 99")
        with self.assertRaises(RuntimeError):
            BaseDades(self.bd.cami)

    def test_no_es_pot_rebre_despres_de_cancellar(self):
        id_analisi = self.nova({}, comenca=False)
        numero = self.bd.afegeix_fitxer(id_analisi, "a.jpg")
        with self.assertRaises(Conflicte):
            self.bd.encua(id_analisi)  # encara s'està rebent
        self.demana("POST", f"/api/analisis/{id_analisi}/cancella")
        with self.assertRaises(Conflicte):
            self.bd.fitxer_rebut(id_analisi, numero)


if __name__ == "__main__":
    unittest.main()
