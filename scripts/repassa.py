"""Repassa al navegador els avisos i la cua que han deixat revisa.py o revisa_video.py.

Per a cada ocell, una persona confirma l'espècie, la corregeix o diu que no és cap ocell.
Es desa a repas.csv, dins de la mateixa carpeta, i es pot deixar a mitges.

Ús: .venv/Scripts/python scripts/repassa.py [CARPETA_DE_RESULTATS] [--port 8766]
Sense carpeta, obre els últims resultats.
"""
import argparse
import sys
from pathlib import Path
from threading import Lock

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.identificador import carrega_llistes  # noqa: E402
from fauna.repas import ALTRES_TIPUS, Repas  # noqa: E402
from fauna.servidor import Gestor, numero, serveix  # noqa: E402


def crea_gestor(repas, especies):
    pany = Lock()

    class GestorRepas(Gestor):
        pagina = "repassa.html"

        def llegeix(self, ruta, consulta):
            if ruta == "/api/inici":
                self.respon({"nom": repas.carpeta.name, "casos": repas.casos, "fets": repas.fets,
                             "especies": especies, "resum": repas.resum()})
            elif ruta == "/api/retall":
                cas = repas.casos[numero(consulta["i"], len(repas.casos))]
                self.respon((repas.carpeta / cas["retall"]).read_bytes(), "image/jpeg")
            else:
                raise FileNotFoundError

        def escriu(self, ruta, dades):
            if ruta != "/api/apunta":
                raise FileNotFoundError
            with pany:
                repas.apunta(numero(dades["i"], len(repas.casos)), dades["veredicte"], dades.get("especie", ""))
                self.respon({"fets": repas.fets, "resum": repas.resum()})

    return GestorRepas


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("carpeta", type=Path, nargs="?")
    opcions.add_argument("--port", type=int, default=8766)
    opcions = opcions.parse_args()
    carpeta = opcions.carpeta or max((t.parent for t in (ARREL / "resultats").glob("*/taula.csv")),
                                     key=lambda c: (c / "taula.csv").stat().st_mtime, default=None)
    if carpeta is None:
        sys.exit("Encara no hi ha resultats: passa abans scripts/revisa.py")
    llistes = carrega_llistes()
    ocells, altres = llistes.ocells, llistes.altres
    try:
        repas = Repas(carpeta, *llistes[:2])
        repas.llista, repas.vigilats = carrega_llistes(repas.filtres.lloc)[:2]  # les del lloc on es van fer
    except (OSError, ValueError) as error:
        sys.exit(f"No es pot repassar {carpeta}: {error}")
    if not repas.casos:
        sys.exit(f"A {carpeta} no hi ha cap avís ni res a la cua")
    print(f"{carpeta.name}: {len(repas.casos)} casos per repassar")
    serveix(crea_gestor(repas, ocells + altres + list(ALTRES_TIPUS)), opcions.port)


if __name__ == "__main__":
    main()
