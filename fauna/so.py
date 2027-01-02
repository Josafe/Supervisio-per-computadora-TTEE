"""Diu quins animals se senten en una gravació o en un vídeo, amb BirdNET+ 3.0.1 (RF-24).

El so es mira a trossos de 3 segons, sense carregar-lo mai sencer: una nit de gravació no cabria a la memòria.
"""
import csv
import io
import os
import wave
from pathlib import Path

import av
import cv2
import numpy as np
from PIL import Image

MODEL = Path(__file__).resolve().parent.parent / "models" / "birdnet"
NOM = "BirdNET+ 3.0.1"
CANT = "cant"  # el tipus d'un animal que s'ha sentit, al costat dels que es veuen
MOSTRES = 32_000  # per segon: amb què es va entrenar
SEGONS = 3
TROS = SEGONS * MOSTRES
LOT = 16
MINIM = 0.25  # per sota, no s'apunta
PERSONA = "Homo sapiens"
VEU = 0.02  # tan baix perquè un cant fort amaga la veu (docs/resultats.md, 21)
NUCLIS = 8  # amb tots els de l'ordinador va més a poc a poc (docs/resultats.md, 65)
UN_ALTRE = 0.2  # com de possible és que el que canta no sigui el que es veu (docs/resultats.md, 21)


MAXIM_VIU = 10  # segons que es poden enviar de cop a la prova en viu


class SenseSo(Exception):
    pass


def hi_es():
    return (MODEL / "model.onnx").exists()


def _obre(cami):
    try:
        fitxer = av.open(str(cami))
    except (av.error.FFmpegError, OSError) as error:
        raise SenseSo("no es pot obrir la gravació") from error
    if not fitxer.streams.audio:
        fitxer.close()
        raise SenseSo("aquest fitxer no té so")
    return fitxer


def quants_lots(cami):
    """Quants cops cridarà «avanca» qui l'escolti, més o menys. Un SenseSo si no es pot escoltar."""
    with _obre(cami) as fitxer:
        segons = (fitxer.duration or 0) / av.time_base
    return max(1, int(np.ceil(segons / SEGONS / LOT)))


def trossos(cami):
    """Els trossos de 3 segons, en un sol canal. L'últim s'omple amb silenci."""
    # Els canals s'ajunten aquí, fent-ne la mitjana: FFmpeg en pujaria el volum.
    canvia = av.AudioResampler(format="fltp", rate=MOSTRES)
    queda = np.zeros(0, np.float32)

    def quadres(fitxer):
        try:
            for paquet in fitxer.demux(audio=0):
                try:
                    yield from paquet.decode()
                except av.error.InvalidDataError:  # un paquet malmès no fa perdre la resta
                    continue
        except av.error.FFmpegError:  # tallat: val el que s'ha pogut llegir
            pass
        yield None  # el que li queda a dins al conversor

    with _obre(cami) as fitxer:
        for quadre in quadres(fitxer):
            queda = np.concatenate([queda, *(q.to_ndarray().mean(0) for q in canvia.resample(quadre))])
            while len(queda) >= TROS:
                yield queda[:TROS]
                queda = queda[TROS:]
    if len(queda):
        yield np.pad(queda, (0, TROS - len(queda)))


def talla(cami, quins):
    """{número de tros: el seu so}."""
    quins = set(quins)
    return {i: tros for i, tros in enumerate(trossos(cami)) if i in quins} if quins else {}


class Escolta:
    """El que se sent en un fitxer. notes: una fila per tros i una columna per espècie. veus: la de persona."""

    def __init__(self, noms, notes, veus):
        self.noms, self.notes = noms, notes
        parla = np.pad(veus >= VEU, 1)
        self.parla = parla[:-2] | parla[1:-1] | parla[2:]  # també el tros d'abans i el de després

    def _files(self, des_de, fins_a):
        return slice(max(0, int(des_de // SEGONS)), None if fins_a is None else max(0, int(fins_a // SEGONS)) + 1)

    def sentides(self, des_de=0, fins_a=None):
        """[(espècie, seguretat)] entre dos moments, de més segura a menys."""
        notes = self.notes[self._files(des_de, fins_a)]
        if not len(notes):
            return []
        maxims = notes.max(0)
        return [(self.noms[k], float(maxims[k])) for k in np.argsort(-maxims) if maxims[k] >= MINIM]

    def vegades(self, especie):
        return int((self.notes[:, self.noms.index(especie)] >= MINIM).sum())

    def millor(self, especie):
        """El tros on se sent més clar."""
        return int(self.notes[:, self.noms.index(especie)].argmax())

    def per_desar(self, especie, des_de=0, fins_a=None):
        """El tros més clar on no parla ningú, o None: el so d'una persona no es desa (RF-24)."""
        files = self._files(des_de, fins_a)
        notes = np.where(self.parla[files], 0, self.notes[files][:, self.noms.index(especie)])
        return files.start + int(notes.argmax()) if len(notes) and notes.max() >= MINIM else None


class Oient:
    def __init__(self, noms):
        """noms: les espècies que interessen. Les que el model no coneix no se sentiran mai."""
        import onnxruntime  # triga a carregar: només quan cal

        opcions = onnxruntime.SessionOptions()
        opcions.intra_op_num_threads = min(NUCLIS, os.cpu_count() or 1)
        self.sessio = onnxruntime.InferenceSession(MODEL / "model.onnx", opcions, providers=["CPUExecutionProvider"])
        with (MODEL / "noms.csv").open(encoding="utf-8-sig", newline="") as fitxer:
            columna = {fila["scientific_name"]: i for i, fila in enumerate(csv.DictReader(fitxer))}
        self.noms = [nom for nom in noms if nom in columna and nom != PERSONA]
        self.columnes, self.persona = [columna[nom] for nom in self.noms], columna[PERSONA]

    def en_viu(self, tros):
        """Què se sent en cada 3 segons d'un tros, començant cada segon: [{espècie: seguretat}], a partir de MINIM (RF-48).

        No es neteja el so abans: treure'n els greus o el soroll de fons fa que se sentin menys animals (docs/resultats.md, 44).
        """
        inicis = range(0, len(tros) - TROS + 1, MOSTRES)
        notes = self.sessio.run(["predictions"], {"input": np.stack([tros[i:i + TROS] for i in inicis])})[0][:, self.columnes]
        return [{self.noms[k]: float(fila[k]) for k in np.argsort(-fila) if fila[k] >= MINIM} for fila in notes]

    def escolta(self, cami, avanca=lambda: None):
        """avanca: es crida un cop cada LOT trossos."""
        notes, veus, lot = [np.zeros((0, len(self.noms)), np.float32)], [np.zeros(0, np.float32)], []

        def mira():
            totes = self.sessio.run(["predictions"], {"input": np.stack(lot)})[0]
            notes.append(totes[:, self.columnes])
            veus.append(totes[:, self.persona])
            lot.clear()
            avanca()

        for tros in trossos(cami):
            lot.append(tros)
            if len(lot) == LOT:
                mira()
        if lot:
            mira()
        if len(notes) == 1:
            raise SenseSo("la gravació és buida o està malmesa")
        return Escolta(self.noms, np.concatenate(notes), np.concatenate(veus))


def ajuda(vots, sentides):
    """Quina espècie és un ocell que es veu, sabent també què se sent. Retorna (espècie, seguretat).

    vots: {espècie: seguretat} segons la imatge. sentides: {espècie: seguretat} segons el so.
    Només tria entre les que ja proposa la imatge: el so d'un altre ocell no pot canviar el que es veu.
    Cada una pesa pel que es veu i pel que se sent. UN_ALTRE és el que val no sentir-la: un ocell pot
    estar callat, i el que canta pot no sortir a la imatge.
    """
    pes = {especie: vist * (sentides.get(especie, 0) + UN_ALTRE) for especie, vist in vots.items()}
    cap = max(0, 1 - sum(vots.values())) * UN_ALTRE  # el que la imatge reparteix entre totes les altres
    especie = max(pes, key=pes.get)
    return especie, pes[especie] / (sum(pes.values()) + cap)


def del_telefon(dades):
    """El so d'un WAV que arriba de la prova en viu, a MOSTRES per segon (RF-48). Un ValueError si no és el que envia la pantalla.

    Es llegeix sense FFmpeg: ho pot enviar qualsevol convidat, i com menys codi ho toqui, millor.
    """
    try:
        with wave.open(io.BytesIO(dades)) as fitxer:
            canals, mida, ritme, quantes = fitxer.getnchannels(), fitxer.getsampwidth(), fitxer.getframerate(), fitxer.getnframes()
            if (canals, mida) != (1, 2) or not 16_000 <= ritme <= 48_000 or not SEGONS * ritme <= quantes <= MAXIM_VIU * ritme:
                raise ValueError("el so no té la mida o el format que toca")
            tros = np.frombuffer(fitxer.readframes(quantes), "<i2").astype(np.float32) / 32768
    except (wave.Error, EOFError) as error:
        raise ValueError("no és una gravació") from error
    if len(tros) < SEGONS * ritme:  # deia que n'hi havia més
        raise ValueError("la gravació és tallada")
    if ritme == MOSTRES:
        return tros
    quadre = av.AudioFrame.from_ndarray(tros[None], format="fltp", layout="mono")
    quadre.sample_rate = ritme
    canvia = av.AudioResampler(format="fltp", layout="mono", rate=MOSTRES)
    tros = np.concatenate([q.to_ndarray()[0] for quin in (quadre, None) for q in canvia.resample(quin)])
    return np.pad(tros, (0, max(0, TROS - len(tros))))  # el conversor en pot perdre un pessic


def desa(tros, cami, dibuix=True):
    """Desa el so (.wav) i, al costat, el seu dibuix (.jpg), que és el que es veu a les pantalles."""
    with wave.open(str(cami), "wb") as fitxer:
        fitxer.setnchannels(1)
        fitxer.setsampwidth(2)
        fitxer.setframerate(MOSTRES)
        fort = np.abs(tros).max()
        # Un cant fluix de lluny gairebé no se sentiria: es puja fins a mig volum, com a molt deu cops.
        fitxer.writeframes((tros * min(10, 0.5 / fort if fort else 1) * 32767).astype("<i2").tobytes())
    if dibuix:
        dibuixa(tros).save(cami.with_name(cami.name.removesuffix(".wav") + ".jpg"), quality=88)


def dibuixa(tros, mida=(640, 480)):
    """L'espectrograma: el temps d'esquerra a dreta i els sons aguts a dalt."""
    amplada, alcada = mida
    finestra, salt = 1024, (TROS - 1024) // (amplada - 1)
    quadres = np.lib.stride_tricks.sliding_window_view(tros, finestra)[::salt][:amplada] * np.hanning(finestra)
    potencia = 20 * np.log10(np.abs(np.fft.rfft(quadres)).T + 1e-6)
    mel = np.linspace(2595 * np.log10(1 + 14_000 / 700), 2595 * np.log10(1 + 60 / 700), alcada)  # els greus, amb més lloc
    files = 700 * (10 ** (mel / 2595) - 1) * finestra / MOSTRES
    potencia = potencia[np.round(files).astype(int)]
    baix, alt = np.percentile(potencia, (20, 99.8))
    gris = (np.clip((potencia - baix) / max(alt - baix, 1e-6), 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(cv2.applyColorMap(gris, cv2.COLORMAP_VIRIDIS)[:, :, ::-1])
