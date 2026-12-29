import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from fauna.classificacio import CAMPS, carrega_classificacio
from fauna.identificador import carrega_llistes

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import classifica_fauna  # noqa: E402
import llista_especies  # noqa: E402

VALORS = {"origen": {"autòctona", "introduïda", "invasora", ""}, "presencia": {"tot l'any", "estival", "hivernant", "de pas", "accidental", ""},
          "social": {"gregària", "en parella", "solitària", ""}, "cria": {"en colònia", "en colònia laxa", "sola", ""}, "activitat": {"diürna", "crepuscular", "nocturna", ""}}


class TestTaula(unittest.TestCase):
    def test_la_taula_de_debo(self):
        taula, llistes = carrega_classificacio(), carrega_llistes()
        self.assertLessEqual(set(taula), {*llistes.ocells, *llistes.altres, *llistes.plantes})
        for camp, valors in VALORS.items():
            self.assertEqual({fila[camp] for fila in taula.values()}, valors)
        self.assertEqual({lloc for fila in taula.values() for lloc in fila["on_menja"].split(", ") if lloc}, set(classifica_fauna.ON_MENJA))
        ocells = set(llistes.ocells)
        self.assertFalse([e for e, fila in taula.items() if e not in ocells and (fila["activitat"] or fila["on_menja"])])
        for especie, esperat in {
            "Phoenicopterus roseus": ("autòctona", "tot l'any", "gregària", "en colònia"),
            "Hirundo rustica": ("autòctona", "estival", "gregària", "sola"),
            "Phalacrocorax carbo": ("autòctona", "hivernant", "gregària", "en colònia"),
            "Pandion haliaetus": ("autòctona", "de pas", "gregària", "sola"),
            "Threskiornis aethiopicus": ("invasora", "", "", ""),
            "Pelophylax perezi": ("autòctona", "", "", ""),
            "Dreissena polymorpha": ("invasora", "", "", ""), "Magallana gigas": ("introduïda", "", "", ""),
            "Pontederia crassipes": ("invasora", "", "", ""), "Phragmites australis": ("autòctona", "", "", ""),
        }.items():
            with self.subTest(especie=especie):
                self.assertEqual(tuple(taula[especie].values())[:4], esperat)
        # Totes les vigilades de l'Ebre són invasores.
        self.assertEqual({taula[e]["origen"] for e in llistes.vigilats}, {"invasora"})

    def test_els_habits(self):
        """RF-45. Hi ha noms que han canviat de gènere, i coses que la taula d'origen diu malament."""
        taula = carrega_classificacio()
        for especie, esperat in {
            "Ardea alba": ("diürna", "a l'aigua, a terra"), "Tyto alba": ("nocturna", "a terra"), "Apus apus": ("diürna", "volant"),
            "Nycticorax nycticorax": ("crepuscular", "a l'aigua, a terra"), "Hirundo rustica": ("diürna", "volant"),
            "Merops apiaster": ("diürna", "volant"), "Gallus gallus": ("diürna", "a terra"), "Curruca iberiae": ("", ""),
        }.items():
            with self.subTest(especie=especie):
                self.assertEqual((taula[especie]["activitat"], taula[especie]["on_menja"]), esperat)


class TestDocuments(unittest.TestCase):
    def llegeix(self, funcio, text, nom="Ocells.pdf"):
        with mock.patch.object(classifica_fauna, "text", lambda *_: text):
            return funcio(Path(nom))

    def test_l_origen_pot_comencar_a_la_linia_de_sobre(self):
        text = """Família    Espècie
Punctidae  Paralaoma servilis          Exòtica    DD
           Phasianus colchicus ssp.    Faisà  Autòctona
                                       Al·lòctona
Columbidae Columba livia livia         Colom  (assilvestrada;
                                       establerta)
Sturnidae  Sturnus vulgaris            Estornell
Colidae    Colus (Colus) jeffreysianus Alòctona   Atlàntic nord"""
        self.assertEqual(self.llegeix(classifica_fauna.origens, text), {
            "Paralaoma servilis": "introduïda", "Phasianus colchicus": "autòctona", "Columba livia": "introduïda",
            "Colus jeffreysianus": "introduïda"})
        self.assertEqual(self.llegeix(classifica_fauna.origens, text, "Vertebrats_peixos_marins-c1.pdf")["Sturnus vulgaris"], "autòctona")

    def test_l_estatus_del_parc(self):
        text = """Anas crecca crecca Xarxet Teal Ab, W & P / Ac, BR & NbS A
Motacilla flava iberiae Cuereta Ab, P / U, BS / R, W A
Motacilla flava flava Cuereta C, P A
Anser indicus (monotípica) Oca índia Goose Ac, P D
Cygnus olor (monotípica)\t\t Ac Ac\t A"""
        estatus, soles = self.llegeix(classifica_fauna.estatus_parc, text)
        self.assertEqual(estatus["Motacilla flava"], {"P": 5, "BS": 3, "W": 1})
        self.assertEqual({e: classifica_fauna.presencia(q) for e, q in estatus.items()},
                         {"Anas crecca": "hivernant", "Motacilla flava": "estival", "Anser indicus": "accidental"})
        self.assertEqual(soles, {"Anas crecca", "Motacilla flava"})

    def test_quan_hi_es(self):
        for estatus, esperat in (({"BR": 2, "P": 3}, "tot l'any"), ({"BS": 4, "W": 3}, "tot l'any"), ({"P": 1, "W": 0}, "de pas"),
                                 ({"NbS": 2, "P": 1}, "estival"), ({"W": 0}, "accidental")):
            with self.subTest(estatus=estatus):
                self.assertEqual(classifica_fauna.presencia(estatus), esperat)


class TestCarrega(unittest.TestCase):
    def test_el_que_no_se_sap_es_buit(self):
        with TemporaryDirectory() as carpeta:
            cami = Path(carpeta) / "c.csv"
            cami.write_text("especie,origen,presencia,social,cria\nBufo bufo,autòctona,,,\n", encoding="utf-8")
            self.assertEqual(carrega_classificacio(cami), {"Bufo bufo": {"origen": "autòctona", "presencia": "", "social": "", "cria": ""}})


class TestLlista(unittest.TestCase):
    def test_els_fossils_no_hi_compten(self):
        """Una espècie de la qual només hi ha fòssils no surt a la llista; d'una altra, només se'n resten els fòssils."""
        def compta(zona, clau, **filtres):
            return {1: 1, 2: 3} if filtres.get("datasetKey") else {1: 1, 2: 5} if not filtres else {2: 1}
        with (TemporaryDirectory() as carpeta, mock.patch.object(llista_especies, "SORTIDA", Path(carpeta) / "o.csv"),
              mock.patch.object(llista_especies, "GRUPS", {"mamífer": [359]}), mock.patch.object(llista_especies, "compta_per_especie", compta),
              mock.patch.object(llista_especies, "nom_cientific", str), mock.patch("builtins.print")):
            llista_especies.escriu_altres("delta")
            files = (Path(carpeta) / "altres_delta.csv").read_text(encoding="utf-8").splitlines()[1:]
        self.assertEqual(files, ["2,2,mamífer,2,1" + ",1" * 12])
