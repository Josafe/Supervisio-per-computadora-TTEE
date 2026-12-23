"""Panell gràfic per ajustar els filtres mirant fotos i vídeos de veritat.

Obre una pàgina només en aquest ordinador. Cada imatge s'analitza un cop; després,
moure un filtre torna a decidir a l'instant, perquè no cal tornar a passar els models.
D'un vídeo se'n mostra el fotograma del mig, per dibuixar-hi la zona i la línia.

Ús: .venv/Scripts/python scripts/panell.py CARPETA [--port 8765]
"""
import argparse
import io
import sys
from collections import Counter
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from threading import Lock

import supervision as sv
from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna import filtres as motor  # noqa: E402
from fauna.analisi import Analitzador, motiu  # noqa: E402
from fauna.detector import TIPUS  # noqa: E402
from fauna.fotos import EXTENSIONS, obre_foto  # noqa: E402
from fauna.passada import VIDEOS  # noqa: E402
from fauna.revisio import A_LA_CUA, AVISEN  # noqa: E402
from fauna.servidor import Gestor, numero, serveix  # noqa: E402

LLINDAR_MINIM = 0.1  # el panell no pot baixar el detector per sota d'això


class Analisi:
    """Els models i les imatges ja analitzades."""

    def __init__(self, carpeta):
        self.fitxers = sorted(f for f in carpeta.rglob("*") if f.suffix.lower() in EXTENSIONS | VIDEOS)
        self.noms = [f.relative_to(carpeta).as_posix() for f in self.fitxers]
        self.analitzador = Analitzador(LLINDAR_MINIM)
        self.fetes = {}
        self.pany = Lock()  # els models, d'un en un

    @lru_cache(maxsize=16)
    def imatge(self, i):
        """Retorna (imatge, mes, hora)."""
        fitxer = self.fitxers[i]
        if fitxer.suffix.lower() in VIDEOS:
            mig = sv.VideoInfo.from_video_path(str(fitxer)).total_frames // 2
            fotograma = next(sv.get_video_frames_generator(str(fitxer), start=mig))
            return Image.fromarray(fotograma[:, :, ::-1].copy()), None, None
        imatge, data, hora = obre_foto(fitxer)
        return imatge, data and data.month, hora

    def analitza(self, i):
        with self.pany:
            if i not in self.fetes:
                imatge, mes, hora = self.imatge(i)
                objectes, _ = self.analitzador.mira(imatge)
                self.fetes[i] = {"mida": imatge.size, "mes": mes, "hora": hora, "objectes": objectes}
            return self.fetes[i]

    def aplica(self, i, mes, filtres):
        """Decideix cada objecte d'una imatge ja analitzada. Aquí no es fa servir cap model."""
        feta = self.fetes[i]
        mes = feta["mes"] or mes
        resultats = []
        for objecte in feta["objectes"]:
            tipus, per_que = objecte["tipus"], motiu(objecte, feta["mida"], mes, feta["hora"], filtres)
            if per_que:
                que = motor.DESCARTAT
            else:
                que = self.analitzador.decideix(tipus, next(iter(objecte["propostes"]), None), mes, filtres)
                if que == motor.DESCARTAT:
                    per_que = "espècie ignorada"
            grup = "avis" if que in AVISEN else "cua" if que in A_LA_CUA else que
            resultats.append({"resultat": que, "grup": grup, "motiu": per_que, "es_mira": filtres.es_mira(tipus)})
        return resultats

    def resum(self, mes, filtres):
        """Què passaria amb totes les imatges vistes fins ara."""
        recompte = Counter()
        for i in list(self.fetes):
            grups = {r["grup"] for r in self.aplica(i, mes, filtres)}
            recompte["avis" if "avis" in grups else "cua" if "cua" in grups else "res"] += 1
        return {"vistes": len(self.fetes), **{g: recompte[g] for g in ("avis", "cua", "res")}}


def crea_gestor(analisi):
    class GestorPanell(Gestor):
        pagina = "panell.html"

        def llegeix(self, ruta, consulta):
            if ruta == "/api/inici":
                self.respon({"imatges": analisi.noms, "especies": analisi.analitzador.especies, "desats": motor.desats(),
                             "accions": {tipus: motor.accions(tipus) for tipus in TIPUS}, "regla": asdict(motor.Regla())})
            elif ruta == "/api/imatge":
                sortida = io.BytesIO()
                analisi.imatge(numero(consulta["i"], len(analisi.fitxers)))[0].save(sortida, "JPEG", quality=88)
                self.respon(sortida.getvalue(), "image/jpeg")
            elif ruta == "/api/analisi":
                self.respon(analisi.analitza(numero(consulta["i"], len(analisi.fitxers))))
            elif ruta == "/api/filtres":
                self.respon(asdict(motor.carrega(consulta["nom"])))
            else:
                raise FileNotFoundError

        def escriu(self, ruta, dades):
            filtres = motor.Filtres.de_dades(dades["filtres"])
            if ruta == "/api/aplica":
                mes = dades["mes"]
                if mes is not None and mes not in range(1, 13):
                    raise ValueError("el mes ha d'anar d'1 a 12")
                i = numero(dades["i"], len(analisi.fitxers))
                self.respon({"objectes": analisi.aplica(i, mes, filtres), "resum": analisi.resum(mes, filtres)})
            elif ruta == "/api/filtres":
                motor.desa(dades["nom"], filtres)
                self.respon({"desats": motor.desats()})
            else:
                raise FileNotFoundError

    return GestorPanell


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("carpeta", type=Path)
    opcions.add_argument("--port", type=int, default=8765)
    opcions = opcions.parse_args()
    print("Carregant els models...", flush=True)
    analisi = Analisi(opcions.carpeta)
    if not analisi.fitxers:
        sys.exit(f"No hi ha cap foto ni vídeo a {opcions.carpeta}")
    print(f"{len(analisi.fitxers)} imatges")
    serveix(crea_gestor(analisi), opcions.port)


if __name__ == "__main__":
    main()
