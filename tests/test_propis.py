import io
import re
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from fauna import animals, propis, viu
from fauna.api import PENDENTS_CONVIDAT
from fauna.filtres import Filtres
from fauna.fitxes import CAMPS, carrega_fitxes
from fauna.identificador import amplia
from fauna.revisio import DUBTOSA, HABITUAL, VIGILADA, resultat
from scripts.fa_fitxes import fotos_tretes, dades_foto, escursa, llegeix_article, net
from tests.test_api import LLISTES, DetectorAnimalsFals, DetectorFals, IdentificadorFals, ProvaAPI, foto

LLORO = {"mena": "animal", "nom": "Lloro de prova", "cerca": "ara macao", "grup": "ocell"}
CAIXA = {"x1": 0, "y1": 0, "x2": 0.5, "y2": 1}


class TestPropis(ProvaAPI):
    def setUp(self):
        self.posats = []
        super().setUp()
        for que in (mock.patch.object(IdentificadorFals, "posa", lambda _, noms, altres, plantes: self.posats.append((noms, altres, plantes)), create=True),
                    mock.patch.object(DetectorFals, "numeros", lambda _, imatges, llindar: [[]] * len(imatges), create=True),
                    mock.patch.object(animals, "hi_es", lambda: True)):
            que.start()
            self.addCleanup(que.stop)
        crea = self.treballador.crea_analitzador
        def amb_base():
            analitzador = crea()
            analitzador.de_base = LLISTES
            return analitzador
        self.treballador.crea_analitzador = amb_base

    def afegeix(self, codi=201, **camps):
        return self.demana("POST", "/api/propis", codi, json={**LLORO, **camps})

    def tots(self):
        return self.demana("GET", "/api/propis")["propis"]

    def test_un_animal_nou_es_reconeix_i_es_treu(self):
        self.treballador.models()  # ja carregats: també s'han d'assabentar
        un = self.afegeix(avisa=True, descripcio="Vermell.")["id"]
        self.assertIn("Ara macao", self.posats[-1][0])
        especie = next(e for e in self.demana("GET", "/api/cataleg")["especies"] if e["especie"] == "Ara macao")
        self.assertEqual((especie["nom"], especie["grup"], especie["propi"], especie["llocs"]["ebre"]["vigilada"]), ("Lloro de prova", "ocell", "Vermell.", True))
        analitzador = self.treballador.models()
        self.assertEqual(analitzador.decideix("ocell", ("Ara macao", 0.9), 5, Filtres()), VIGILADA)
        self.demana("PATCH", f"/api/propis/{un}", 204, json={"nom": "Lloro", "cerca": "Ara macao", "grup": "ocell"})
        self.assertEqual(analitzador.decideix("ocell", ("Ara macao", 0.9), 5, Filtres()), HABITUAL)
        self.demana("DELETE", f"/api/propis/{un}", 204)
        self.assertNotIn("Ara macao", self.posats[-1][0])
        self.assertEqual(self.tots(), [])
        self.demana("PATCH", f"/api/propis/{un}", 404, json={"nom": "Lloro", "grup": "ocell"})

    def test_els_models_que_encara_no_s_han_carregat(self):
        self.afegeix(grup="mamífer")
        self.assertEqual(self.posats, [])
        self.treballador.models()
        self.assertIn("Ara macao", self.posats[-1][1])

    def test_el_que_no_s_admet(self):
        self.assertIn("Egretta garzetta", self.afegeix(409, cerca="egretta garzetta")["detail"])
        self.afegeix(409, mena="objecte", nom="Armari", cerca="")  # ja és a l'enciclopèdia
        self.afegeix(409, mena="objecte", nom="Moble gros", cerca="wardrobe")
        self.afegeix()
        self.afegeix(409, cerca="", nom="LLORO de prova")
        self.afegeix(409, nom="Un altre")
        for dolent in ({"cerca": "Ara"}, {"cerca": "ara. macao"}, {"grup": "drac"}, {"nom": "<b>"}, {"mena": "cosa"}, {"extra": 1},
                       {"mena": "objecte", "cerca": "a. b"}, {"mena": "objecte", "cerca": "person"}):
            self.afegeix(422, **{"nom": "Dolent", "cerca": "", **dolent})
        self.afegeix(nom="Sense nom científic", cerca="")  # es pot apuntar ara i completar després

    def test_un_objecte_nou_es_busca_en_viu(self):
        demanats = []
        def paraules(_, imatge, noms, llindar):
            demanats.append(noms)
            return [("decoy duck", (0, 0, 50, 50), 0.8)] if "decoy duck" in noms else []
        self.afegeix(mena="objecte", nom="Cimbell", cerca="Decoy  duck", descripcio="Ànec de fusta.")
        self.afegeix(mena="planta", nom="Senill", cerca="phragmites australis")
        with mock.patch.object(DetectorAnimalsFals, "paraules", paraules, create=True):
            vist, = self.demana("POST", "/api/viu", content=foto(), params={"coses": "propis"})["objectes"]
            self.assertEqual((vist["nom"], vist["mena"], vist["descripcio"]), ("Cimbell", "objecte", "Ànec de fusta."))
            self.assertEqual(demanats, [["animal", "person", "decoy duck"]])
            self.assertEqual([o["nom"] for o in self.demana("POST", "/api/viu", content=foto(), params={"coses": "tot"})["objectes"]], ["Cimbell"])

    def puja(self, un, codi=201, **caixa):
        return self.demana("POST", f"/api/propis/{un}/fotos", codi, content=foto(), params={**CAIXA, **caixa})

    def test_la_foto_es_desa_sense_gent(self):
        un = self.afegeix()["id"]
        numero = self.puja(un)["id"]
        with Image.open(io.BytesIO(self.demana("GET", f"/api/propis/fotos/{numero}"))) as desada:
            self.assertEqual(desada.size, (100, 100))
        # La persona del detector fals va de 0,6 a 0,9: aquí ho taparia gairebé tot.
        self.assertIn("persona", self.puja(un, 422, x1=0.6, x2=0.9)["detail"])
        self.puja(un, 422, x2=0.01)
        self.puja(un, 422, x2=3)
        self.puja(99, 404)
        self.demana("POST", f"/api/propis/{un}/fotos", 422, content=b"no", params=CAIXA)
        self.assertEqual(self.tots()[0]["fotos"], [numero])
        with Image.open(self.arrel / "resultats" / "propis" / f"{self.puja(un, x2=0.7)['id']}.jpg") as desada:
            self.assertEqual(desada.getpixel((desada.width - 3, 5)), (128, 128, 128))
        self.demana("DELETE", f"/api/propis/{un}", 204)
        self.assertEqual([*(self.arrel / "resultats" / "propis").iterdir()], [])

    def test_un_convidat_nomes_proposa(self):
        meu = self.afegeix(nom="Meu", cerca="")["id"]
        self.bd.entra_convidat("codi", "sessio", 1) if self.bd.convida("Colla", "codi", 1) else None
        with mock.patch.object(self.bd, "qui_es", lambda _: None), mock.patch.object(self.bd, "quin_convidat", lambda _: "Colla"):
            nou = self.afegeix(avisa=True)
            self.assertFalse(nou["acceptat"])
            self.puja(nou["id"])
            self.puja(meu, 403)
            for metode, cami in (("GET", "/api/propis"), ("PATCH", f"/api/propis/{meu}"), ("DELETE", f"/api/propis/{meu}"), ("GET", "/api/propis/fotos/1")):
                self.demana(metode, cami, 403, **({"json": {"nom": "Un altre", "grup": "ocell"}} if metode == "PATCH" else {}))
            for i in range(PENDENTS_CONVIDAT - 1):
                self.afegeix(nom=f"Cosa {i}", cerca="")
            self.afegeix(409, nom="Una més", cerca="")
        seu = self.tots()[-2]
        self.assertEqual((seu["qui"], seu["acceptat"], seu["avisa"]), ("Colla", False, False))
        self.assertNotIn("Ara macao", [e["especie"] for e in self.demana("GET", "/api/cataleg")["especies"]])
        self.demana("PATCH", f"/api/propis/{seu['id']}", 204, json={"nom": "Lloro", "cerca": "Ara macao", "grup": "ocell"})
        self.assertIn("Ara macao", [e["especie"] for e in self.demana("GET", "/api/cataleg")["especies"]])

    def test_amplia_no_toca_les_de_base(self):
        abans = len(LLISTES["ebre"].llista)
        noves = amplia(LLISTES, [{"mena": "animal", "cerca": "Ara macao", "grup": "mamífer", "avisa": False, "descripcio": ""}])
        self.assertEqual((len(LLISTES["ebre"].llista), len(noves["ebre"].llista)), (abans, abans + 1))
        self.assertEqual([resultat("Ara macao", 5, c, *noves["llobregat"][:2]) for c in (0.3, 0.9)], [DUBTOSA, HABITUAL])

    def test_una_planta_tambe_es_reconeix(self):
        self.afegeix(mena="planta", nom="Senill", cerca="phragmites australis")
        self.demana("POST", "/api/viu", content=foto())
        self.assertEqual(self.posats[-1][2], ["Phragmites australis"])
        seva = next(e for e in self.demana("GET", "/api/cataleg")["especies"] if e["especie"] == "Phragmites australis")
        self.assertEqual((seva["nom"], seva["grup"]), ("Senill", "planta"))
        self.afegeix(409, mena="planta", nom="Canyís", cerca="Phragmites australis")
        self.demana("PUT", "/api/colleccio/Phragmites australis", 204)

    def test_els_torns_de_la_pantalla_son_els_grups(self):
        """web/src/torns.ts diu què es busca cada vegada: que no hi falti cap grup nou."""
        text = (Path(__file__).resolve().parent.parent / "web" / "src" / "torns.ts").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"'coses=(\w+)'", text)), {*viu.grups(), "propis"})

    def test_de_quina_mena_es_cada_cosa(self):
        self.assertEqual([viu.MENES.get(n, "objecte") for n in ("gos", "ocell", "planta", "persona", "tassa", "ós de peluix")],
                         ["animal", "animal", "planta", "persona", "objecte", "objecte"])
        noms = {*viu.NOMS.values(), *viu.objectes(), *viu.NATURALS}
        self.assertEqual(set(viu.MENES) - noms, set())


class TestFitxes(ProvaAPI):
    def test_l_api(self):
        self.demana("GET", "/api/fitxes/Ningú", 404)
        self.demana("GET", "/api/fitxes/..%5C..%5Cres/foto", 404)

    def test_la_taula(self):
        fitxes, tretes = carrega_fitxes(), fotos_tretes()
        self.assertGreater(len(fitxes), 1200)
        for especie, fitxa in fitxes.items():
            self.assertRegex(especie, r"^[A-Z][\w -]+$")  # en surt el nom del fitxer de la foto
            self.assertEqual({"especie", *fitxa}, set(CAMPS))
            self.assertNotIn((especie, fitxa["foto_pagina"]), tretes)
            if fitxa["foto"]:  # cap foto sense dir de qui és ni amb quina llicència
                self.assertTrue(fitxa["foto_autor"] and fitxa["foto_pagina"].startswith("https://commons.wikimedia.org/"), especie)
                self.assertRegex(fitxa["foto_llicencia"], r"(?i)^(CC0|Public domain|CC BY)", especie)
                self.assertNotRegex(fitxa["foto_llicencia"], r"(?i)NC|ND")
            if fitxa["resum"]:
                self.assertTrue(fitxa["article"] and fitxa["revisio"], especie)
            for camp in ("resum", "com_es", "on_viu", "menja", "cria"):
                self.assertIsNone(re.search(r"[{}\[\]|<>]|''|https?:", fitxa[camp]), (especie, camp, fitxa[camp]))

    def test_llegir_un_article(self):
        wiki = ("{{Taxotaula|nom={{x}}|b=c}}\nL''''agró''' (''Ardea'') és un [[ocell|ocell gros]].<ref>Llibre.</ref> Fa {{unitats|90|cm}}.\n"
                "== Morfologia ==\n[[Fitxer:a.jpg|un [[bec]]]]\nTé el bec llarg\n* i les potes\n=== Mascle ===\n== [[Hàbitat]] ==\nA l'aigua.\n== Referències ==\nres")
        self.assertEqual(llegeix_article(wiki), {"resum": "L'agró (Ardea) és un ocell gros. Fa 90 cm.", "com_es": "Té el bec llarg. i les potes.", "on_viu": "A l'aigua."})
        self.assertEqual(net("a {{b {{c}} d}} e"), "a e.")

    def test_escursar(self):
        self.assertEqual(escursa("Una frase. Una altra. I encara més.", 24), "Una frase. Una altra.")
        self.assertEqual(escursa("Una frase llarguíssima sense punt", 12), "Una frase…")

    def test_nomes_fotos_lliures(self):
        info = {"mime": "image/jpeg", "thumburl": "https://x/500px-a.jpg?b", "descriptionurl": "https://commons", "extmetadata": {
            "Artist": {"value": "<a href='x'>Ona</a>"}, "LicenseShortName": {"value": "CC BY-SA 4.0"}}}
        self.assertEqual(dades_foto(info), {"foto": "https://x/500px-a.jpg", "foto_autor": "Ona", "foto_llicencia": "CC BY-SA 4.0", "foto_pagina": "https://commons"})
        for dolent in (None, {**info, "mime": "image/svg+xml"}, {**info, "extmetadata": {"LicenseShortName": {"value": "GFDL"}}}):
            self.assertEqual(dades_foto(dolent), {})


if __name__ == "__main__":
    unittest.main()
