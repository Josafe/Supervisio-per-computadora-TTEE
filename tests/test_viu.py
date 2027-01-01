import asyncio
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

from fauna import animals, plomatges, viu
from fauna.analisi import Analitzador
from tests.test_api import IBIS, LLISTES, DetectorAnimalsFals, DetectorFals, IdentificadorFals, ProvaAPI, foto


class TestViu(ProvaAPI):
    def setUp(self):
        super().setUp()
        # numeros() és del detector de veritat; aquest en fa veure el resultat, en una imatge de 200 x 100.
        self.vist = [(47, (0, 0, 10, 10), 0.6), (16, (20, 10, 80, 90), 0.9), (1, (120, 0, 180, 90), 0.8), (999, (0, 0, 9, 9), 0.9)]
        for que in (mock.patch.object(DetectorFals, "numeros", lambda _, imatges, llindar: [self.vist] * len(imatges), create=True),
                    mock.patch.object(animals, "hi_es", lambda: True)):
            que.start()
            self.addCleanup(que.stop)

    def mira(self, dades=None, codi=200, **opcions):
        return self.demana("POST", "/api/viu", codi, content=foto() if dades is None else dades, params=opcions).get("objectes")

    def test_diu_quant_ha_trigat(self):
        self.assertGreaterEqual(self.demana("POST", "/api/viu", content=foto())["ms"], 0)

    def test_amb_l_estalvi_de_dades_arriba_en_webp(self):
        self.assertEqual(self.mira(foto(format="WEBP")), self.mira())
        self.mira(foto(format="PNG"), 422)

    def test_si_el_telefon_penja_a_mitja_imatge_no_es_cap_avaria(self):
        arriba = [{"type": "http.request", "body": foto()[:50], "more_body": True}, {"type": "http.disconnect"}]
        respost = []

        async def rep():
            return arriba.pop(0) if arriba else {"type": "http.disconnect"}

        async def envia(missatge):
            respost.append(missatge)

        peticio = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "scheme": "http", "path": "/api/viu", "raw_path": b"/api/viu",
                   "query_string": b"", "root_path": "", "client": ("127.0.0.1", 1), "server": ("localhost", 80),
                   "headers": [(b"host", b"localhost"), (b"cookie", b"fauna_sessio=sessio-de-prova")]}
        asyncio.run(self.client.app(peticio, rep, envia))  # sense l'arranjament, aquí saltava ClientDisconnect
        self.assertEqual(respost[0]["status"], 400)

    def test_ho_diu_tot_i_no_desa_res(self):
        abans = sorted(self.arrel.rglob("*"))
        persona, ocell, tassa = self.mira()
        self.assertEqual((persona["nom"], persona["caixa"], persona["especie"]), ("persona", [0.6, 0, 0.9, 0.9], None))
        self.assertEqual((ocell["especie"], ocell["vigilada"], tassa["nom"]), ("Threskiornis aethiopicus", True, "tassa"))
        self.assertEqual([c for c in sorted(self.arrel.rglob("*")) if c.is_file()], [c for c in abans if c.is_file()])
        self.assertEqual(self.demana("GET", "/api/analisis")["total"], 0)

    def test_el_sexe_l_edat_i_el_plomatge(self):
        def diu(pes, codi=IBIS[0][0]):
            with mock.patch.object(plomatges, "regles", lambda: {codi: {"prova": "sexe", "etiquetes": ["femella", "mascle"], "pesos": [pes, 9.0], "biaix": 0.0}}):
                return {o["nom"]: o["plomatge"] for o in self.mira()}
        self.assertEqual((diu(5)["ocell"]["etiqueta"], diu(-5)["ocell"]["etiqueta"]), ("mascle", "femella"))
        self.assertEqual((diu(1)["ocell"]["etiqueta"], diu(5)["persona"]), (None, None))
        self.assertIsNone(diu(5, "Turdus merula")["ocell"])
        self.vist = [(16, (20, 10, 60, 50), 0.9)]  # massa petita
        self.assertEqual(diu(5)["ocell"], {"prova": "sexe", "etiqueta": None, "seguretat": None})

    def test_si_l_especie_no_es_segura_no_se_sap(self):
        self.assertIsNone(plomatges.diu("Turdus merula", 0.6, (0, 0, 99, 99), []))

    def test_les_regles_desades(self):
        self.assertEqual(len(plomatges.regles()), 16)
        self.assertFalse({"Falco tinnunculus", "Gallinula chloropus"} & set(plomatges.regles()))  # docs/resultats.md, 42
        for especie, regla in plomatges.regles().items():
            self.assertEqual((len(regla["pesos"]), len(regla["etiquetes"])), (768, 2), especie)
            self.assertIn(regla["prova"], ("sexe", "edat", "plomatge"))

    def test_qualsevol_animal(self):
        with mock.patch.object(IdentificadorFals, "junts", IdentificadorFals.tots):
            tots = self.mira(animals=True)
            # El que RF-DETR en diu ocell és una granota: el nom el posa l'espècie.
            self.assertEqual(sorted((o["nom"], o["rapid"]) for o in tots),
                             [("animal", False), ("animal", False), ("animal", True), ("persona", True), ("tassa", True)])
            self.assertEqual({o["especie"] for o in tots if o["nom"] == "animal"}, {"Lithobates catesbeianus"})
            self.assertEqual([o["nom"] for o in self.mira() if o["especie"]], ["animal"])
        with mock.patch.object(animals, "hi_es", lambda: False):
            self.assertEqual(len(self.mira(animals=True)), 3)

    def test_plantes_i_algues(self):
        def natura(_, imatge):
            return [("alga", (90, 0, 110, 90), 0.32), ("planta", (0, 60, 30, 100), 0.31), ("animal", (150, 95, 200, 100), 0.7)]
        posades = {"Azolla filiculoides": 0.8, "Mytilus galloprovincialis": 0.5, "Ulva rigida": 0.2}
        llista = {"Azolla filiculoides": {"grup": "planta"}, "Mytilus galloprovincialis": {"grup": "bivalve"}, "Ulva rigida": {"grup": "alga"}}
        def identifica(_, imatges, tots=False, plantes=False):
            self.assertTrue(plantes)
            return [IBIS, *([(e, v)] for e, v in posades.items())][:len(imatges)]
        with (mock.patch.object(DetectorAnimalsFals, "natura", natura), mock.patch.object(IdentificadorFals, "identifica", identifica),
              mock.patch.dict(LLISTES["ebre"].llista, llista)):
            vistos = {o["especie"]: (o["nom"], o["mena"]) for o in self.mira(animals=True) if o["nom"] not in ("persona", "tassa")}
        # Dels petits que el detector gairebé no veu, només queda el que s'assembla a alguna espècie.
        self.assertEqual(vistos, {"Threskiornis aethiopicus": ("ocell", "animal"), "Azolla filiculoides": ("planta", "planta"),
                                  "Mytilus galloprovincialis": ("animal", "animal"), None: ("animal", "animal")})

    def test_el_del_costat_no_en_rep_el_nom(self):
        def natura(_, imatge):  # unes fulles just a sota de l'ocell, i un altre ocell lluny
            return [("animal", (10, 92, 110, 99), 0.5), ("animal", (150, 60, 190, 90), 0.5)]
        self.vist = [(16, (40, 40, 80, 80), 0.9)]
        with mock.patch.object(DetectorAnimalsFals, "natura", natura), mock.patch.object(IdentificadorFals, "junts", IBIS):
            caixes = sorted(o["caixa"][0] for o in self.mira(animals=True))
        self.assertEqual(caixes, [0.2, 0.75])

    def test_l_enciclopedia_d_objectes(self):
        fitxes = viu.objectes()
        self.assertEqual({nom for nom, f in fitxes.items() if f["rapid"] == "si"} - set(viu.NOMS.values()), set())
        for nom, fitxa in fitxes.items():
            self.assertTrue(all(fitxa.values()), nom)
            self.assertNotIn(".", fitxa["angles"])  # el punt separa els noms que se li demanen al model
        self.assertLess(max(len(noms) for noms in viu.grups().values()), 45)

    def test_roba_i_coses_de_casa(self):
        def paraules(_, imatge, noms, llindar):
            self.assertEqual(noms[:2], ["animal", "person"])
            vist = [("animal", (20, 10, 80, 90), 0.9), ("coat", (121, 5, 180, 90), 0.8), ("plate", (0, 0, 10, 10), 0.7), ("door", (90, 0, 110, 90), 0.4)]
            return [v for v in vist if v[0] in noms]
        with mock.patch.object(DetectorAnimalsFals, "paraules", paraules, create=True):
            # De la tassa i de l'ocell ja en diu el nom RF-DETR; l'abric el porta la persona.
            self.assertEqual(sorted(o["nom"] for o in self.mira(coses="tot")), ["abric", "ocell", "persona", "porta", "tassa"])
            una = self.demana("POST", "/api/cameres", 201, json={"nom": "Amb regles"})["id"]
            self.assertNotIn("porta", [o["nom"] for o in self.mira(coses="tot", camera=una)])
            objectes = {o["nom"]: o["descripcio"] for o in self.mira(coses="roba")}
            self.assertEqual((set(objectes), objectes["ocell"]), ({"abric", "ocell", "persona", "tassa"}, None))
            self.assertIn("fred", objectes["abric"])
        self.mira(coses="res", codi=422)

    def regles(self, **filtres):
        una = self.demana("POST", "/api/cameres", 201, json={"nom": f"Càmera {len(self.bd.cameres())}", "filtres": filtres})["id"]
        return {o["nom"]: (o["regla"] and o["regla"]["grup"], o["regla"] and o["regla"]["motiu"], o["especie"]) for o in self.mira(camera=una)}

    def test_les_regles_d_una_camera(self):
        ibis = "Threskiornis aethiopicus"
        self.assertEqual(self.regles(), {"ocell": ("avis", None, ibis), "persona": ("descartat", "aquest tipus no es mira", None), "tassa": (None, None, None)})
        zones = {"zones": {"dreta": [[0.55, 0], [1, 0], [1, 1], [0.55, 1]]}, "objectes": {
            "ocell": {"accio": "identifica", "zones": ["dreta"]}, "persona": {"accio": "registra", "zones": ["dreta"]}}}
        # L'ocell és a l'esquerra: ni es mira quina espècie és.
        self.assertEqual(self.regles(**zones), {"ocell": ("descartat", "fora de la zona", None), "persona": ("registrat", None, None), "tassa": (None, None, None)})
        self.assertEqual(self.regles(confianca_minima=0.99)["ocell"][0], "cua")
        self.assertEqual(self.regles(ignorades=[ibis])["ocell"][:2], ("descartat", "espècie ignorada"))
        self.assertEqual(self.demana("GET", "/api/analisis")["total"], 0)
        self.mira(camera=99, codi=404)

    def test_el_que_gairebe_no_es_veu_no_surt(self):
        self.vist = [(16, (20, 10, 80, 90), 0.25), (1, (120, 0, 180, 90), 0.21), (18, (21, 10, 80, 90), 0.5)]
        self.assertEqual(self.regles(objectes={"ocell": {"accio": "identifica", "confianca": 0.2}}), {"ocell": ("avis", None, "Threskiornis aethiopicus")})

    def test_una_camera_que_mira_tots_els_animals(self):
        objectes = self.regles(mira="animals")
        self.assertEqual(objectes["animal"], ("avis", None, "Lithobates catesbeianus"))
        self.assertNotIn("ocell", objectes)  # és el mateix que un dels animals
        with mock.patch.object(animals, "hi_es", lambda: False):
            self.mira(camera=self.bd.cameres()[0]["id"], codi=409)

    def test_una_foto_es_mira_a_trossos(self):
        """RF-56. Un ocell petit no es veu a la imatge sencera: només quan es mira com les anàlisis."""
        petits = [("ocell", (30 * k, 50, 30 * k + 20, 65), 0.8) for k in range(40)]
        demanat = {}
        def deteccions(_, imatge, llindar=None, noms=None):
            demanat.update(llindar=llindar, noms=noms)
            return [*petits, ("tassa", (0, 900, 40, 940), 0.7)]
        self.vist = []
        gran = foto(mida=(4096, 3072))
        with (mock.patch.object(DetectorFals, "deteccions", deteccions),
              mock.patch.object(IdentificadorFals, "identifica", lambda _, imatges, tots=False, plantes=False: [IBIS] * len(imatges))):
            vistos = self.mira(gran, detall=True)
            self.assertEqual(self.mira(), [])  # les imatges del vídeo, com abans
        self.assertEqual((len(vistos), sum(o["especie"] is not None for o in vistos)), (41, viu.IDENTIFICA_FOTO))
        self.assertIn("tassa", [o["nom"] for o in vistos])
        self.assertEqual(demanat, {"llindar": viu.LLINDAR, "noms": viu.NOMS})
        self.mira(gran, 413)  # al vídeo no li cal tant
        self.mira(foto(mida=(4097, 10)), 413, detall=True)
        self.mira(b"0" * 12_000_001, 413, detall=True)

    def test_d_una_foto_gran_se_n_pot_desar_l_animal(self):
        self.demana("PUT", "/api/colleccio/Egretta garzetta", 204)
        self.demana("PUT", "/api/colleccio/Egretta garzetta/foto", 204, content=foto(mida=(4096, 3072)), params={"x1": 0, "y1": 0, "x2": 0.1, "y2": 0.1})

    def test_el_que_no_es_una_imatge(self):
        for dolenta in (b"", b"res", foto(format="PNG"), foto()[:300]):
            self.mira(dolenta, 422)
        self.mira(b"0" * 4_000_001, 413)
        self.client.cookies.clear()
        self.mira(codi=401)

    def test_dos_alhora_el_primer_cop_nomes_el_carreguen_una_vegada(self):
        carregats = []

        def carrega():
            time.sleep(0.05)
            carregats.append(DetectorAnimalsFals())
            return carregats[-1]

        analitzador = object.__new__(Analitzador)
        with mock.patch.object(animals, "DetectorAnimals", carrega), ThreadPoolExecutor(4) as fils:
            seus = list(fils.map(lambda _: analitzador.detector_animals, range(4)))
        self.assertEqual((len(carregats), {id(s) for s in seus}), (1, {id(carregats[0])}))


if __name__ == "__main__":
    unittest.main()
