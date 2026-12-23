"""Importa a la base de dades una carpeta de resultats feta pels scripts (RF-14)."""
import csv
import json
from pathlib import Path

from fauna.filtres import Filtres


class JaHiEs(Exception):
    pass


def importa(bd, carpeta, resultats):
    """Retorna quants objectes s'han importat."""
    carpeta = Path(carpeta).resolve()
    if carpeta.parent != Path(resultats).resolve():
        raise ValueError("la carpeta ha de ser dins de resultats/")
    filtres = Filtres.de_dades(json.loads((carpeta / "filtres.json").read_text(encoding="utf-8")))
    files, repas = _csv(carpeta / "taula.csv"), carpeta / "repas.csv"
    respostes = _csv(repas) if repas.exists() else []
    if not bd.importa(carpeta.name, filtres, files, respostes):
        raise JaHiEs(carpeta.name)
    return len(files)


def _csv(fitxer):
    with fitxer.open(encoding="utf-8", newline="") as obert:
        return list(csv.DictReader(obert))
