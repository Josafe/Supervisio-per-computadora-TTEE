import csv
import io
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from queue import SimpleQueue
from threading import Event
from unittest import mock

import av
import cv2
import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from fauna import api, filtres, so
from fauna.analisi import Analitzador
from fauna.basedades import BaseDades, Conflicte
from fauna.cua import Treballador
from fauna.filtres import Filtres, Regla, escriu
from fauna.identificador import Llistes
from fauna.importa import JaHiEs, importa
from fauna.passada import COLUMNES_FOTO
from fauna.so import CANT, Escolta, trossos
from fauna.usuaris import resum_sessio
from tests.test_so import gravacio

LLISTA = {"Egretta garzetta": {"recents": 500, "mesos": [9] * 12},
          "Pelophylax perezi": {"recents": 100, "mesos": [9] * 12, "grup": "amfibi"},
          "Lithobates catesbeianus": {"recents": 0, "mesos": [0] * 12, "grup": "amfibi"}}
VIGILATS = {"Threskiornis aethiopicus", "Lithobates catesbeianus"}
# Al Llobregat, l'ibis és habitual i el martinet no hi ha estat mai.
LLISTES = {"ebre": Llistes(LLISTA, VIGILATS, list(LLISTA), []),
           "llobregat": Llistes({"Threskiornis aethiopicus": {"recents": 400, "mesos": [9] * 12}}, set(), list(LLISTA), [])}
# Com era la base de dades abans de tenir càmeres.
ESQUEMA_1 = """
CREATE TABLE analisis (id INTEGER PRIMARY KEY AUTOINCREMENT, nom TEXT NOT NULL, creada TEXT NOT NULL, acabada TEXT,
    estat TEXT NOT NULL, fet INTEGER NOT NULL DEFAULT 0, total INTEGER NOT NULL DEFAULT 0, error TEXT, data TEXT,
    mes INTEGER, filtres_nom TEXT NOT NULL, filtres TEXT NOT NULL, models TEXT, carpeta TEXT UNIQUE);
CREATE TABLE fitxers (analisi INTEGER NOT NULL REFERENCES analisis(id) ON DELETE CASCADE, numero INTEGER NOT NULL,
    nom TEXT NOT NULL, rebut INTEGER NOT NULL DEFAULT 0, error TEXT, PRIMARY KEY (analisi, numero), UNIQUE (analisi, nom));
CREATE TABLE objectes (id INTEGER PRIMARY KEY AUTOINCREMENT, analisi INTEGER NOT NULL REFERENCES analisis(id),
    fitxer TEXT, tipus TEXT, confianca REAL, primer_segon REAL, resultat TEXT, retall TEXT, veredicte TEXT);
"""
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

    def confirma(self, retall):
        return True


class DetectorAnimalsFals:
    """L'ocell que també troba l'altre detector, un animal més i la persona."""

    def deteccions(self, imatge, llindar):
        w, h = imatge.size
        return [("animal", (w * 0.1, h * 0.1, w * 0.4, h * 0.42), 0.5), ("animal", (0, h * 0.7, w * 0.2, h * 0.9), 0.4),
                ("animal", (w * 0.6, 0, w * 0.9, h * 0.9), 0.6)]

    def natura(self, imatge):
        return self.deteccions(imatge, 0.3)


class IdentificadorFals:
    tots = [("Lithobates catesbeianus", 0.9), ("Pelophylax perezi", 0.05)]
    junts = IBIS[:]  # entre animals i plantes: el que fa servir la prova en viu

    def identifica(self, imatges, tots=False, plantes=False):
        return [self.junts if plantes else self.tots if tots else IBIS for _ in imatges]

    def identifica_i_vectors(self, imatges, **entre):
        return [(propostes, [1.0, 0.0]) for propostes in self.identifica(imatges, **entre)]


def analitzador_fals(detector):
    analitzador = object.__new__(Analitzador)
    analitzador.llistes = LLISTES
    analitzador.detector, analitzador.identificador = detector, IdentificadorFals()
    analitzador.detector_animals = DetectorAnimalsFals()
    analitzador.models = {"detector": "fals"}
    return analitzador


def foto(data=None, format="JPEG", mida=(200, 100)):
    imatge, sortida = Image.new("RGB", mida, (255, 255, 255)), io.BytesIO()
    exif = Image.Exif()
    if data:
        exif[0x0132] = data
    imatge.save(sortida, format, exif=exif)
    return sortida.getvalue()


def afegeix_so(video, desti):
    """Una còpia del vídeo amb 12 segons d'un to."""
    with av.open(str(video)) as entrada, av.open(str(desti), "w") as sortida:
        origen = entrada.streams.video[0]
        imatge, so = sortida.add_stream_from_template(origen), sortida.add_stream("aac", rate=32_000)
        for paquet in entrada.demux(origen):
            if paquet.dts is not None:
                paquet.stream = imatge
                sortida.mux(paquet)
        to = (np.sin(np.arange(12 * 32_000) / 10) * 0.3).astype(np.float32)[None]
        quadre = av.AudioFrame.from_ndarray(np.repeat(to, 2, 0), "fltp", "stereo")
        quadre.sample_rate = 32_000
        for paquet in (*so.encode(quadre), *so.encode(None)):
            sortida.mux(paquet)
    return desti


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
        app = api.crea_app(self.bd, self.treballador, LLISTES)
        client = TestClient(app, base_url="http://localhost")
        self.client = client.__enter__()
        self.entra(self.client)
        self.addCleanup(client.__exit__, None, None, None)
        self.addCleanup(self.detector.porta.set)

    def entra(self, client, nom="Prova"):
        """Obre una sessió sense passar per la contrasenya, que és lenta expressament."""
        if not self.bd.usuari(nom):
            self.bd.crea_usuari(nom, "scrypt$2$8$1$00$00")
        self.bd.obre_sessio(resum_sessio("sessio-de-prova"), self.bd.usuari(nom)["id"], 1)
        client.cookies.set(api.GALETA, "sessio-de-prova")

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

    def video(self, fotogrames):
        cami = self.arrel / "prova.mp4"
        sortida = cv2.VideoWriter(str(cami), cv2.VideoWriter_fourcc(*"mp4v"), 10, (200, 100))
        for _ in range(fotogrames):
            sortida.write(np.full((100, 200, 3), 255, np.uint8))
        sortida.release()
        return cami

    def test_un_ocell_vist_un_moment_no_avisa_i_va_a_la_cua(self):
        analisi = self.espera(self.nova({"v.mp4": self.video(6).read_bytes()}, data="2026-05-03"))
        self.assertEqual((analisi["estat"], analisi["avisos"], analisi["cua"]), ("feta", 0, 1), analisi)

    def test_el_que_de_prop_no_es_un_ocell_no_es_repassa(self):
        dubtos = [[("Egretta garzetta", 0.4), ("Ardea alba", 0.3)]]
        with mock.patch.object(IdentificadorFals, "identifica", lambda _, imatges, tots=False: dubtos * len(imatges)):
            for confirma, cua in ((True, 2), (False, 0)):
                with mock.patch.object(DetectorFals, "confirma", lambda _, retall: confirma):
                    analisi = self.espera(self.nova({"v.mp4": self.video(12).read_bytes(), "f.jpg": foto()}, data="2026-05-03"))
                self.assertEqual((analisi["estat"], analisi["avisos"], analisi["cua"]), ("feta", 0, cua), analisi)
        self.assertEqual({o["resultat"] for o in self.demana("GET", f"/api/objectes?analisi={analisi['id']}")["objectes"]
                          if o["tipus"] == "ocell"}, {"descartat"})
        # El que el sistema té clar no es torna a mirar.
        with mock.patch.object(DetectorFals, "confirma", lambda _, retall: False):
            self.assertEqual(self.espera(self.nova({"f.jpg": foto()}, data="2026-05-03"))["avisos"], 1)

    def test_un_ocell_dubtos_i_tapat_no_es_repassa(self):
        with (mock.patch.object(IdentificadorFals, "identifica", lambda _, imatges, tots=False: [[("Ardea alba", 0.3)]] * len(imatges)),
              mock.patch.object(DetectorFals, "deteccions", lambda _, imatge: [
                  ("ocell", (20, 10, 80, 40), 0.9), ("persona", (0, 0, 190, 90), 0.3)])):
            self.assertEqual(self.espera(self.nova({"f.jpg": foto()}, data="2026-05-03"))["cua"], 0)

    def test_un_video(self):
        cami = self.video(12)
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

    def alhora(self, id_analisi):
        return [o["alhora"] for o in self.demana("GET", f"/api/objectes?analisi={self.espera(id_analisi)['id']}")["objectes"] if o["tipus"] == "ocell"]

    def test_quants_n_hi_ha_junts(self):
        """RF-55: només compten els de la mateixa espècie, i si se n'està prou segur."""
        un, dos, tres = (5, 5, 45, 45), (60, 5, 100, 45), (120, 5, 160, 45)
        posa = lambda *trobats: mock.patch.object(DetectorFals, "deteccions", lambda _, imatge: [("ocell", c, s) for c, s in trobats])
        for trobats, junts in (([(un, 0.9)], [1]), ([(un, 0.9), (dos, 0.5)], [2, 2]), ([(un, 0.9), (dos, 0.5), (tres, 0.35)], [2] * 3),
                               ([(un, 0.35)], [None])):
            with posa(*trobats):
                self.assertEqual(self.alhora(self.nova({"f.jpg": foto()}, data="2026-05-03")), junts, trobats)
        with posa((un, 0.9), (dos, 0.9)):
            self.assertEqual(self.alhora(self.nova({"v.mp4": self.video(12).read_bytes()}, data="2026-05-03")), [2, 2])
            propostes = [IBIS, [("Egretta garzetta", 0.9)]]
            with mock.patch.object(IdentificadorFals, "identifica", lambda _, imatges, tots=False: propostes[:len(imatges)]):
                self.assertEqual(self.alhora(self.nova({"f.jpg": foto()}, data="2026-05-03")), [1, 1])
            with mock.patch.object(IdentificadorFals, "identifica", lambda _, imatges, tots=False: [[("Ardea alba", 0.3)]] * len(imatges)):
                self.assertEqual(self.alhora(self.nova({"f.jpg": foto()}, data="2026-05-03")), [None, None])
                self.assertEqual(self.alhora(self.nova({"v.mp4": self.video(12).read_bytes()}, data="2026-05-03")), [None, None])
        ibis, = (e for e in self.demana("GET", "/api/especies") if e["especie"] == IBIS[0][0])
        self.assertEqual(ibis["alhora"], 2)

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


class TestTotsElsAnimals(ProvaAPI):
    """RF-23."""

    def setUp(self):
        super().setUp()
        self.camera = self.demana("POST", "/api/cameres", 201, json={"nom": "Bassa", "filtres": {"mira": "animals"}})["id"]

    def test_una_foto(self):
        analisi = self.espera(self.nova({"a.jpg": foto("2026:05:03 07:45:00")}, camera=self.camera))
        objectes = self.demana("GET", f"/api/objectes?analisi={analisi['id']}&tipus=animal")["objectes"]
        # L'ocell només hi surt un cop, i la persona no s'identifica encara que no tingui regla.
        self.assertEqual((analisi["objectes"], [(o["proposada"], o["resultat"]) for o in objectes]),
                         (2, [("Lithobates catesbeianus", "vigilada")] * 2))
        self.assertEqual([e["especie"] for e in self.demana("GET", "/api/especies")], ["Lithobates catesbeianus"])
        cos = {"veredicte": "corregida", "especie": "Pelophylax perezi"}
        self.assertEqual(self.demana("PUT", f"/api/objectes/{objectes[0]['id']}/repas", json=cos)["resultat_repas"], "habitual")

    def test_els_dubtes_de_moltes_fotos_son_un_sol_cas(self):
        with mock.patch.object(IdentificadorFals, "tots", [("Pelophylax perezi", 0.3)]):
            analisi = self.espera(self.nova({f"{i}.jpg": foto() for i in range(4)}, camera=self.camera))
        self.assertEqual((analisi["cua"], analisi["per_repassar"]), (8, 1))

    def test_el_que_no_s_assembla_a_res_queda_apuntat_pero_no_es_repassa(self):
        with mock.patch.object(IdentificadorFals, "tots", [("Pelophylax perezi", 0.1)]):
            analisi = self.espera(self.nova({"a.jpg": foto()}, camera=self.camera))
        self.assertEqual((analisi["objectes"], analisi["per_repassar"]), (2, 0))
        self.assertEqual({o["resultat"] for o in self.demana("GET", "/api/objectes")["objectes"]}, {"descartat"})

    def test_un_video_no_s_accepta(self):
        una = self.nova({"a.jpg": foto()}, comenca=False, camera=self.camera)
        self.demana("PUT", f"/api/analisis/{una}/fitxers/v.mp4", 415, content=b"x")
        self.assertEqual(self.espera(una, "preparant")["fitxers_total"], 1)

    def test_la_foto_de_la_camera_serveix_per_a_les_dues_mirades(self):
        with mock.patch("fauna.animals.hi_es", return_value=True):
            self.demana("PUT", f"/api/cameres/{self.camera}/foto", 202, content=foto("2026:05:03 07:45:00"))
            for _ in range(500):
                if (camera := self.demana("GET", f"/api/cameres/{self.camera}"))["foto"]["estat"] != "pendent":
                    break
                time.sleep(0.01)
        self.assertIs(camera["foto"]["tots"], True)
        prova = self.demana("POST", f"/api/cameres/{self.camera}/prova", json={"mira": "ocells"})["objectes"]
        self.assertEqual(sorted((o["tipus"], o["abans"]["grup"], o["ara"]["grup"]) for o in prova), [
            ("animal", "avis", "descartat"), ("animal", "avis", "descartat"), ("animal", "descartat", "descartat"),
            ("ocell", "descartat", "avis"), ("persona", "descartat", "descartat")])
        self.assertIn("ja es compta com a persona", [o["abans"]["motiu"] for o in prova])


class TestSo(ProvaAPI):
    """RF-24. El model de so és fals: sent el que diu «canten» a cada tros de 3 segons."""

    def setUp(self):
        super().setUp()
        self.noms, self.canten, self.veus = [*LLISTA, "Threskiornis aethiopicus", "Ardea alba"], {}, [0] * 4

        def escolta(_, cami, avanca=lambda: None):
            notes = np.zeros((4, len(self.noms)))
            for especie, valors in self.canten.items():
                notes[:, self.noms.index(especie)] = valors
            avanca()
            return Escolta(self.noms, notes, np.array(self.veus))

        for canvi in (mock.patch.object(Analitzador, "escolta", escolta), mock.patch("fauna.so.hi_es", lambda: True)):
            canvi.start()
            self.addCleanup(canvi.stop)

    def objectes(self, analisi):
        return {o["proposada"]: o for o in self.demana("GET", f"/api/objectes?analisi={analisi['id']}")["objectes"]}

    def test_una_gravacio_de_punta_a_punta(self):
        self.canten = {"Lithobates catesbeianus": [0, 0.3, 0.9, 0.7], "Egretta garzetta": [0.8, 0, 0, 0],
                       "Ardea alba": [0, 0, 0, 0.95], "Pelophylax perezi": [0.4, 0, 0, 0]}
        analisi = self.espera(self.nova({"nit.WAV": gravacio(12)}, data="2026-05-03"))
        self.assertEqual((analisi["estat"], analisi["fet"], analisi["total"], analisi["avisos"], analisi["cua"], analisi["sons"],
                          analisi["videos"]), ("feta", 1, 1, 1, 2, 1, 0), analisi)
        objectes = self.objectes(analisi)
        self.assertEqual({nom: o["resultat"] for nom, o in objectes.items()},
                         {"Lithobates catesbeianus": "vigilada", "Egretta garzetta": "habitual",
                          "Ardea alba": "nomes_sentida", "Pelophylax perezi": "dubtosa"})
        granota = objectes["Lithobates catesbeianus"]
        self.assertEqual((granota["tipus"], granota["primer_segon"], granota["vots"], granota["te_retall"], granota["te_so"],
                          granota["ajuda"], granota["data"]), (CANT, 6, 3, True, True, None, "2026-05-03"))
        self.assertNotIn("so", granota)
        self.assertEqual(Image.open(io.BytesIO(self.demana("GET", f"/api/objectes/{granota['id']}/retall"))).size, (640, 480))
        resposta = self.client.get(f"/api/objectes/{granota['id']}/so", headers={"Range": "bytes=0-1"})  # així ho demana l'iPhone
        self.assertEqual((resposta.status_code, len(resposta.content)), (206, 2))
        cami = self.arrel / "tros.wav"
        cami.write_bytes(self.demana("GET", f"/api/objectes/{granota['id']}/so"))
        self.assertEqual(len(list(trossos(cami))), 1)
        self.demana("GET", f"/api/objectes/{objectes['Egretta garzetta']['id']}/so", 404)  # és habitual: no es desa
        self.assertEqual(self.entrades(), [])

        # Si una persona diu que sí que hi era, llavors sí que és inesperada. A «Espècies» hi consta que s'ha sentit.
        self.demana("PUT", "/api/repas", 204, json={"objectes": [objectes["Ardea alba"]["id"]], "veredicte": "confirmada"})
        self.assertEqual(self.objectes(analisi)["Ardea alba"]["resultat_repas"], "inesperada")
        vistes = {e["especie"]: (e["vegades"], e["sentides"]) for e in self.demana("GET", "/api/especies")}
        self.assertEqual(vistes, {"Lithobates catesbeianus": (1, 1), "Egretta garzetta": (1, 1), "Ardea alba": (1, 1)})
        self.assertEqual(len(self.demana("GET", f"/api/objectes?tipus={CANT}")["objectes"]), 4)

    def test_no_es_desa_cap_tros_amb_veus(self):
        self.canten, self.veus = {"Lithobates catesbeianus": [0.3, 0.1, 0.9, 0]}, [0, 0, 0.5, 0]
        granota = self.objectes(self.espera(self.nova({"a.mp3": gravacio(12)})))["Lithobates catesbeianus"]
        self.assertEqual((granota["resultat"], granota["primer_segon"], granota["te_so"]), ("vigilada", 0, True))
        self.veus = [0.5] * 4
        analisi = self.espera(self.nova({"a.wav": gravacio(12)}))
        granota = self.objectes(analisi)["Lithobates catesbeianus"]
        self.assertEqual((granota["resultat"], granota["primer_segon"], granota["te_so"], granota["te_retall"]),
                         ("vigilada", 6, False, False))
        self.assertEqual(list(self.arrel.glob(f"resultats/analisi_{analisi['id']:06d}/*/*")), [])

    def mira_video(self, propostes, so=True):
        cami = self.arrel / "v.mp4"
        sortida = cv2.VideoWriter(str(cami), cv2.VideoWriter_fourcc(*"mp4v"), 10, (200, 100))
        for _ in range(12):
            sortida.write(np.full((100, 200, 3), 255, np.uint8))
        sortida.release()
        if so:
            cami = afegeix_so(cami, self.arrel / "amb_so.mp4")
        with mock.patch.object(IdentificadorFals, "identifica", lambda _, imatges: [propostes for _ in imatges]):
            analisi = self.espera(self.nova({"v.mp4": cami.read_bytes()}, data="2026-05-03"))
        self.assertEqual(analisi["estat"], "feta", analisi)
        return self.demana("GET", f"/api/objectes?analisi={analisi['id']}")["objectes"]

    def test_el_cant_ajuda_un_ocell_dubtos(self):
        propostes = [("Egretta garzetta", 0.45), ("Ardea alba", 0.4)]
        self.canten = {"Ardea alba": [0.9, 0, 0, 0]}
        ocell, = self.mira_video(propostes)  # el cant no surt a part: és del mateix ocell que ja es veu
        self.assertEqual((ocell["tipus"], ocell["proposada"], ocell["resultat"], ocell["te_so"], ocell["ajuda"]),
                         ("ocell", "Ardea alba", "inesperada", True, {"abans": ["Egretta garzetta", 0.45], "sentides": [["Ardea alba", 0.9]]}))
        self.assertGreater(ocell["confianca"], 0.7)
        self.demana("GET", f"/api/objectes/{ocell['id']}/so")

        self.canten = {"Ardea alba": [0, 0, 0, 0.9]}  # molt després de veure'l
        ocell, cant = sorted(self.mira_video(propostes), key=lambda o: o["tipus"], reverse=True)
        self.assertEqual((ocell["proposada"], ocell["resultat"], ocell["te_so"], ocell["ajuda"]), ("Egretta garzetta", "dubtosa", False, None))
        self.assertEqual((cant["tipus"], cant["resultat"], cant["primer_segon"]), (CANT, "nomes_sentida", 9))

        ocell, = self.mira_video(propostes, so=False)
        self.assertEqual((ocell["resultat"], ocell["ajuda"]), ("dubtosa", None))

    def test_el_cant_no_canvia_un_ocell_segur(self):
        self.canten = {"Ardea alba": [0.9, 0, 0, 0]}
        cant, ocell = sorted(self.mira_video([("Egretta garzetta", 0.7), ("Ardea alba", 0.3)]), key=lambda o: o["tipus"])
        self.assertEqual((ocell["proposada"], ocell["resultat"], ocell["ajuda"]), ("Egretta garzetta", "habitual", None))
        self.assertEqual(cant["proposada"], "Ardea alba")

    def test_una_camera_que_no_escolta(self):
        camera = self.demana("POST", "/api/cameres", 201, json={"nom": "Muda", "filtres": {"so": False}})["id"]
        id_analisi = self.nova({}, comenca=False, camera=camera)
        self.demana("PUT", f"/api/analisis/{id_analisi}/fitxers/a.wav", 415, content=b"x")
        self.demana("PUT", f"/api/analisis/{id_analisi}/fitxers/a.exe", 415, content=b"x")
        self.demana("PUT", "/api/filtres/x", 422, json={"so": "sí"})
        animals = self.demana("POST", "/api/cameres", 201, json={"nom": "Tots", "filtres": {"mira": "animals"}})["id"]
        id_analisi = self.nova({}, comenca=False, camera=animals)
        self.demana("PUT", f"/api/analisis/{id_analisi}/fitxers/a.wav", 201, content=gravacio(3))

    def test_sense_el_model_ho_diu(self):
        with mock.patch("fauna.so.hi_es", lambda: False):
            analisi = self.espera(self.nova({"a.wav": gravacio(3), "b.jpg": foto()}))
        errors = {f["nom"]: f["error"] for f in analisi["fitxers"]}
        self.assertIn("README", errors["a.wav"])
        self.assertEqual((analisi["estat"], errors["b.jpg"]), ("feta", None))

    def test_una_gravacio_dolenta_no_atura_la_resta(self):
        analisi = self.espera(self.nova({"mal.mp3": b"hola", "b.jpg": foto()}))
        self.assertEqual((analisi["estat"], {f["nom"]: bool(f["error"]) for f in analisi["fitxers"]}),
                         ("feta", {"mal.mp3": True, "b.jpg": False}))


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
        self.demana("PUT", cami + "..%2F..%2Ffora.jpg", 405, content=b"x")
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

    def test_que_ha_encertat(self):
        """RF-11. Un avís calia si l'animal havia d'avisar, i «No ho sé» no compta."""
        res = dict(repassats=0, identificats=0, encerts=0, avisos=0, avisos_certs=0, de_la_cua=0)
        self.assertEqual(self.demana("GET", "/api/repas/encerts"), res)
        with mock.patch.object(IdentificadorFals, "identifica", lambda _, imatges, tots=False: [[("Egretta garzetta", 0.4)]] * len(imatges)):
            dubtosa = self.espera(self.nova({"c.jpg": foto("2026:05:03 07:45:00")}))["id"]
        de_la_cua, = self.demana("GET", f"/api/objectes?analisi={dubtosa}")["objectes"]
        for id_objecte, resposta in ((self.ids[0], {"veredicte": "confirmada"}), (self.ids[1], {"veredicte": "corregida", "especie": "Egretta garzetta"}),
                                     (de_la_cua["id"], {"veredicte": "corregida", "especie": "Threskiornis aethiopicus"})):
            self.demana("PUT", f"/api/objectes/{id_objecte}/repas", json=resposta)
        self.assertEqual(self.demana("GET", "/api/repas/encerts"),
                         dict(repassats=3, identificats=3, encerts=1, avisos=2, avisos_certs=1, de_la_cua=1))
        self.assertEqual(self.demana("GET", f"/api/repas/encerts?analisi={dubtosa}"), {**res, "repassats": 1, "identificats": 1, "de_la_cua": 1})
        self.assertEqual(self.demana("GET", "/api/repas/encerts?camera=1"), res)
        self.demana("PUT", f"/api/objectes/{self.ids[0]}/repas", json={"veredicte": "no_se"})
        self.demana("PUT", f"/api/objectes/{self.ids[1]}/repas", json={"veredicte": "no_ocell"})
        self.demana("DELETE", f"/api/objectes/{de_la_cua['id']}/repas", 204)
        self.assertEqual(self.demana("GET", "/api/repas/encerts"), {**res, "repassats": 2, "identificats": 1, "avisos": 1})

    def test_els_filtres_d_una_camera_per_als_scripts(self):
        seus = filtres.Filtres(confianca_minima=0.8, linia=[0, 0.5, 1, 0.5])
        self.bd.crea_camera("Llacuna nord", seus)
        self.assertEqual(self.bd.filtres_de("Llacuna nord"), seus)
        with self.assertRaises(LookupError):
            self.bd.filtres_de("Una altra")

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
            {"especie": "Threskiornis aethiopicus", "vegades": 2, "sentides": 0, "confirmades": 0, "avisen": 2, "objecte": self.ids[0], "lloc": "ebre",
             "primera": "2025-05-03", "ultima": "2026-05-03", "alhora": 1}])
        for dates, vegades in (("des_de=2026-01-01", 1), ("fins_a=2025-05-03", 1), ("des_de=2027-01-01", 0)):
            self.assertEqual(sum(e["vegades"] for e in self.demana("GET", f"/api/especies?{dates}")), vegades, dates)
        self.demana("PUT", f"/api/objectes/{self.ids[0]}/repas", json={"veredicte": "no_ocell"})
        self.demana("PUT", f"/api/objectes/{self.ids[1]}/repas", json={"veredicte": "corregida", "especie": "gos"})
        self.assertEqual(self.demana("GET", "/api/especies"), [])


class TestElimina(ProvaAPI):
    """El que l'usuari no vol (RF-43)."""

    def fitxers(self):
        return {f.name for f in self.arrel.glob("resultats/analisi_*/*/*.jpg")}

    def test_uns_quants_objectes(self):
        una = self.espera(self.nova({"a.jpg": foto("2026:05:03 07:45:00"), "b.jpg": foto("2025:05:03 07:45:00")}))["id"]
        vistos = self.demana("GET", "/api/objectes?especie=Threskiornis aethiopicus&vistes=true")["objectes"]
        self.assertEqual((len(vistos), len(self.fitxers())), (2, 2))
        for _ in range(2):  # el segon cop ja no hi és, i no passa res
            self.demana("POST", "/api/objectes/elimina", 204, json={"objectes": [vistos[0]["id"], 999]})
        self.demana("GET", f"/api/objectes/{vistos[0]['id']}", 404)
        self.demana("GET", f"/api/objectes/{vistos[1]['id']}/retall")
        self.assertEqual((len(self.fitxers()), self.demana("GET", "/api/especies")[0]["vegades"]), (1, 1))
        self.demana("POST", "/api/objectes/elimina", 204, json={"objectes": [vistos[1]["id"]]})
        self.assertEqual((self.fitxers(), self.demana("GET", "/api/especies")), (set(), []))
        analisi = self.demana("GET", f"/api/analisis/{una}")
        self.assertEqual((analisi["estat"], analisi["objectes"], analisi["avisos"], analisi["per_repassar"]), ("feta", 0, 0, 0))
        self.demana("POST", "/api/objectes/elimina", 422, json={"objectes": []})

    def test_vistes_son_els_que_compten(self):
        self.espera(self.nova({"a.jpg": foto("2026:05:03 07:45:00"), "b.jpg": foto("2025:05:03 07:45:00")}))
        cami = "/api/objectes?especie=Threskiornis aethiopicus&vistes=true"
        primer = self.demana("GET", cami)["objectes"][0]["id"]
        self.demana("PUT", f"/api/objectes/{primer}/repas", json={"veredicte": "no_ocell"})
        self.assertEqual((self.demana("GET", cami)["total"], self.demana("GET", "/api/especies")[0]["vegades"]), (1, 1))

    def test_una_analisi_sencera(self):
        una, altra = (self.espera(self.nova({"a.jpg": foto()}))["id"] for _ in range(2))
        self.demana("DELETE", f"/api/analisis/{una}", 204)
        self.demana("DELETE", f"/api/analisis/{una}", 404)
        self.assertEqual([a["id"] for a in self.demana("GET", "/api/analisis")["analisis"]], [altra])
        self.assertEqual({o["analisi"] for o in self.demana("GET", "/api/objectes")["objectes"]}, {altra})
        self.assertEqual([f.name for f in self.arrel.glob("resultats/analisi_*")], [f"analisi_{altra:06d}"])

    def test_la_que_s_esta_fent_s_ha_de_cancellar_abans(self):
        self.detector.porta.clear()
        una = self.nova({"a.jpg": foto(), "b.jpg": foto()})
        self.assertTrue(self.detector.ha_entrat.wait(10))
        self.demana("DELETE", f"/api/analisis/{una}", 409)
        self.demana("POST", f"/api/analisis/{una}/cancella")
        self.demana("DELETE", f"/api/analisis/{una}", 204)  # encara hi ha qui la fa
        self.detector.porta.set()
        self.assertEqual(self.espera(self.nova({"a.jpg": foto()}))["estat"], "feta")
        self.assertEqual(len(list(self.arrel.glob("resultats/analisi_*"))), 1)

    def test_els_fitxers_dels_scripts_no_es_toquen(self):
        una = self.espera(self.nova({"a.jpg": foto()}))["id"]
        with self.bd._obre() as con:  # com si l'hagués fet un script
            con.execute("UPDATE analisis SET carpeta = 'video_script' WHERE id = ?", (una,))
        (self.arrel / "resultats" / f"analisi_{una:06d}").rename(self.arrel / "resultats" / "video_script")
        abans = sorted(self.arrel.glob("resultats/video_script/**/*"))
        self.demana("POST", "/api/objectes/elimina", 204, json={"objectes": [o["id"] for o in self.demana("GET", "/api/objectes")["objectes"]]})
        self.demana("DELETE", f"/api/analisis/{una}", 204)
        self.assertEqual(sorted(self.arrel.glob("resultats/video_script/**/*")), abans)


class TestGrups(ProvaAPI):
    """RF-22: els dubtosos que surten alhora es repassen com un sol cas."""

    def desa(self, *objectes, video="v.mp4", camera=None):
        """Una anàlisi ja feta. objectes: (segon, espècie, confiança, resultat). Retorna els ids."""
        una = self.bd.crea("prova", "general", filtres.Filtres(), mes=5, camera=camera)
        self.bd.fitxer_rebut(una, self.bd.afegeix_fitxer(una, video))
        self.bd.encua(una)
        self.assertEqual(self.bd.seguent(), una)
        self.bd.acaba(una, [{
            "video": video, "numero": i, "objecte": "ocell", "mes": 5, "proposada": especie, "confianca": confianca,
            "resultat": resultat, "primer_segon": segon, "retall": f"cua/{i}.jpg"}
            for i, (segon, especie, confianca, resultat) in enumerate(objectes)], {}, {}, f"prova{una}")
        return [o["id"] for o in sorted(self.demana("GET", f"/api/objectes?analisi={una}&limit=200")["objectes"],
                                        key=lambda o: o["numero"])]

    def casos(self, **on):
        repas = self.demana("GET", "/api/repas", params=on)
        self.assertEqual(repas["total"], len(repas["casos"]))
        self.assertEqual(repas["objectes"], sum(map(len, repas["casos"])))
        return [[o["id"] for o in cas] for cas in repas["casos"]]

    def test_quins_s_ajunten(self):
        ids = self.desa(*[(1 + i, "Bubo bubo", 0.1 + i / 100, "dubtosa") for i in range(5)],
                        (2, "Threskiornis aethiopicus", 0.9, "vigilada"),
                        (3, "Threskiornis aethiopicus", 0.8, "dubtosa"),  # segura, però vista un moment
                        (45, "Bubo bubo", 0.3, "dubtosa"))
        self.assertEqual(self.casos(), [[ids[5]], [ids[6]], [ids[7]], ids[4::-1]])
        self.assertEqual(self.demana("GET", "/api/repas?limit=0"), {"total": 4, "objectes": 8, "casos": []})
        self.assertEqual(self.demana("GET", "/api/analisis")["analisis"][0]["per_repassar"], 4)

    def test_quatre_van_sols_i_dos_videos_no_es_barregen(self):
        quatre = [(1, "Bubo bubo", 0.1, "dubtosa")] * 4
        self.desa(*quatre)
        self.desa(*quatre, video="w.mp4")
        self.assertEqual([len(c) for c in self.casos()], [1] * 8)

    def test_una_foto_tambe_i_nomes_la_seva_camera(self):
        camera = self.demana("POST", "/api/cameres", 201, json={"nom": "Llacuna"})["id"]
        ids = self.desa(*[(None, "Bubo bubo", 0.1, "dubtosa")] * 6, video="a.jpg", camera=camera)
        self.desa((1, "Bubo bubo", 0.1, "dubtosa"))
        self.assertEqual(self.casos(camera=camera), [ids])
        self.assertEqual(self.demana("GET", f"/api/cameres/{camera}")["per_repassar"], 1)

    def test_una_resposta_per_a_tots_menys_un(self):
        ids = self.desa(*[(1, "Bubo bubo", 0.1, "dubtosa")] * 5, (1, "Egretta garzetta", 0.2, "dubtosa"))
        fora, resta = ids[:1], ids[1:]
        self.demana("PUT", "/api/repas", 204,
                    json={"objectes": resta, "veredicte": "corregida", "especie": "Egretta garzetta"})
        self.assertEqual(self.casos(), [fora])
        fets = {o["id"]: o for o in self.demana("GET", "/api/objectes?repassat=true")["objectes"]}
        self.assertEqual([fets[i]["veredicte"] for i in resta], ["corregida"] * 4 + ["confirmada"])
        self.assertEqual({o["resultat_repas"] for o in fets.values()}, {"habitual"})
        self.demana("PUT", "/api/repas", 204, json={"objectes": resta, "veredicte": None})
        self.assertEqual(self.casos(), [[ids[5], *ids[:5]]])

    def test_els_que_es_treuen_ja_no_fan_grup(self):
        ids = self.desa(*[(1, "Bubo bubo", 0.1, "dubtosa")] * 7)
        self.demana("PUT", "/api/repas", 204, json={"objectes": ids[2:], "veredicte": "no_se"})
        self.assertEqual(self.casos(), [[ids[0]], [ids[1]]])

    def test_tot_o_res(self):
        ids = self.desa(*[(1, "Bubo bubo", 0.1, "dubtosa")] * 5)
        for codi, dades in ((404, {"objectes": [*ids, 999], "veredicte": "no_se"}), (422, {"objectes": [], "veredicte": "no_se"}),
                            (422, {"objectes": ids}), (404, {"objectes": [*ids, 999], "veredicte": None}),
                            (422, {"objectes": ids, "veredicte": "corregida", "especie": "=1+1"})):
            with self.subTest(dades=dades):
                self.demana("PUT", "/api/repas", codi, json=dades)
        self.assertEqual(self.casos(), [ids])


class TestCameres(ProvaAPI):
    PERSONA = {"persona": {"accio": "registra"}}

    def camera(self, nom="Llacuna", **filtres):
        return self.demana("POST", "/api/cameres", 201, json={"nom": nom, "filtres": filtres})["id"]

    def puja_foto(self, id_camera, cos, codi=202):
        self.demana("PUT", f"/api/cameres/{id_camera}/foto", codi, content=cos)

    def espera_foto(self, id_camera):
        for _ in range(500):
            foto = self.demana("GET", f"/api/cameres/{id_camera}")["foto"]
            if foto["estat"] != "pendent":
                return foto
            time.sleep(0.01)
        self.fail("la foto no acaba")

    def test_crear_canviar_i_esborrar(self):
        una = self.camera(" Llacuna ")
        self.assertEqual([(c["nom"], c["foto"]["estat"], c["avisos"]) for c in self.demana("GET", "/api/cameres")],
                         [("Llacuna", "cap", 0)])
        self.demana("POST", "/api/cameres", 409, json={"nom": "Llacuna"})
        for dades in ({}, {"nom": "  "}, {"nom": "x", "filtres": {"inventat": 1}}):
            self.demana("POST", "/api/cameres", 422, json=dades)
        zona = {"zones": {"Vora l'illa": [[0, 0], [1, 0], [1, 1]]}}
        feta = self.demana("PATCH", f"/api/cameres/{una}", json={"filtres": zona})
        self.assertEqual((feta["nom"], feta["filtres"]["zones"]), ("Llacuna", zona["zones"]))
        self.demana("PATCH", f"/api/cameres/{una}", 422, json={"filtres": {"zones": {"a/b": zona["zones"]["Vora l'illa"]}}})
        self.demana("PATCH", f"/api/cameres/{self.camera('Badia')}", 409, json={"nom": "Llacuna"})
        self.demana("DELETE", f"/api/cameres/{una}", 204)
        for metode, cami in (("GET", ""), ("DELETE", ""), ("PATCH", ""), ("GET", "/foto"), ("PUT", "/foto"), ("POST", "/prova")):
            self.demana(metode, f"/api/cameres/{una}{cami}", 404, **({} if metode in ("GET", "DELETE") else {"json": {}}))

    def test_la_foto_es_tapa_i_serveix_per_provar(self):
        una = self.camera(objectes=self.PERSONA)
        self.demana("GET", f"/api/cameres/{una}/foto", 404)
        self.demana("POST", f"/api/cameres/{una}/prova", 409, json={})
        self.puja_foto(una, foto("2026:05:03 07:45:00"))
        estat = self.espera_foto(una)
        self.assertEqual((estat["estat"], estat["mida"], estat["mes"], estat["hora"]), ("feta", [200, 100], 5, 7))
        imatge = Image.open(io.BytesIO(self.demana("GET", f"/api/cameres/{una}/foto")))
        self.assertLess(abs(imatge.getpixel((150, 45))[0] - 128), 8)  # persona tapada
        self.assertGreater(imatge.getpixel((40, 25))[0], 240)
        self.assertFalse(imatge.getexif())
        self.assertEqual(self.entrades(), [])  # RF-16
        self.assertEqual(self.detector.llindar, 0.2)  # el d'abans

        fora = {"objectes": {"ocell": {"accio": "identifica", "zones_fora": ["aigua"]}},
                "zones": {"aigua": [[0, 0], [0.5, 0], [0.5, 0.5], [0, 0.5]]}}
        objectes = {o["tipus"]: o for o in self.demana("POST", f"/api/cameres/{una}/prova", json=fora)["objectes"]}
        ocell = objectes["ocell"]
        self.assertEqual((ocell["especie"], ocell["abans"]["grup"], ocell["ara"]["grup"], ocell["ara"]["motiu"]),
                         ("Threskiornis aethiopicus", "avis", "descartat", "dins de «aigua», que no es mira"))
        self.assertEqual([round(v, 3) for v in ocell["caixa"]], [0.1, 0.1, 0.4, 0.4])
        self.assertEqual(objectes["persona"]["abans"]["grup"], "registrat")
        self.assertEqual(self.demana("GET", f"/api/cameres/{una}")["filtres"]["zones"], {})  # provar no desa

    def test_una_foto_dolenta_no_treu_la_bona(self):
        una = self.camera()
        self.puja_foto(una, foto())
        bona = self.espera_foto(una)["versio"]
        self.puja_foto(una, b"hola")
        estat = self.espera_foto(una)
        self.assertEqual((estat["estat"], estat["error"], estat["versio"]), ("fallada", "no es pot obrir la foto", bona))
        self.demana("GET", f"/api/cameres/{una}/foto")
        self.puja_foto(una, b"", 422)
        with mock.patch.object(api, "MIDA_FOTO", 3):
            self.puja_foto(una, foto(), 413)
        self.assertEqual(self.entrades(), [])
        self.puja_foto(una, foto())
        self.espera_foto(una)
        self.assertEqual(len(list(self.arrel.glob("resultats/cameres/*/*"))), 1)

    def test_la_foto_no_espera_que_acabi_l_analisi(self):
        una = self.camera()
        self.detector.porta.clear()
        analisi = self.nova({f"{i}.jpg": foto() for i in range(3)})
        self.assertTrue(self.detector.ha_entrat.wait(5))
        fets, original = [], self.treballador._mira_foto_camera

        def apunta(*arguments):
            fets.append(self.bd.analisi(analisi)["estat"])
            original(*arguments)

        with mock.patch.object(self.treballador, "_mira_foto_camera", apunta):
            self.puja_foto(una, foto())
            self.detector.porta.set()
            self.assertEqual(self.espera_foto(una)["estat"], "feta")
        self.assertEqual(fets, ["en_marxa"])
        self.assertEqual(self.espera(analisi)["estat"], "feta")

    def test_una_analisi_amb_els_filtres_de_la_camera(self):
        una = self.camera(objectes=self.PERSONA)
        analisi = self.espera(self.nova({"a.jpg": foto()}, camera=una))
        self.assertEqual((analisi["objectes"], analisi["camera_nom"], analisi["filtres_nom"], analisi["fitxers_total"],
                          analisi["videos"]), (2, "Llacuna", "Llacuna", 1, 0))
        self.assertEqual(self.demana("GET", f"/api/objectes?camera={una}&grup=avis")["objectes"][0]["camera_nom"], "Llacuna")
        self.assertEqual(self.demana("GET", "/api/objectes?camera=99")["total"], 0)
        camera = self.demana("GET", f"/api/cameres/{una}")
        self.assertEqual((camera["avisos"], camera["ultima"]["id"]), (1, analisi["id"]))
        self.demana("POST", "/api/analisis", 404, json={"nom": "a", "camera": 99})
        self.demana("DELETE", f"/api/cameres/{una}", 204)
        despres = self.demana("GET", f"/api/analisis/{analisi['id']}")
        self.assertEqual((despres["camera"], despres["objectes"], despres["filtres_nom"]), (None, 2, "Llacuna"))

    def test_en_tancar_a_mitges(self):
        una = self.camera()
        self.treballador.atura()
        self.puja_foto(una, foto())
        self.assertEqual(len(self.entrades()), 1)
        self.treballador.fotos = SimpleQueue()  # en tornar a engegar el programa no hi és
        self.treballador.engega()
        self.assertEqual(self.espera_foto(una)["estat"], "fallada")
        self.assertEqual(self.entrades(), [])


class TestPantalles(ProvaAPI):
    def test_les_pantalles_i_el_que_no_hi_es(self):
        self.demana("GET", "/cameres", 404)  # encara no estan construïdes
        web = self.arrel / "dist"
        (web / "assets").mkdir(parents=True)
        (web / "index.html").write_text("inici", encoding="utf-8")
        (web / "assets" / "a.js").write_text("codi", encoding="utf-8")
        (self.arrel / "secret.txt").write_text("secret", encoding="utf-8")
        app = api.crea_app(self.bd, self.treballador, LLISTES, web=web)
        client = TestClient(app, base_url="http://localhost")
        for cami, text in (("/", "inici"), ("/cameres/3", "inici"), ("/assets/a.js", "codi"),
                           ("/..%2Fsecret.txt", "inici"), ("/%2e%2e/secret.txt", "inici")):
            self.assertEqual(client.get(cami).text, text, cami)
        self.assertEqual(client.get("/api/no-hi-es").status_code, 404)
        self.assertEqual(client.get("/api/cameres").status_code, 401)  # les pantalles s'obren; les dades, no

    def test_el_que_ja_es_te_no_es_torna_a_enviar(self):
        web = self.arrel / "web"
        (web / "assets").mkdir(parents=True)
        (web / "index.html").write_text("inici", encoding="utf-8")
        (web / "assets" / "a.js").write_text("codi" * 500, encoding="utf-8")
        (web / "avisos.js").write_text("avisos", encoding="utf-8")
        client = TestClient(api.crea_app(self.bd, self.treballador, LLISTES, web=web), base_url="http://localhost")
        client.cookies.set(api.GALETA, "sessio-de-prova")
        for cami, cau in (("/api/cataleg", "private, no-cache"), ("/assets/a.js", "public, max-age=31536000, immutable"), ("/avisos.js", "no-cache")):
            pla = client.get(cami, headers={"Accept-Encoding": "identity"})
            comprimit = client.get(cami, headers={"Accept-Encoding": "gzip"})
            self.assertEqual((pla.headers.get("content-encoding"), comprimit.headers["content-encoding"]), (None, "gzip"), cami)
            self.assertEqual((pla.content, pla.headers["cache-control"]), (comprimit.content, cau))
            altre = client.get(cami, headers={"If-None-Match": pla.headers["etag"]})
            self.assertEqual((altre.status_code, altre.content), (304, b""), cami)
        (web / "avisos.js").write_text("uns altres avisos", encoding="utf-8")
        self.assertEqual(client.get("/avisos.js").text, "uns altres avisos")
        client.cookies.clear()  # tenir-ne la marca no estalvia haver d'entrar
        marca = self.client.get("/api/cataleg").headers["etag"]
        self.assertEqual(client.get("/api/cataleg", headers={"If-None-Match": marca}).status_code, 401)

    def test_el_cataleg_porta_noms_i_mesos(self):
        app = api.crea_app(self.bd, self.treballador, {"ebre": Llistes(LLISTA, VIGILATS, ["Egretta garzetta", "Threskiornis aethiopicus"], ["Pelophylax perezi"]),
                                                          "llobregat": LLISTES["llobregat"]}, {"Egretta garzetta": "Martinet blanc"}, {"Egretta garzetta": {"origen": "autòctona", "presencia": "tot l'any", "social": "", "cria": ""}})
        client = TestClient(app, base_url="http://localhost")
        client.cookies.set(api.GALETA, "sessio-de-prova")
        especies = client.get("/api/cataleg").json()["especies"]
        self.assertEqual([(e["nom"], e["grup"], *((d["vigilada"], d["recents"], sum(d["mesos"])) for d in e["llocs"].values()))
                          for e in especies],
                         [("Martinet blanc", "ocell", (False, 500, 108), (False, 0, 0)), ("", "ocell", (True, 0, 0), (False, 400, 108)),
                          ("", "amfibi", (False, 100, 108), (False, 0, 0))])
        self.assertEqual([(e["origen"], e["presencia"], e["social"], e["cria"]) for e in especies[:2]],
                         [("autòctona", "tot l'any", "", ""), ("", "", "", "")])


DIES = {None: "2026-05-01", "ebre": "2026-05-02", "llobregat": "2026-05-03"}


class TestLlocs(ProvaAPI):
    """La mateixa foto, un ibis sagrat, amb una càmera a cada delta (RF-33)."""

    def test_les_vistes_diuen_l_ultim_lloc(self):
        for lloc in ("llobregat", "ebre"):  # la del Llobregat s'analitza abans, però és de després
            self.analitza(lloc)
        self.assertEqual([(e["especie"], e["ultima"], e["lloc"]) for e in self.demana("GET", "/api/especies")],
                         [("Threskiornis aethiopicus", DIES["llobregat"], "llobregat")])

    def analitza(self, lloc):
        dades = {"filtres": {} if lloc is None else {"lloc": lloc}}
        camera = self.demana("POST", "/api/cameres", 201, json={"nom": f"Càmera {lloc}", **dades})["id"]
        una = self.demana("POST", "/api/analisis", 201, json={"nom": "a", "camera": camera, "data": DIES[lloc]})["id"]
        self.demana("PUT", f"/api/analisis/{una}/fitxers/a.jpg", 201, content=foto())
        self.demana("POST", f"/api/analisis/{una}/comenca")
        self.espera(una)
        return self.demana("GET", f"/api/objectes?analisi={una}")["objectes"]

    def test_cada_camera_es_compara_amb_el_seu_lloc(self):
        for lloc, resultat in ((None, "vigilada"), ("ebre", "vigilada"), ("llobregat", "habitual")):
            with self.subTest(lloc=lloc):
                ocells = [o for o in self.analitza(lloc) if o["tipus"] == "ocell"]
                self.assertEqual({(o["resultat"], o["lloc"]) for o in ocells}, {(resultat, lloc or "ebre")})
        self.demana("POST", "/api/cameres", 422, json={"nom": "b", "filtres": {"lloc": "lluna"}})

    def test_el_repas_i_la_prova_en_viu_tambe(self):
        canvi = mock.patch.object(IdentificadorFals, "identifica", lambda _, imatges, tots=False: [[("Threskiornis aethiopicus", 0.3)] for _ in imatges])
        for lloc, resultat, grup in (("ebre", "vigilada", "avis"), ("llobregat", "habitual", "habitual")):
            with self.subTest(lloc=lloc):
                with canvi:  # dubtós: va a la cua i el repassa una persona
                    cas = next(o for o in self.analitza(lloc) if o["resultat"] == "dubtosa")
                self.demana("PUT", f"/api/objectes/{cas['id']}/repas", json={"veredicte": "confirmada"})
                self.assertEqual(self.demana("GET", f"/api/objectes/{cas['id']}")["resultat_repas"], resultat)
                with mock.patch.object(DetectorFals, "numeros", lambda _, imatges, llindar: [[(16, (0, 0, 90, 90), 0.9)]], create=True):
                    vist = self.demana("POST", f"/api/viu?camera={cas['camera']}", content=foto())["objectes"][0]
                self.assertEqual((vist["regla"]["grup"], vist["vigilada"]), (grup, lloc == "ebre"))


class TestEscoltaEnViu(ProvaAPI):
    """RF-48"""

    def setUp(self):
        super().setUp()
        for canvi in (mock.patch.object(so, "hi_es", lambda: True), mock.patch.object(Analitzador, "escolta_en_viu", self.escolta)):
            canvi.start()
            self.addCleanup(canvi.stop)

    def escolta(self, tros):
        self.assertEqual(len(tros), 5 * so.MOSTRES)
        return [{"Threskiornis aethiopicus": 0.9, "Egretta garzetta": 0.3}, {}, {"Egretta garzetta": 0.6}]

    def test_diu_que_se_sent_i_no_desa_res(self):
        abans = {f for f in self.arrel.rglob("*") if f.is_file()}
        resposta = self.demana("POST", "/api/viu/so", content=gravacio(5, mostres=so.MOSTRES, canals=1))
        self.assertEqual(resposta, {"trossos": [[["Threskiornis aethiopicus", 0.9], ["Egretta garzetta", 0.3]], [], [["Egretta garzetta", 0.6]]],
                                    "vigilades": ["Threskiornis aethiopicus"]})
        self.assertEqual({f for f in self.arrel.rglob("*") if f.is_file()}, abans)

    def test_el_que_no_val(self):
        self.demana("POST", "/api/viu/so", 422, content=b"hola")
        self.demana("POST", "/api/viu/so", 413, content=b"x" * (api.MIDA_SO_VIU + 1))
        with mock.patch.object(so, "hi_es", lambda: False):
            self.demana("POST", "/api/viu/so", 409, content=b"hola")
        self.client.cookies.clear()
        self.demana("POST", "/api/viu/so", 401, content=b"hola")

    def test_el_navegador_deixa_fer_servir_el_microfon_nomes_aqui(self):
        self.assertIn("microphone=(self)", self.client.get("/api/sessio").headers["Permissions-Policy"])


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

    def test_actualitza_la_versio_1(self):
        cami = self.arrel / "vella.db"
        with sqlite3.connect(cami) as con:
            con.executescript(ESQUEMA_1 + "INSERT INTO analisis (nom, creada, estat, filtres_nom, filtres) "
                                          "VALUES ('vella', '', 'feta', 'general', '{}'); PRAGMA user_version = 1;")
        con.close()
        bd = BaseDades(cami)
        self.assertEqual((bd.analisi(1)["nom"], bd.analisi(1)["camera"], bd.cameres()), ("vella", None, []))
        self.assertTrue(cami.with_name("vella.db.versio1").exists())
        with bd._obre() as con:
            self.assertIn("so", [c["name"] for c in con.execute("PRAGMA table_info(objectes)")])
        BaseDades(cami)  # el segon cop ja no hi ha res a fer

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
