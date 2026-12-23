"""Mesura si BioCLIP 2 encerta l'espècie de les fotos de prova, sense entrenar-lo.

El model compara cada foto amb els noms dels ocells del Delta i dels vigilats, i es
queda amb el que s'hi assembla més. Escriu resultats/especies.csv i un resum.
Si classifica() ja està escrita, també mesura els avisos i la cua de revisió (CA-1, CA-2 i CA-4).

Amb --detector, primer busca tots els ocells de la foto i identifica cada retall. Si
no en troba cap, mira la foto sencera. Escriu resultats/especies_detector.csv, amb una
fila per ocell. Una foto és un encert si algun dels seus ocells rep l'espècie de la
fitxa. Genera avís si algun ocell avisa; si no, va a la cua si algun hi ha d'anar.

Amb --invasores, fa servir les fotos d'imatges/invasores.csv i afegeix «_invasores» al
nom del resultat.

Ús: .venv/Scripts/python scripts/mesura_especies.py [--detector] [--invasores]
"""
import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.avisos import carrega_llista  # noqa: E402
from fauna.detector import Detector, quadrat  # noqa: E402
from fauna.identificador import Identificador, carrega_vigilats, noms_possibles  # noqa: E402
from fauna.revisio import A_LA_CUA, AVISEN, resultat  # noqa: E402


def obre(cami, detector):
    """Retorna [(imatge que veurà el model, part de la foto que ocupa l'ocell)]."""
    with Image.open(cami) as fitxer:
        imatge = fitxer.convert("RGB")
    ocells = detector.ocells(imatge) if detector else []
    if not ocells:
        return [(imatge, "")]
    total = imatge.width * imatge.height
    return [(imatge.crop(quadrat(c, *imatge.size)), round((c[2] - c[0]) * (c[3] - c[1]) / total, 5))
            for c, _ in ocells]


def percentatge(valors):
    return f"{sum(valors)}/{len(valors)} ({100 * sum(valors) / len(valors):.0f} %)"


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--detector", action="store_true")
    opcions.add_argument("--invasores", action="store_true")
    opcions = opcions.parse_args()
    amb_detector = opcions.detector
    llista, vigilats = carrega_llista(), carrega_vigilats()
    noms = noms_possibles(llista, vigilats)
    with (ARREL / "imatges" / ("invasores.csv" if opcions.invasores else "fotos.csv")).open(encoding="utf-8", newline="") as fitxer:
        fotos = list(csv.DictReader(fitxer))

    detector = Detector() if amb_detector else None
    vistes = [(foto, imatge, part) for foto in fotos
              for imatge, part in obre(ARREL / "imatges" / foto["fitxer"], detector)]

    propostes = Identificador(noms).identifica([v[1] for v in vistes])

    files = []
    for (foto, _, part), millors in zip(vistes, propostes):
        proposades = [nom for nom, _ in millors]
        files.append({"fitxer": foto["fitxer"], "especie": foto["especie"], "mes": foto["mes"],
                      "proposada": proposades[0], "confianca": round(millors[0][1], 4),
                      "encert": proposades[0] == foto["especie"],
                      "entre_les_5": foto["especie"] in proposades,
                      "altres": "; ".join(proposades[1:]), "part_foto": part})

    exercici_fet = True
    try:
        for f in files:
            f["avis"] = resultat(f["proposada"], int(f["mes"]), f["confianca"], llista, vigilats)
    except NotImplementedError:
        exercici_fet = False
        for f in files:
            f["avis"] = ""

    (ARREL / "resultats").mkdir(exist_ok=True)
    nom_sortida = f"especies{'_detector' * amb_detector}{'_invasores' * opcions.invasores}.csv"
    with (ARREL / "resultats" / nom_sortida).open("w", newline="", encoding="utf-8") as fitxer:
        sortida = csv.DictWriter(fitxer, fieldnames=list(files[0]))
        sortida.writeheader()
        sortida.writerows(files)

    per_foto = defaultdict(list)
    for f in files:
        per_foto[f["fitxer"]].append(f)
    resum = [{"especie": g[0]["especie"], "encert": any(f["encert"] for f in g),
              "entre_les_5": any(f["entre_les_5"] for f in g), "trobat": g[0]["part_foto"] != "",
              "avis": any(f["avis"] in AVISEN for f in g),
              "cua": any(f["avis"] in A_LA_CUA for f in g) and not any(f["avis"] in AVISEN for f in g)}
             for g in per_foto.values()]
    per_especie = defaultdict(list)
    for f in resum:
        per_especie[f["especie"]].append(f)

    print(f"{len(resum)} fotos, {len(files)} retalls, {len(noms)} noms possibles")
    if amb_detector:
        print(f"Fotos on s'ha trobat algun ocell: {percentatge([f['trobat'] for f in resum])}")
    if not exercici_fet:
        print("Avis i cua: pendents d'escriure classifica() a fauna/avisos.py")

    def mostra(titol, grup):
        camps = ["encert", "entre_les_5"] + ["avis", "cua"] * exercici_fet
        print(f"{titol:28}" + "".join(f"{percentatge([f[c] for f in grup]):>17}" for c in camps))

    print(f"\n{'especie':28}" + "".join(
        f"{t:>17}" for t in ["encert", "entre les 5"] + ["avis", "cua"] * exercici_fet))
    for especie, grup in sorted(per_especie.items(), key=lambda g: sum(f["encert"] for f in g[1]) / len(g[1])):
        mostra(especie, grup)
    print()
    for titol, grup in (("INVASORES (CA-1)", [f for f in resum if f["especie"] in vigilats]),
                        ("HABITUALS (CA-2 i CA-4)", [f for f in resum if f["especie"] not in vigilats])):
        if grup:
            mostra(titol, grup)


if __name__ == "__main__":
    main()
