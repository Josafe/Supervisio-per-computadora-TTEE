"""Panell gràfic per ajustar els filtres mirant fotos i vídeos de veritat.

Obre una pàgina només en aquest ordinador. Cada imatge s'analitza un cop; després,
moure un filtre torna a decidir a l'instant, perquè no cal tornar a passar els models.
D'un vídeo se'n mostra el fotograma del mig, per dibuixar-hi la zona i la línia.

Ús: .venv/Scripts/python scripts/panell.py CARPETA [--port 8765]
"""
import argparse
import io
import json
import sys
from collections import Counter
from dataclasses import asdict
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlparse

import supervision as sv
from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna import filtres as motor  # noqa: E402
from fauna.avisos import carrega_llista  # noqa: E402
from fauna.detector import Detector, quadrat  # noqa: E402
from fauna.fotos import EXTENSIONS, obre_foto  # noqa: E402
from fauna.identificador import Identificador, carrega_vigilats, noms_possibles  # noqa: E402
from fauna.revisio import A_LA_CUA, AVISEN  # noqa: E402

VIDEOS = {".mp4", ".avi", ".mov", ".mkv"}
PAGINA = ARREL / "scripts" / "panell.html"
LLINDAR_MINIM = 0.1  # el panell no pot baixar el detector per sota d'això
PENDENT = "pendent"  # classifica() encara no està escrita


class Analisi:
    """Els models i les imatges ja analitzades."""

    def __init__(self, carpeta):
        self.fitxers = sorted(f for f in carpeta.rglob("*") if f.suffix.lower() in EXTENSIONS | VIDEOS)
        self.noms = [f.relative_to(carpeta).as_posix() for f in self.fitxers]
        self.llista, self.vigilats = carrega_llista(), carrega_vigilats()
        self.especies = noms_possibles(self.llista, self.vigilats)
        self.detector, self.identificador = Detector(LLINDAR_MINIM), Identificador(self.especies)
        self.fetes = {}
        self.pany = Lock()  # els models, d'un en un

    @lru_cache(maxsize=16)
    def imatge(self, i):
        """Retorna (imatge, mes)."""
        fitxer = self.fitxers[i]
        if fitxer.suffix.lower() in VIDEOS:
            mig = sv.VideoInfo.from_video_path(str(fitxer)).total_frames // 2
            fotograma = next(sv.get_video_frames_generator(str(fitxer), start=mig))
            return Image.fromarray(fotograma[:, :, ::-1].copy()), None
        return obre_foto(fitxer)

    def analitza(self, i):
        with self.pany:
            if i not in self.fetes:
                imatge, mes = self.imatge(i)
                ocells = self.detector.ocells(imatge)
                propostes = self.identificador.identifica(
                    [imatge.crop(quadrat(caixa, *imatge.size)) for caixa, _ in ocells])
                self.fetes[i] = {"mida": imatge.size, "mes": mes, "ocells": [
                    {"caixa": caixa, "detector": confianca, "propostes": proposta}
                    for (caixa, confianca), proposta in zip(ocells, propostes)]}
            return self.fetes[i]

    def aplica(self, i, mes, filtres):
        """Decideix cada ocell d'una imatge ja analitzada. Aquí no es fa servir cap model."""
        feta = self.fetes[i]
        resultats = []
        for ocell in feta["ocells"]:
            especie, confianca = ocell["propostes"][0]
            motiu = motor.per_que_descarta(ocell["caixa"], ocell["detector"], feta["mida"], filtres)
            if motiu:
                que = motor.DESCARTAT
            else:
                try:
                    que = motor.decideix(especie, feta["mes"] or mes, confianca, filtres, self.llista, self.vigilats)
                except NotImplementedError:
                    que = PENDENT
                if que == motor.DESCARTAT:
                    motiu = "espècie ignorada"
            grup = "avis" if que in AVISEN else "cua" if que in A_LA_CUA else que
            resultats.append({"resultat": que, "grup": grup, "motiu": motiu})
        return resultats

    def resum(self, mes, filtres):
        """Què passaria amb totes les imatges vistes fins ara."""
        recompte = Counter()
        for i in list(self.fetes):
            grups = {r["grup"] for r in self.aplica(i, mes, filtres)}
            recompte["avis" if "avis" in grups else "cua" if "cua" in grups else "res"] += 1
        return {"vistes": len(self.fetes), **{g: recompte[g] for g in ("avis", "cua", "res")}}


def crea_gestor(analisi, port):
    amfitrions = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Gestor(BaseHTTPRequestHandler):
        def respon(self, cos, tipus="application/json; charset=utf-8", codi=200):
            if not isinstance(cos, bytes):
                cos = json.dumps(cos, ensure_ascii=False).encode()
            self.send_response(codi)
            self.send_header("Content-Type", tipus)
            self.send_header("Content-Length", str(len(cos)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(cos)

        def aten(self, accio):
            # Sense això, una altra web oberta al navegador podria fer peticions al panell.
            if self.headers.get("Host") not in amfitrions:
                return self.respon({"error": "amfitrió no permès"}, codi=403)
            try:
                accio()
            except (ValueError, KeyError, TypeError, IndexError) as error:
                self.respon({"error": str(error)}, codi=400)
            except FileNotFoundError:
                self.respon({"error": "no existeix"}, codi=404)
            except OSError as error:
                self.respon({"error": f"no s'ha pogut llegir: {error}"}, codi=500)

        def numero(self, valor):
            i = int(valor)
            if not 0 <= i < len(analisi.fitxers):
                raise ValueError("aquesta imatge no existeix")
            return i

        def do_GET(self):
            self.aten(self.llegeix)

        def do_POST(self):
            self.aten(self.escriu)

        def llegeix(self):
            adreca = urlparse(self.path)
            consulta = {k: v[0] for k, v in parse_qs(adreca.query).items()}
            if adreca.path == "/":
                self.respon(PAGINA.read_bytes(), "text/html; charset=utf-8")
            elif adreca.path == "/api/inici":
                self.respon({"imatges": analisi.noms, "especies": analisi.especies, "desats": motor.desats()})
            elif adreca.path == "/api/imatge":
                sortida = io.BytesIO()
                analisi.imatge(self.numero(consulta["i"]))[0].save(sortida, "JPEG", quality=88)
                self.respon(sortida.getvalue(), "image/jpeg")
            elif adreca.path == "/api/analisi":
                self.respon(analisi.analitza(self.numero(consulta["i"])))
            elif adreca.path == "/api/filtres":
                self.respon(asdict(motor.carrega(consulta["nom"])))
            else:
                self.respon({"error": "no existeix"}, codi=404)

        def escriu(self):
            if self.headers.get_content_type() != "application/json":
                return self.respon({"error": "cal enviar JSON"}, codi=415)
            mida = int(self.headers.get("Content-Length", 0))
            if not 0 < mida <= 1_000_000:
                raise ValueError("mida incorrecta")
            dades = json.loads(self.rfile.read(mida))
            filtres = motor.Filtres.de_dades(dades["filtres"])
            if self.path == "/api/aplica":
                mes = dades["mes"]
                if mes is not None and mes not in range(1, 13):
                    raise ValueError("el mes ha d'anar d'1 a 12")
                i = self.numero(dades["i"])
                self.respon({"ocells": analisi.aplica(i, mes, filtres), "resum": analisi.resum(mes, filtres)})
            elif self.path == "/api/filtres":
                motor.desa(dades["nom"], filtres)
                self.respon({"desats": motor.desats()})
            else:
                self.respon({"error": "no existeix"}, codi=404)

        def log_message(self, *_):
            pass

    return Gestor


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("carpeta", type=Path)
    opcions.add_argument("--port", type=int, default=8765)
    opcions = opcions.parse_args()
    print("Carregant els models...", flush=True)
    analisi = Analisi(opcions.carpeta)
    if not analisi.fitxers:
        sys.exit(f"No hi ha cap foto ni vídeo a {opcions.carpeta}")
    servidor = ThreadingHTTPServer(("127.0.0.1", opcions.port), crea_gestor(analisi, opcions.port))
    print(f"{len(analisi.fitxers)} imatges. Obre http://localhost:{opcions.port} (Ctrl+C per tancar)", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
