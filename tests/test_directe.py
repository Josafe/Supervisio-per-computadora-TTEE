import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import av
import cv2
import numpy as np

from fauna import directe, so
from fauna.basedades import BaseDades, amaga
from fauna.filtres import Filtres
from scripts.camera_simulada import CameraSimulada
from tests.test_api import DetectorFals, ProvaAPI, afegeix_so


class TestAdreces(unittest.TestCase):
    def test_nomes_adreces_de_cameres(self):
        self.assertEqual(directe.valida(" rtsp://u:p@10.0.0.5:554/h264?canal=1 "), "rtsp://u:p@10.0.0.5:554/h264?canal=1")
        for dolenta in ("", "camera", "C:/secret.mp4", "file:///C:/secret.mp4", "concat:a|b", "rtsp://", "rtsp://a b/", "rtsp://a:port/",
                        "rtsp://a/\nb", "rtsp://***@10.0.0.5/…"):
            with self.assertRaises(ValueError, msg=dolenta):
                directe.valida(dolenta)

    def test_amaga_la_contrasenya(self):
        for sencera, es_veu in (("rtsp://u:clau@10.0.0.5:554/h264?clau=1", "rtsp://***@10.0.0.5:554/…"),
                                ("http://10.0.0.5/user=u_password=clau", "http://10.0.0.5/…"), ("rtsp://10.0.0.5", "rtsp://10.0.0.5"),
                                ("rtsp://u:cl@u@10.0.0.5/", "rtsp://***@10.0.0.5"), (None, None)):
            self.assertEqual(amaga(sencera), es_veu)


class TestDirecte(ProvaAPI):
    def setUp(self):
        for que, valor in ((directe, {"SEGONS_TROS": 1, "ESPERA_MAXIMA": 1}),):
            canvi = mock.patch.multiple(que, **valor)
            canvi.start()
            self.addCleanup(canvi.stop)
        canvi = mock.patch.object(so, "hi_es", lambda: False)
        canvi.start()
        self.addCleanup(canvi.stop)
        super().setUp()
        self.video = self.arrel / "original.mp4"
        sortida = cv2.VideoWriter(str(self.video), cv2.VideoWriter_fourcc(*"mp4v"), 10, (320, 240))
        for i in range(30):
            sortida.write(np.full((240, 320, 3), 8 * i, np.uint8))
        sortida.release()

    def simula(self, **opcions):
        simulada = CameraSimulada(self.video, **{"velocitat": 5, **opcions})
        self.addCleanup(lambda: simulada.tallada or simulada.tanca())
        return simulada

    def camera(self, simulada=None, **filtres):
        una = self.demana("POST", "/api/cameres", 201, json={"nom": "Llacuna", "filtres": filtres})["id"]
        if simulada:
            self.connecta(una, simulada.adreca)
        return una

    def connecta(self, una, font=None, codi=200):
        return self.demana("PATCH", f"/api/cameres/{una}", codi, json={"directe": True, **({"font": font} if font else {})})

    def fins(self, que, segons=20):
        fi = time.monotonic() + segons
        while time.monotonic() < fi:
            if resultat := que():
                return resultat
            time.sleep(0.05)
        self.fail("no ha passat a temps")

    def connexio(self, una):
        return self.demana("GET", f"/api/cameres/{una}")["connexio"]

    def analisis(self):
        return self.demana("GET", "/api/analisis?directe=true")["analisis"]

    def test_una_camera_en_directe_s_analitza_sola(self):
        una = self.camera(self.simula(clau="usuari:secreta"))
        feta = self.fins(lambda: next((a for a in self.analisis() if a["estat"] == "feta"), None))
        self.assertEqual((feta["camera_nom"], feta["avisos"], feta["directe"], feta["data"]),
                         ("Llacuna", 1, True, str(datetime.now().astimezone().date())))
        self.assertEqual(self.demana("GET", "/api/analisis")["total"], 0)  # no es barregen amb les pujades
        self.assertTrue(self.demana("GET", f"/api/analisis/{feta['id']}")["fitxers"][0]["te_video"])
        self.demana("GET", f"/api/analisis/{feta['id']}/videos/1")
        connexio = self.connexio(una)
        self.assertEqual((connexio["estat"], connexio["error"]), ("connectada", None))
        self.assertGreaterEqual(connexio["segons"], connexio["mirats"])
        self.assertGreater(connexio["mirats"], 0.5)
        self.fins(lambda: self.demana("GET", f"/api/cameres/{una}")["foto"]["estat"] == "feta")  # la foto del lloc surt sola
        self.assertEqual(self.demana("GET", f"/api/cameres/{una}")["foto"]["mes"], datetime.now().month)
        for cami in ("/api/cameres", f"/api/cameres/{una}"):
            self.assertNotIn("secreta", str(self.demana("GET", cami)))

        self.demana("PATCH", f"/api/cameres/{una}", json={"directe": False})
        self.assertIsNone(self.connexio(una))
        self.fins(lambda: not self.entrades())  # RF-16

    def test_la_foto_es_pot_renovar(self):
        una = self.camera()
        self.demana("POST", f"/api/cameres/{una}/foto/directe", 409)
        self.demana("POST", "/api/cameres/99/foto/directe", 404)
        self.connecta(una, self.simula().adreca)

        def versio():
            return self.demana("GET", f"/api/cameres/{una}")["foto"]["versio"]

        primera = self.fins(versio)
        self.demana("POST", f"/api/cameres/{una}/foto/directe", 204)
        segona = self.fins(lambda: versio() != primera and versio())
        self.fins(lambda: self.connexio(una)["mirats"] > 4)
        self.assertEqual(versio(), segona)  # només un cop

    def test_un_ocell_que_es_queda_surt_un_sol_cop(self):
        una = self.camera(self.simula())
        self.fins(lambda: self.connexio(una)["mirats"] > 5)
        self.demana("PATCH", f"/api/cameres/{una}", json={"directe": False})
        self.fins(lambda: [a["estat"] for a in self.analisis()] == ["feta"])
        objecte, = self.demana("GET", "/api/objectes")["objectes"]
        self.assertGreaterEqual(objecte["repeticions"], 2)
        self.assertEqual(len(list(self.arrel.glob("resultats/analisi_*"))), 1)

    def test_les_imatges_repetides_no_es_queden(self):
        una = self.camera(self.simula())
        with mock.patch.object(DetectorFals, "deteccions", lambda _, imatge: [("ocell", (30, 30, 120, 120), 0.9)]):
            self.fins(lambda: self.demana("GET", "/api/objectes")["total"] == 1)
        # Ara, un gos més: el tros es guarda, però només amb el gos.
        with mock.patch.object(DetectorFals, "deteccions", lambda _, imatge: [
                ("ocell", (30, 30, 120, 120), 0.9), ("gos", (180, 30, 280, 200), 0.9)]):
            self.demana("PATCH", f"/api/cameres/{una}", json={"filtres": {"objectes": {
                "ocell": {"accio": "identifica"}, "gos": {"accio": "avisa"}}}})
            gos = self.fins(lambda: next((o for o in self.demana("GET", "/api/objectes")["objectes"] if o["tipus"] == "gos"), None))
        carpeta = self.arrel / "resultats" / self.bd.carpeta(gos["analisi"])
        self.fins(lambda: len([f for f in carpeta.rglob("*.jpg")]) == 1)
        self.assertEqual([o["tipus"] for o in self.demana("GET", f"/api/objectes?analisi={gos['analisi']}")["objectes"]], ["gos"])

    def test_nomes_un_tros_alhora(self):
        self.detector.porta.clear()
        una = self.camera(self.simula())
        self.assertTrue(self.detector.ha_entrat.wait(15))
        self.fins(lambda: self.connexio(una)["segons"] > 5)
        self.assertEqual(len(self.analisis()), 1)
        self.assertLess(self.connexio(una)["mirats"], 2.5)

    def test_si_es_talla_torna_sola(self):
        simulada = self.simula()
        una, port = self.camera(simulada), simulada.server_address[1]
        self.fins(lambda: self.connexio(una)["estat"] == "connectada")
        simulada.tanca()
        self.fins(lambda: self.connexio(una)["estat"] == "tallada")
        self.assertTrue(self.connexio(una)["error"])
        abans = self.connexio(una)["mirats"]
        self.simula(port=port)
        self.fins(lambda: self.connexio(una)["mirats"] > abans)
        self.assertEqual(self.connexio(una)["estat"], "connectada")

    def test_la_contrasenya_dolenta_es_diu(self):
        una = self.camera(self.simula(clau="usuari:secreta"))
        self.connecta(una, self.demana_adreca_dolenta())
        connexio = self.fins(lambda: (c := self.connexio(una))["estat"] == "tallada" and c)
        self.assertEqual(connexio["error"], "la càmera no accepta l'usuari o la contrasenya")

    def demana_adreca_dolenta(self):
        return next(iter(self.bd.connectades().values()))[0].replace("secreta", "dolenta")

    def test_el_que_no_ensenya_res_no_es_guarda(self):
        with mock.patch.object(DetectorFals, "deteccions", lambda *_: []):
            una = self.camera(self.simula())
            self.fins(lambda: self.connexio(una)["mirats"] > 2)
            self.demana("PATCH", f"/api/cameres/{una}", json={"directe": False})
            self.fins(lambda: not self.analisis())
        self.assertEqual(list(self.arrel.glob("resultats/analisi_*")), [])

    def test_del_que_nomes_es_registra_no_queda_video(self):
        una = self.camera(self.simula(), objectes={"persona": {"accio": "registra"}, "ocell": {"accio": "ignora"}})
        feta = self.fins(lambda: next((a for a in self.analisis() if a["estat"] == "feta"), None))
        self.fins(lambda: not self.demana("GET", f"/api/analisis/{feta['id']}")["fitxers"][0]["te_video"])
        self.assertEqual(feta["objectes"], 1)
        self.assertTrue(self.connexio(una))

    def test_un_tros_que_falla_no_atura_la_camera(self):
        with mock.patch("fauna.cua.mira_video", side_effect=RuntimeError("s'ha espatllat")):
            una = self.camera(self.simula())
            self.fins(lambda: (self.connexio(una)["error"], self.connexio(una)["mirats"] > 2) == ("s'ha espatllat", True))
        self.fins(lambda: self.connexio(una)["error"] is None and self.analisis())

    def test_si_no_es_pot_encuar_no_queda_esperant(self):
        with mock.patch.object(BaseDades, "fitxer_rebut", side_effect=RuntimeError):
            una = self.camera(self.simula())
            self.fins(lambda: self.connexio(una)["error"] == "ha fallat en rebre el vídeo")
        self.fins(lambda: any(a["estat"] == "feta" for a in self.analisis()))

    def test_l_horari_hi_compta(self):
        ara = datetime.now().hour
        una = self.camera(self.simula(), objectes={"ocell": {"accio": "identifica", "hores": [(ara + 3) % 24, (ara + 5) % 24]}})
        self.fins(lambda: self.connexio(una)["mirats"] > 2)
        self.fins(lambda: all(not a["objectes"] for a in self.analisis()))

    def test_el_tros_porta_el_so(self):
        self.video = afegeix_so(self.video, self.arrel / "amb_so.mp4")
        trobats = []

        def mira(cami, *_):
            with av.open(str(cami)) as video:
                trobats.append([sum(1 for _ in video.decode(video=0)), [a.codec_context.name for a in video.streams.audio]])
            return False

        with mock.patch.object(self.treballador, "_s_escolta", mira):
            self.camera(self.simula())
            self.fins(lambda: trobats)
        self.assertGreaterEqual(trobats[0][0], 9)
        self.assertEqual(trobats[0][1], ["pcm_mulaw"])

    def test_el_que_no_es_pot_connectar(self):
        una = self.camera()
        self.connecta(una, codi=409)
        self.connecta(una, "file:///C:/secret.mp4", 422)
        self.demana("PATCH", f"/api/cameres/{una}", json={"font": "rtsp://127.0.0.1:1/x"})
        self.assertIsNone(self.connexio(una))  # té adreça, però no està en directe
        self.demana("PATCH", f"/api/cameres/{una}", json={"filtres": {"mira": "animals"}})
        self.connecta(una, codi=409)
        self.demana("PATCH", f"/api/cameres/{una}", json={"filtres": {}})
        self.connecta(una)
        self.demana("PATCH", f"/api/cameres/{una}", 409, json={"filtres": {"mira": "animals"}})
        self.assertEqual(self.demana("GET", f"/api/cameres/{una}")["filtres"]["mira"], "ocells")
        sense = self.demana("PATCH", f"/api/cameres/{una}", json={"font": ""})
        self.assertEqual((sense["font"], sense["directe"], sense["connexio"]), (None, False, None))

    def test_en_esborrar_la_camera_es_desconnecta(self):
        una = self.camera(self.simula())
        self.fins(lambda: self.connexio(una)["mirats"])
        self.demana("DELETE", f"/api/cameres/{una}", 204)
        self.fins(lambda: not self.entrades())
        self.assertEqual(self.bd.connectades(), {})

    def test_en_tancar_a_mitges_no_en_queda_res(self):
        self.detector.porta.clear()
        una = self.camera(self.simula(), objectes={"persona": {"accio": "registra"}})
        tallada = self.fins(lambda: next((a for a in self.analisis() if a["estat"] in ("pendent", "en_marxa")), None))
        with self.bd._obre() as con:  # com si l'ordinador s'hagués apagat de cop
            con.execute("UPDATE analisis SET estat = 'en_marxa' WHERE id = ?", (tallada["id"],))
        self.demana("PATCH", f"/api/cameres/{una}", json={"directe": False})
        self.assertEqual(self.bd.recupera(), ([], [tallada["id"]]))
        self.assertEqual(self.analisis(), [])

    def test_els_videos_vells_s_esborren(self):
        una = self.camera(self.simula())
        feta = self.fins(lambda: next((a for a in self.analisis() if a["estat"] == "feta"), None))
        self.demana("PATCH", f"/api/cameres/{una}", json={"directe": False})
        carpeta = self.bd.carpeta(feta["id"])
        self.assertNotIn(carpeta, self.bd.directes_antigues(30))
        with self.bd._obre() as con:
            vella = (datetime.now().astimezone() - timedelta(days=31)).isoformat(timespec="seconds")
            con.execute("UPDATE analisis SET acabada = ? WHERE id = ?", (vella, feta["id"]))
        self.assertIn(carpeta, self.bd.directes_antigues(30))


class TestRepeticions(ProvaAPI):
    """RF-26: un animal que continua davant de la càmera no torna a sortir a cada tros."""

    def setUp(self):
        super().setUp()
        self.llacuna = self.bd.crea_camera("Llacuna", Filtres())

    def tros(self, minut, *objectes, camera=None, directe=True, alhora=None):
        """Un tros gravat en aquell minut. objectes: (espècie, confiança, resultat). Retorna els que han sortit."""
        una = self.bd.crea("tros", "", Filtres(), mes=5, camera=camera or self.llacuna, directe=directe)
        self.bd.fitxer_rebut(una, self.bd.afegeix_fitxer(una, "v.mov"))
        self.bd.encua(una)
        self.assertEqual(self.bd.seguent(), una)
        with self.bd._obre() as con:  # l'hora d'estiu canvia al mig, i no s'ha de notar
            moment = datetime(2026, 10, 25, 0, 30, tzinfo=timezone.utc) + timedelta(minutes=minut)
            moment = moment.astimezone(timezone(timedelta(hours=2 if minut < 30 else 1)))
            con.execute("UPDATE analisis SET creada = ? WHERE id = ?", (moment.isoformat(timespec="seconds"), una))
        files = [{"video": "v.mov", "numero": i, "objecte": "ocell", "proposada": especie, "confianca": confianca,
                  "resultat": resultat, "primer_segon": 1, "retall": f"cua/{i}.jpg", "alhora": alhora}
                 for i, (especie, confianca, resultat) in enumerate(objectes)]
        repetides = self.bd.acaba(una, files, {}, {}, f"tros{una}")
        surten = [(o["proposada"], o["resultat"]) for o in self.demana("GET", f"/api/objectes?analisi={una}")["objectes"]]
        self.assertEqual(len(surten) + len(repetides), len(files))
        return surten

    def cas(self, especie, resultat):
        return [(o["repeticions"], o["ultim_cop"] and o["ultim_cop"][11:16])
                for o in self.demana("GET", f"/api/objectes?especie={especie}")["objectes"] if o["resultat"] == resultat]

    def test_mentre_hi_es_es_el_mateix_cas(self):
        ibis = ("Threskiornis aethiopicus", 0.9, "vigilada")
        self.assertEqual(self.tros(0, ibis, ibis), [ibis[::2]] * 2)  # en un sol tros, cada un surt
        for minut in (1, 9, 18, 27, 36):
            self.assertEqual(self.tros(minut, ibis), [], minut)
        self.assertEqual(self.cas(ibis[0], "vigilada"), [(5, "02:06"), (0, None)])
        self.assertEqual(self.tros(47, ibis), [ibis[::2]])  # n'ha estat onze de fora

    def test_si_n_arriben_mes_el_cas_ho_diu(self):
        ibis = ("Threskiornis aethiopicus", 0.9, "vigilada")
        for minut, alhora, junts in ((0, None, None), (1, None, None), (2, 1, 1), (3, 4, 4), (4, 2, 4), (5, None, 4)):
            self.tros(minut, ibis, alhora=alhora)
            objecte, = self.demana("GET", f"/api/objectes?especie={ibis[0]}")["objectes"]
            self.assertEqual(objecte["alhora"], junts, minut)

    def test_al_cap_d_una_hora_torna_a_sortir(self):
        ibis = ("Threskiornis aethiopicus", 0.9, "vigilada")
        surten = [minut for minut in range(0, 130, 5) if self.tros(minut, ibis)]
        self.assertEqual(surten, [0, 60, 120])

    def test_el_que_canvia_surt(self):
        self.tros(0, ("Bubo bubo", 0.4, "dubtosa"))
        self.assertEqual(self.tros(1, ("Bubo bubo", 0.5, "dubtosa"), ("Bubo bubo", 0.9, "inesperada"), ("Gavia immer", 0.3, "dubtosa")),
                         [("Bubo bubo", "inesperada"), ("Gavia immer", "dubtosa")])

    def test_cada_camera_va_a_part(self):
        ibis = ("Threskiornis aethiopicus", 0.9, "vigilada")
        self.tros(0, ibis)
        self.assertEqual(len(self.tros(1, ibis, camera=self.bd.crea_camera("Badia", Filtres()))), 1)
        self.assertEqual(len(self.tros(2, ibis, directe=False)), 1)  # un vídeo pujat sempre surt sencer
        self.assertEqual(len(self.tros(3, ibis)), 0)

    def test_encara_que_ja_s_hagi_repassat(self):
        poste = ("Bubo bubo", 0.4, "dubtosa")
        self.tros(0, poste)
        objecte = self.demana("GET", "/api/objectes")["objectes"][0]["id"]
        self.demana("PUT", "/api/repas", 204, json={"objectes": [objecte], "veredicte": "no_ocell"})
        self.assertEqual(self.tros(2, poste), [])
        self.assertEqual(self.demana("GET", "/api/repas")["total"], 0)


if __name__ == "__main__":
    unittest.main()
