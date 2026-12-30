"""Què es dona per bo, on s'acosta i què desa una càmera que recorre el paisatge (RF-51)."""
import unittest
from datetime import datetime
from threading import Event
from unittest import mock

from PIL import Image

from fauna.filtres import Filtres
from fauna.guaita import COSTAT, SOLAPEN, Guaita, Patrulla
from fauna.persones import GRIS
from fauna.ptz import NoEsMou
from fauna.recorregut import Mirada, Optica, Recorregut
from tests.test_api import ProvaAPI

MIRADA = Mirada(0, -3, 20)
LLISTA = {"Ardea alba": {"recents": 3}, "Sus scrofa": {"grup": "animal"}, "Nymphaea alba": {"grup": "planta"}, "Ulva lactuca": {"grup": "alga"}}


def recorregut(**mes):
    return Recorregut(Optica(), [MIRADA, Mirada(10, -3, 20)], **mes)


class Models:
    """Fa de tots els models: trobats és [(tipus, llarg en píxels, espècie, seguretat)]."""

    def __init__(self, *trobats):
        self.trobats, self.detector, self.identificador, self.trossos = trobats, self, self, None

    def jutgen(self, _):
        return LLISTA, set()

    def deteccions(self, imatge, costat, solapen, llindar):
        self.trossos = costat, solapen
        assert llindar <= 0.2  # la gent s'ha de trobar encara que sigui poc segura
        return [(tipus, (100 * i, 500, 100 * i + llarg, 500 + llarg / 2), 0.5) for i, (tipus, llarg, *_) in enumerate(self.trobats)]

    def identifica(self, retalls, plantes):
        assert plantes and all(r.width == r.height for r in retalls)
        return [[(especie, seguretat), ("Egretta garzetta", 0.1)] for tipus, _, especie, seguretat in self.trobats if tipus not in ("persona", "cotxe")]


class TestGuaita(unittest.TestCase):
    def mira(self, *trobats, mirada=MIRADA, a_prop=False, **cap_on):
        noms, models = [], Models(*trobats)
        imatge = lambda: Image.new("RGB", (1920, 1080))  # noqa: E731
        dubtes = Guaita(models, imatge, recorregut(**cap_on), lambda m, i, gent, objectes: noms.extend((m, o["propostes"][0][0]) for o in objectes)).mira(mirada, a_prop)
        self.assertEqual(models.trossos, (COSTAT, SOLAPEN))
        return [especie for m, especie in noms if m == mirada], dubtes

    def test_gros_i_segur_es_dona_per_bo_i_no_cal_acostar_s_hi(self):
        self.assertEqual(self.mira(("ocell", 60, "Ardea alba", 0.9)), (["Ardea alba"], []))

    def test_petit_o_dubtos_s_hi_ha_d_acostar(self):
        for llarg, seguretat in ((30, 0.99), (60, 0.6)):
            noms, dubtes = self.mira(("ocell", llarg, "Ardea alba", seguretat))
            self.assertEqual((noms, len(dubtes)), ([], 1))
        self.assertEqual(dubtes[0], (0, 500 / 1080, 60 / 1920, 530 / 1080))  # de 0 a 1, com vol el recorregut

    def test_una_planta_segura_no_fa_perdre_temps_pero_una_de_dubtosa_si(self):
        self.assertEqual(self.mira(("ocell", 60, "Nymphaea alba", 0.9), ("ocell", 60, "Ulva lactuca", 0.6)), ([], []))
        noms, dubtes = self.mira(("ocell", 60, "Nymphaea alba", 0.4))
        self.assertEqual((noms, len(dubtes)), ([], 1))

    def test_no_diu_res_de_la_gent_i_un_animal_pot_sortir_amb_un_altre_tipus(self):
        self.assertEqual(self.mira(("persona", 200, "", 0), ("cotxe", 200, "", 0), ("vaca", 90, "Sus scrofa", 0.95)), (["Sus scrofa"], []))

    def test_si_no_hi_ha_res(self):
        self.assertEqual(self.mira(), ([], []))
        self.assertEqual(Guaita(Models(), lambda: None, recorregut(), None).mira(MIRADA, False), [])  # no arriba vídeo

    def test_el_dubte_que_ja_no_es_pot_veure_millor_es_diu(self):
        gran = "ocell", 60, "Ardea alba", 0.6
        self.assertEqual(self.mira(gran, mirada=Mirada(0, -3, 120)), (["Ardea alba"], []))  # ja té tot el zoom
        self.assertEqual(self.mira(gran, vetades=[(-6, -4, -3.5, -2)]), (["Ardea alba"], []))  # acostar-s'hi ensenyaria una casa
        self.assertEqual(self.mira(("ocell", 30, "Ardea alba", 0.6), mirada=Mirada(0, -3, 120)), ([], []))  # ni una persona no el coneixeria


class TestPatrulla(ProvaAPI):
    """Amb la base de dades de veritat i models falsos: un ocell a dalt a l'esquerra i una persona a la dreta."""

    def setUp(self):
        super().setUp()
        self.ara, self.avisos = 0, []
        self.treballador.avisa = lambda analisi, files: self.avisos.append([f["proposada"] for f in files])
        self.camera = self.bd.crea_camera("Mirador", Filtres())
        models = self.treballador.models()
        self.detector, self.identificador = models.detector, models.identificador
        self.detector.deteccions = lambda imatge, *_: [("ocell", (900, 500, 1020, 560), 0.9), ("persona", (1000, 400, 1100, 700), 0.25)]
        self.patrulla = Patrulla(self.treballador, self.camera, None, lambda: Image.new("RGB", (1920, 1080), "white"), recorregut(), lambda: self.ara)

    def mira(self, especie, seguretat, mirada=MIRADA):
        self.identificador.junts = [(especie, seguretat), ("Egretta garzetta", 0.05)]
        return self.patrulla.guaita.mira(mirada, True)

    def test_una_invasora_avisa_i_queda_desada_amb_la_gent_tapada(self):
        self.mira("Threskiornis aethiopicus", 0.95)
        total, (objecte,) = self.bd.objectes(camera=self.camera)
        self.assertEqual((total, objecte["proposada"], objecte["resultat"], objecte["caixa"]), (1, "Threskiornis aethiopicus", "vigilada", [900, 500, 1020, 560]))
        self.assertEqual(self.avisos, [["Threskiornis aethiopicus"]])
        carpeta, retall = self.bd.retall(objecte["id"])
        with Image.open(self.treballador.resultats / carpeta / retall) as imatge:
            dreta = imatge.convert("RGB").getpixel((imatge.width - 5, imatge.height // 2))
        self.assertTrue(all(abs(a - b) < 9 for a, b in zip(dreta, GRIS)), dreta)
        self.assertEqual(self.bd.analisi(objecte["analisi"])["estat"], "feta")

    def test_el_dubtos_va_a_repas(self):
        self.mira("Threskiornis aethiopicus", 0.7)
        (cas,), = self.bd.casos()[2]
        self.assertEqual((cas["resultat"], cas["te_retall"], self.avisos), ("dubtosa", True, [["Threskiornis aethiopicus"]]))

    def test_si_no_s_ha_mogut_no_es_repeteix_a_cada_volta(self):
        for self.ara in (0, 1200, 3500):
            self.mira("Threskiornis aethiopicus", 0.95)
            self.mira("Ardea alba", 0.5)  # un dubte on ja se sap què hi ha
        self.assertEqual(self.bd.objectes()[0], 1)
        with mock.patch.object(self.bd, "_repetides", lambda *_: []):  # la mateixa espècie en un altre lloc, i al cap d'una hora
            self.mira("Threskiornis aethiopicus", 0.95, Mirada(40, -3, 20))
            self.ara = 3700
            self.mira("Threskiornis aethiopicus", 0.95)
        self.assertEqual(self.bd.objectes()[0], 3)

    def test_un_dubte_no_torna_si_espera_o_si_ja_s_ha_dit_que_no_es_res(self):
        hora, dia = 3600, 24 * 3600

        def quants(quan, especie="Ardea alba", seguretat=0.5):
            self.ara = quan
            with mock.patch.object(self.bd, "_repetides", lambda *_: []):
                self.mira(especie, seguretat)
            return self.bd.objectes()[0]
        self.assertEqual([quants(0), quants(2 * hora), quants(30 * hora)], [1, 1, 1])  # encara espera a Repàs
        cas = self.bd.objectes()[1][0]["id"]
        self.bd.apunta([(cas, "no_ocell", "", "no_ocell")])
        self.assertEqual([quants(32 * hora), quants(53 * hora)], [1, 1])
        self.assertEqual(quants(53 * hora, "Threskiornis aethiopicus", 0.95), 2)  # però un animal clar, sí
        self.patrulla.dits.pop()
        self.assertEqual(quants(30 * hora + dia + hora), 3)  # l'endemà es torna a preguntar

    def test_un_dubte_que_era_un_animal_es_pot_tornar_a_preguntar(self):
        for veredicte, total in (("no_se", 2), ("confirmada", 3)):
            with mock.patch.object(self.bd, "_repetides", lambda *_: []):
                self.mira("Ardea alba", 0.5)
                self.bd.apunta([(self.bd.objectes(repassat=False)[1][0]["id"], veredicte, "Ardea alba", "habitual")])
                self.ara += 3700
                self.mira("Ardea alba", 0.5)
            self.assertEqual(self.bd.objectes()[0], total)

    def test_la_repeticio_d_un_cas_obert_no_deixa_res(self):
        self.mira("Threskiornis aethiopicus", 0.95)
        self.mira("Threskiornis aethiopicus", 0.95, Mirada(40, -3, 20))
        total, (objecte,) = self.bd.objectes()
        self.assertEqual((total, objecte["repeticions"], self.bd.analisis(directe=True)[0], len(self.avisos)), (1, 1, 1, 1))
        self.assertEqual(len(list(self.treballador.resultats.glob("analisi_*"))), 1)

    def test_si_nomes_busca_ocells_la_resta_no_compta(self):
        self.identificador.junts = [("Sus scrofa", 0.95), ("Rattus norvegicus", 0.01)]
        with mock.patch.object(self.treballador.models(), "jutgen", lambda _: ({"Sus scrofa": {"grup": "animal", "recents": 50}, "Rattus norvegicus": {"grup": "animal"}}, set())):
            self.patrulla.guaita.mira(MIRADA, True)
        self.assertEqual(self.bd.objectes()[0], 0)

    def test_si_falla_en_desar_no_en_queda_res(self):
        with mock.patch.object(self.bd, "acaba", side_effect=RuntimeError("prova")), self.assertRaises(RuntimeError):
            self.mira("Threskiornis aethiopicus", 0.95)
        self.assertEqual((self.bd.analisis(directe=True)[0], list(self.treballador.resultats.glob("analisi_*"))), (0, []))

    def test_fora_de_l_horari_no_mira(self):
        plega, mirades = Event(), []
        hora = datetime.now().hour
        self.bd.canvia_camera(self.camera, filtres=Filtres.de_dades({"objectes": {"ocell": {"accio": "identifica", "hores": [(hora + 2) % 24, (hora + 3) % 24]}}}))
        camera = mock.Mock(espera=lambda *_: mirades.append(1) or len(mirades) < 3 or plega.set() or True)
        self.patrulla.camera, self.patrulla.guaita.mira = camera, mock.Mock(return_value=[])
        with mock.patch.object(plega, "wait"):
            self.patrulla.engega(plega)
        self.patrulla.guaita.mira.assert_not_called()

    def test_si_la_camera_no_contesta_ho_torna_a_provar(self):
        plega, intents = Event(), []

        def mou(_):
            intents.append(1)
            if len(intents) == 2:
                plega.set()
            raise NoEsMou("la càmera no contesta")
        self.patrulla.camera = mock.Mock(mou=mou)
        with mock.patch.object(plega, "wait"), self.assertLogs("fauna", "WARNING"):
            self.patrulla.engega(plega)
        self.assertEqual(len(intents), 2)


if __name__ == "__main__":
    unittest.main()
