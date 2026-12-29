import io
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

from fauna.so import LOT, MOSTRES, SEGONS, TROS, Escolta, Oient, SenseSo, ajuda, del_telefon, desa, quants_lots, talla, trossos

IBIS, MARTINET = "Threskiornis aethiopicus", "Egretta garzetta"


def gravacio(segons, freq=440, mostres=44_100, canals=2):
    """Un .wav amb un to."""
    to = (np.sin(np.arange(int(segons * mostres)) * 2 * np.pi * freq / mostres) * 16_000).astype("<i2")
    sortida = io.BytesIO()
    with wave.open(sortida, "wb") as fitxer:
        fitxer.setnchannels(canals)
        fitxer.setsampwidth(2)
        fitxer.setframerate(mostres)
        fitxer.writeframes(np.repeat(to, canals).tobytes())
    return sortida.getvalue()


class TestEnViu(unittest.TestCase):
    def test_el_que_envia_el_telefon(self):
        for ritme in (16_000, MOSTRES, 44_100, 48_000):
            with self.subTest(ritme=ritme):
                tros = del_telefon(gravacio(5, mostres=ritme, canals=1))
                self.assertEqual(tros.dtype, np.float32)
                self.assertAlmostEqual(len(tros) / MOSTRES, 5, delta=0.01)
                self.assertAlmostEqual(np.abs(np.fft.rfft(tros[:MOSTRES])).argmax(), 440, delta=1)
                self.assertAlmostEqual(float(np.abs(tros[1000:-1000]).max()), 0.49, places=1)
        self.assertGreaterEqual(len(del_telefon(gravacio(3, mostres=44_100, canals=1))), TROS)

    def test_el_que_no_ho_es(self):
        bo = gravacio(5, mostres=MOSTRES, canals=1)
        for nom, dolent in {"buit": b"", "text": b"hola" * 100, "dos canals": gravacio(5, canals=2), "massa curt": gravacio(2, canals=1),
                            "massa llarg": gravacio(11, canals=1), "massa lent": gravacio(5, mostres=8000, canals=1), "tallat": bo[:len(bo) // 2]}.items():
            with self.subTest(nom), self.assertRaises(ValueError):
                del_telefon(dolent)

    def test_un_tros_cada_segon(self):
        oient, vistos = object.__new__(Oient), []
        def mira(_, entrada):
            vistos.append(entrada["input"])
            return [np.array([[0.9, 0.2, 0.3], [0, 0, 0], [0.24, 0, 0.6]], np.float32)]
        oient.sessio, oient.noms, oient.columnes = mock.Mock(run=mira), [IBIS, MARTINET], [0, 2]
        so = np.arange(5 * MOSTRES, dtype=np.float32)
        trossos_dits = oient.en_viu(so)
        self.assertEqual([list(t) for t in trossos_dits], [[IBIS, MARTINET], [], [MARTINET]])
        self.assertEqual((vistos[0].shape, vistos[0][:, 0].tolist()), ((3, TROS), [0, MOSTRES, 2 * MOSTRES]))


class TestTrossos(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.cami = Path(carpeta.name) / "to.wav"

    def test_a_32_khz_i_un_canal(self):
        self.cami.write_bytes(gravacio(2))
        tros, = trossos(self.cami)
        self.assertEqual((tros.shape, tros.dtype), ((TROS,), np.float32))
        self.assertAlmostEqual(float(np.abs(tros).max()), 0.49, places=1)
        self.assertAlmostEqual(np.abs(np.fft.rfft(tros[:MOSTRES])).argmax(), 440, delta=1)
        self.assertEqual(np.abs(tros[int(2.1 * MOSTRES):]).max(), 0)  # la resta és silenci

    def test_no_es_perd_cap_segon(self):
        for segons, quants in ((1, 1), (3, 1), (4, 2), (9, 3), (10, 4)):
            with self.subTest(segons=segons):
                self.cami.write_bytes(gravacio(segons, mostres=MOSTRES, canals=1))
                sencer = np.concatenate(list(trossos(self.cami)))
                self.assertEqual(len(sencer), quants * TROS)
                self.assertAlmostEqual(np.count_nonzero(np.abs(sencer) > 1e-3) / MOSTRES, segons, delta=0.02 * segons)

    def test_talla_nomes_els_que_es_demanen(self):
        self.cami.write_bytes(gravacio(10))
        tots = list(trossos(self.cami))
        tallats = talla(self.cami, [2, 0, 2])
        self.assertEqual(sorted(tallats), [0, 2])
        np.testing.assert_array_equal(tallats[2], tots[2])
        self.assertEqual(talla(self.cami, []), {})

    def test_els_lots(self):
        for segons, lots in ((1, 1), (SEGONS * LOT, 1), (SEGONS * LOT + 1, 2)):
            self.cami.write_bytes(gravacio(segons, mostres=8000, canals=1))
            self.assertEqual(quants_lots(self.cami), lots)

    def test_el_que_no_es_pot_escoltar(self):
        self.cami.write_bytes(b"hola")
        with self.assertRaises(SenseSo):
            quants_lots(self.cami)

    def test_desa_el_so_i_el_dibuix(self):
        self.cami.write_bytes(gravacio(3, freq=2000))
        tros, = trossos(self.cami)
        desti = self.cami.with_name("00001_so_Hyla_0.90.wav")
        desa(tros * 0.05, desti)  # molt fluix
        copia, = trossos(desti)
        self.assertGreater(np.abs(copia).max(), 0.2)
        dibuix = np.asarray(Image.open(desti.with_suffix(".jpg")).convert("L")).mean(1)
        self.assertEqual(dibuix.shape, (480,))
        # El to de 2000 Hz és una ratlla horitzontal, més amunt de la meitat: els greus tenen més lloc.
        self.assertTrue(200 < dibuix.argmax() < 300, dibuix.argmax())
        desa(np.zeros(TROS, np.float32), self.cami)  # el silenci tampoc no falla


class TestEscolta(unittest.TestCase):
    def setUp(self):
        notes = np.array([[0.1, 0.9], [0.7, 0], [0.8, 0], [0.3, 0], [0, 0], [0.5, 0]])
        self.escolta = Escolta([IBIS, MARTINET], notes, np.array([0, 0, 0, 0, 0, 0]))
        self.amb_veu = Escolta([IBIS, MARTINET], notes, np.array([0, 0, 0.3, 0, 0, 0]))

    def test_sentides(self):
        self.assertEqual(self.escolta.sentides(), [(MARTINET, 0.9), (IBIS, 0.8)])
        self.assertEqual(self.escolta.sentides(3, 8), [(IBIS, 0.8)])
        self.assertEqual(self.escolta.sentides(-3, 2), [(MARTINET, 0.9)])
        self.assertEqual(self.escolta.sentides(12, 14), [])
        self.assertEqual(self.escolta.sentides(900, 903), [])
        self.assertEqual((self.escolta.vegades(IBIS), self.escolta.millor(IBIS)), (4, 2))

    def test_no_es_desa_mai_un_tros_on_parla_algu_ni_els_del_costat(self):
        self.assertEqual(self.escolta.per_desar(IBIS), 2)
        self.assertEqual(self.amb_veu.per_desar(IBIS), 5)
        self.assertEqual(self.amb_veu.per_desar(MARTINET), 0)
        self.assertIsNone(self.amb_veu.per_desar(IBIS, 3, 11))
        self.assertEqual(self.amb_veu.per_desar(IBIS, 14, 20), 5)
        self.assertIsNone(self.amb_veu.per_desar(IBIS, 900, 903))


class TestAjuda(unittest.TestCase):
    vots = {IBIS: 0.45, MARTINET: 0.40}

    def test_el_cant_decideix_entre_les_que_ja_es_veuen(self):
        especie, confianca = ajuda(self.vots, {MARTINET: 0.9})
        self.assertEqual(especie, MARTINET)
        self.assertGreater(confianca, 0.7)
        self.assertGreater(ajuda(self.vots, {IBIS: 0.9})[1], ajuda(self.vots, {IBIS: 0.4})[1])

    def test_el_que_no_es_veu_no_canvia_res(self):
        for sentides in ({}, {"Hyla meridionalis": 0.99}):
            especie, confianca = ajuda(self.vots, sentides)
            self.assertEqual(especie, IBIS)
            self.assertAlmostEqual(confianca, 0.45)

    def test_una_que_gairebe_no_es_veu_no_guanya_encara_que_canti(self):
        self.assertEqual(ajuda({IBIS: 0.55, MARTINET: 0.02}, {MARTINET: 0.99})[0], IBIS)


if __name__ == "__main__":
    unittest.main()
