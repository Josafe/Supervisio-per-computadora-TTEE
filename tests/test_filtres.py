import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fauna import filtres, revisio
from fauna.filtres import (DESCARTAT, REGISTRAT, Filtres, Regla, decideix, decideix_objecte, es_dins,
                           es_dins_de_l_horari, per_que_descarta)
from fauna.revisio import OBJECTE

MIDA = (1000, 500)
ESQUERRA = [[0, 0], [0.5, 0], [0.5, 1], [0, 1]]


def classifica_falsa(especie, mes, confianca, llista, confianca_minima=0.6, minim_recents=10):
    if confianca < confianca_minima:
        return "dubtosa"
    return "habitual" if llista.get(especie, {}).get("recents", 0) >= minim_recents else "inesperada"


def descarta(caixa, confianca, filtres, tipus="ocell", **quan):
    return per_que_descarta(tipus, caixa, confianca, MIDA, filtres, **quan)


def ocell(**regla):
    return Filtres(objectes={"ocell": Regla("identifica", **{"confianca": 0.3, **regla})}, zones={"llacuna": ESQUERRA})


class TestCaixa(unittest.TestCase):
    def test_per_defecte_nomes_mira_el_detector(self):
        self.assertIsNone(descarta((0, 0, 5, 5), 0.3, Filtres()))
        self.assertIn("segur", descarta((0, 0, 5, 5), 0.29, Filtres()))

    def test_mida(self):
        f = ocell(mida_minima=0.01, mida_maxima=0.02)  # de 5.000 a 10.000 píxels
        self.assertIsNone(descarta((0, 0, 100, 50), 0.9, f))
        self.assertEqual(descarta((0, 0, 100, 49), 0.9, f), "massa petit")
        self.assertIsNone(descarta((0, 0, 100, 100), 0.9, f))
        self.assertEqual(descarta((0, 0, 100, 101), 0.9, f), "massa gran")

    def test_zona_mira_el_centre_de_l_ocell(self):
        f = ocell(zones=["llacuna"])
        self.assertIsNone(descarta((400, 100, 580, 200), 0.9, f))
        self.assertEqual(descarta((420, 100, 600, 200), 0.9, f), "fora de la zona")

    def test_la_zona_exclosa_guanya(self):
        f = Filtres(objectes={"ocell": Regla("identifica", zones=["llacuna"], zones_fora=["cami"])},
                    zones={"llacuna": ESQUERRA, "cami": [[0, 0], [0.2, 0], [0.2, 1], [0, 1]]})
        self.assertIsNone(descarta((300, 100, 400, 200), 0.9, f))
        self.assertIn("cami", descarta((50, 100, 150, 200), 0.9, f))

    def test_zona_amb_forma_de_l(self):
        ela = [[0, 0], [1, 0], [1, 0.5], [0.5, 0.5], [0.5, 1], [0, 1]]
        self.assertTrue(es_dins((0.25, 0.75), ela))
        self.assertTrue(es_dins((0.75, 0.25), ela))
        self.assertFalse(es_dins((0.75, 0.75), ela))


class TestObjectes(unittest.TestCase):
    GOS = Filtres(objectes={"gos": Regla("avisa", mesos=[4, 5, 6], hores=[22, 6])})

    def test_per_defecte_nomes_es_miren_els_ocells(self):
        self.assertIn("no es mira", descarta((0, 0, 50, 50), 0.9, Filtres(), "gos"))
        self.assertIn("no es mira", descarta((0, 0, 50, 50), 0.9, Filtres(objectes={"ocell": Regla("ignora")})))

    def test_una_regla_per_a_un_altre_objecte_no_treu_els_ocells(self):
        self.assertIsNone(descarta((0, 0, 50, 50), 0.3, self.GOS))

    def test_mesos_i_hores(self):
        for mes, hora, passa in ((5, 23, True), (5, 0, True), (5, 5, True), (5, 6, False), (5, 21, False),
                                 (5, 22, True), (7, 23, False), (None, 23, True), (5, None, True), (None, None, True)):
            with self.subTest(mes=mes, hora=hora):
                motiu = descarta((0, 0, 50, 50), 0.9, self.GOS, "gos", mes=mes, hora=hora)
                self.assertEqual(motiu is None, passa, motiu)

    def test_l_hora_final_no_hi_entra(self):
        self.assertEqual([h for h in range(24) if es_dins_de_l_horari(h, [8, 11])], [8, 9, 10])

    def test_accio(self):
        f = Filtres(objectes={"gos": Regla("avisa"), "barca": Regla("registra")})
        self.assertEqual([decideix_objecte(t, f) for t in ("gos", "barca", "gat")], [OBJECTE, REGISTRAT, DESCARTAT])

    def test_llindar_del_detector(self):
        self.assertEqual(Filtres().llindar(), 0.2)  # el de tapar persones
        self.assertEqual(Filtres(objectes={"gos": Regla("avisa", confianca=0.15)}).llindar(), 0.15)
        self.assertEqual(Filtres(objectes={"gos": Regla("ignora", confianca=0.05)}).llindar(), 0.2)


@mock.patch.object(revisio, "classifica", classifica_falsa)
class TestDecideix(unittest.TestCase):
    def test_els_llindars_arriben_a_classifica(self):
        llista = {"rara": {"recents": 5}}
        self.assertEqual(decideix("rara", 5, 0.7, Filtres(), llista, set()), "inesperada")
        self.assertEqual(decideix("rara", 5, 0.7, Filtres(minim_recents=5), llista, set()), "habitual")
        self.assertEqual(decideix("rara", 5, 0.7, Filtres(confianca_minima=0.8), llista, set()), "dubtosa")

    def test_especies_vigilades_i_ignorades(self):
        llista = {"gavina": {"recents": 50}}
        self.assertEqual(decideix("gavina", 5, 0.9, Filtres(vigilades=["gavina"]), llista, set()), "vigilada")
        self.assertEqual(decideix("gavina", 5, 0.9, Filtres(ignorades=["gavina"]), llista, set()), DESCARTAT)


class TestQueMira(unittest.TestCase):
    """RF-23: ocells o tots els animals, mai les dues coses alhora."""

    def test_per_defecte_ocells(self):
        self.assertEqual((Filtres().es_mira("ocell"), Filtres().es_mira("animal")), (True, False))
        # Encara que la regla hi sigui, d'un cop que es van mirar tots.
        self.assertFalse(Filtres(objectes={"animal": Regla("identifica")}).es_mira("animal"))

    def test_tots_els_animals(self):
        f = Filtres(mira="animals", objectes={"gos": Regla("avisa")})
        self.assertEqual([f.es_mira(t) for t in ("ocell", "animal", "gos", "gat")], [False, True, True, False])
        self.assertFalse(Filtres(mira="animals", objectes={"animal": Regla("ignora")}).es_mira("animal"))

    def test_valors_dolents(self):
        for dades in ({"mira": "tot"}, {"mira": None}, {"objectes": {"animal": {"accio": "avisa"}}}):
            with self.subTest(dades=dades), self.assertRaises(ValueError):
                Filtres.de_dades(dades)


class TestDesar(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = Path(carpeta.name)
        canvi = mock.patch.object(filtres, "CARPETA", self.carpeta)
        canvi.start()
        self.addCleanup(canvi.stop)

    def test_desar_i_carregar(self):
        f = Filtres(objectes={"gos": Regla("avisa", zones=["riba"], mesos=[5])}, zones={"riba": ESQUERRA},
                    linia=[0, 0, 1, 1], ignorades=["Anas platyrhynchos"], minim_recents=3)
        filtres.desa("llacuna-1", f)
        self.assertEqual(filtres.carrega("llacuna-1"), f)
        self.assertEqual(filtres.desats(), ["general", "llacuna-1"])

    def test_general_existeix_sempre_i_la_resta_no(self):
        self.assertEqual(filtres.carrega(), Filtres())
        with self.assertRaises(FileNotFoundError):
            filtres.carrega("no-hi-es")

    def test_noms_que_sortirien_de_la_carpeta(self):
        for nom in ("../fora", "a/b", "a\\b", "", "C:x", "nom.json"):
            with self.subTest(nom=nom), self.assertRaises(ValueError):
                filtres.desa(nom, Filtres())

    def test_fitxer_amb_valors_dolents(self):
        for dades in ({"confianca_minima": 2}, {"confianca_minima": "0.5"}, {"confianca_minima": float("nan")},
                      {"zones": {"a": [[0, 0], [1, 1]]}}, {"zones": {"a": [[0, 0], [1, 1], [2, 0]]}}, {"linia": [0, 1]},
                      {"zones": {"<b>": ESQUERRA}}, {"zones": []}, {"objectes": []}, {"objectes": {"gos": 1}},
                      {"objectes": {"drac": {}}}, {"objectes": {"gos": {"inventat": 1}}},
                      {"objectes": {"gos": {"accio": "identifica"}}}, {"objectes": {"ocell": {"accio": "avisa"}}},
                      {"objectes": {"persona": {"accio": "avisa"}}}, {"objectes": {"gos": {"zones": ["no-hi-es"]}}},
                      {"objectes": {"gos": {"mida_minima": 0.5, "mida_maxima": 0.1}}},
                      {"objectes": {"gos": {"mesos": [13]}}}, {"objectes": {"gos": {"hores": [8]}}},
                      {"objectes": {"gos": {"hores": [8, 24]}}}, {"objectes": {"gos": {"hores": [8, 8]}}},
                      {"objectes": {"gos": {"segons_minims": -1}}}, {"objectes": {"gos": {"accio": []}}},
                      {"zones": {"a": ESQUERRA}, "objectes": {"gos": {"zones": ["a"], "zones_fora": ["a"]}}},
                      {"minim_recents": -1}, {"minim_recents": 1.5}, {"inventat": 1}, [],
                      {"vigilades": ["a"], "ignorades": ["a"]}):
            (self.carpeta / "x.json").write_text(json.dumps(dades), encoding="utf-8")
            with self.subTest(dades=dades), self.assertRaises(ValueError):
                filtres.carrega("x")


if __name__ == "__main__":
    unittest.main()
