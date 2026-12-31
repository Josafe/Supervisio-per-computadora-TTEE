"""El mapa dels punts amb càmera (RF-50)."""
import json
import unittest
from datetime import date, timedelta

from fastapi.testclient import TestClient

from fauna import api, basedades, mapa
from fauna.basedades import BaseDades
from fauna.fitxes import carrega_fitxes
from fauna.revisio import VIGILADA
from tests.test_api import LLISTES, ProvaAPI

LLOC = {"lat": 40.7123, "lon": 0.7345}


class TestRegles(unittest.TestCase):
    def test_d_una_zona_no_en_queda_el_lloc_exacte(self):
        zona = mapa.punt(**LLOC, zona=True)
        self.assertEqual(zona, {"lat": 40.705, "lon": 0.74, "zona": True})
        # Tornar-hi des d'un altre lloc del mateix quadre dona el mateix: no es pot anar afinant.
        self.assertEqual(mapa.punt(40.7001, 0.7210, True), zona)
        self.assertEqual(mapa.punt(**LLOC, zona=False), {**LLOC, "zona": False})

    def test_les_vores(self):
        for lat, lon in ((mapa.SUD, mapa.OEST), (mapa.NORD, mapa.EST)):
            punt = mapa.punt(lat, lon, True)
            self.assertTrue(mapa.SUD <= punt["lat"] <= mapa.NORD and mapa.OEST <= punt["lon"] <= mapa.EST)
        for lat, lon in ((41.38, 2.17), (float("nan"), 0.7)):
            with self.assertRaises(ValueError):
                mapa.punt(lat, lon, False)

    def test_el_dibuix_i_els_limits_son_els_mateixos(self):
        dibuix = json.loads((api.Path(mapa.__file__).parent.parent / "web/src/delta.json").read_text(encoding="utf-8"))
        self.assertEqual([dibuix[k] for k in ("oest", "sud", "est", "nord")], [mapa.OEST, mapa.SUD, mapa.EST, mapa.NORD])

    def test_de_les_amenacades_no_se_n_diu_el_dia(self):
        fitxes = {"A": {"conservacio": "no amenaçada"}, "B": {"conservacio": "vulnerable"}, "C": {"conservacio": ""}}
        vistes = [{"especie": e, "vegades": 1, "ultima": "2026-12-30"} for e in "ABCD"]
        self.assertEqual([(v["especie"], v["ultima"]) for v in mapa.ensenya(vistes, fitxes, 7)],
                         [("A", "2026-12-30"), ("B", None), ("C", None), ("D", None)])
        self.assertEqual([v["especie"] for v in mapa.ensenya(vistes, fitxes, 1)], ["A"])  # sortir avui ja és dir el dia

    def test_les_fitxes_saben_quines_estan_en_perill(self):
        fitxes = carrega_fitxes()
        self.assertEqual([fitxes[e]["conservacio"] for e in ("Oxyura leucocephala", "Neophron percnopterus")], ["en perill"] * 2)


class TestMapa(ProvaAPI):
    def setUp(self):
        super().setUp()
        self.camera = self.demana("POST", "/api/cameres", 201, json={"nom": "Terrat"})["id"]

    def posa(self, codi=204, **canvis):
        return self.demana("PUT", f"/api/cameres/{self.camera}/punt", codi, json={**LLOC, **canvis})

    def vist(self, especie, resultat="habitual", dies=0, veredicte=None, camera=None):
        with self.bd._obre() as con:
            analisi = con.execute("INSERT INTO analisis (nom, creada, estat, filtres_nom, filtres, camera) VALUES ('p', '', 'feta', '', '{}', ?)",
                                  (camera or self.camera,)).lastrowid
            con.execute("""INSERT INTO objectes (analisi, fitxer, numero, tipus, data, proposada, confianca, resultat, altres, retall, veredicte, especie)
                           VALUES (?, 'a.jpg', 1, 'ocell', ?, ?, .9, ?, '[]', '', ?, ?)""",
                        (analisi, str(date.today() - timedelta(days=dies)), especie, resultat, veredicte, veredicte and especie))

    def especies(self, dies=7):
        return [e["especie"] for e in self.demana("GET", f"/api/mapa?dies={dies}")[0]["especies"]]

    def test_posar_moure_i_treure(self):
        self.assertEqual(self.demana("GET", "/api/mapa"), [])
        self.posa()  # si no es diu res, només la zona
        punt = {"id": self.camera, "nom": "Terrat", "punt": {"lat": 40.705, "lon": 0.74, "zona": True}, "connexio": None, "especies": []}
        self.assertEqual(self.demana("GET", "/api/mapa"), [punt])
        self.assertNotIn("40.7123", self.bd.cami.read_bytes().decode("latin-1"))
        self.posa(zona=False)
        self.assertEqual(self.demana("GET", f"/api/cameres/{self.camera}")["punt"], {**LLOC, "zona": False})
        self.posa(422, lat=41.4)
        self.demana("PUT", "/api/cameres/99/punt", 404, json=LLOC)
        self.demana("DELETE", f"/api/cameres/{self.camera}/punt", 204)
        self.assertEqual(self.demana("GET", "/api/mapa"), [])

    def test_que_hi_surt(self):
        self.posa()
        self.vist("Egretta garzetta", dies=6)
        self.vist("Egretta garzetta", dies=6)
        self.vist("Pelophylax perezi", dies=7)
        self.vist("Ardea alba", "dubtosa")
        altra = self.demana("POST", "/api/cameres", 201, json={"nom": "Sense punt"})["id"]
        self.vist("Ciconia ciconia", camera=altra)
        self.assertEqual(self.especies(), ["Egretta garzetta"])
        self.assertEqual(self.especies(30), ["Egretta garzetta", "Pelophylax perezi"])
        self.assertEqual(self.especies(1), [])
        self.demana("GET", "/api/mapa?dies=2", 422)

    def test_una_invasora_nomes_si_algu_l_ha_confirmat(self):
        self.posa()
        self.vist("Threskiornis aethiopicus", VIGILADA)
        self.assertEqual(self.especies(), [])
        self.vist("Threskiornis aethiopicus", VIGILADA, veredicte="confirmada")
        self.assertEqual(self.especies(), ["Threskiornis aethiopicus"])

    def test_un_convidat_no_hi_arriba(self):
        self.client.cookies.clear()
        self.demana("GET", "/api/mapa", 401)
        self.assertFalse({"/api/mapa", "/api/cameres/{id_camera}/punt"} & (api.PER_CONVIDATS | api.SENSE_ENTRAR))

    def test_la_base_de_dades_d_abans(self):
        with self.bd._obre() as con:
            con.executescript("ALTER TABLE cameres DROP COLUMN punt; ALTER TABLE cameres DROP COLUMN moviment; ALTER TABLE cameres DROP COLUMN recorre; ALTER TABLE objectes DROP COLUMN alhora; PRAGMA user_version = 11;")
        nova = BaseDades(self.bd.cami)
        self.assertIsNone(nova.camera(self.camera)["punt"])
        self.assertTrue(self.bd.cami.with_name("fauna.db.versio11").exists())


if __name__ == "__main__":
    unittest.main()
