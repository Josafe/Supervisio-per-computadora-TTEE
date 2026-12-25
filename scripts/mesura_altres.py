"""Mesura què sap el sistema dels animals que no són ocells: amfibis, rèptils, mamífers, peixos, crustacis i cargols.

Compara cada foto d'imatges/altres.csv amb els noms dels ocells i dels altres animals alhora, sense entrenar res.
També passa els dos detectors: RF-DETR, que només coneix els tipus de COCO, i el de tots els animals (RF-23), amb
les espècies que en surten. Al final repeteix les fotos d'ocells senceres, per veure si amb més noms possibles se
n'encerten menys. Escriu resultats/altres.csv.

Ús: .venv/Scripts/python scripts/mesura_altres.py   (abans: baixa_fotos.py --altres)
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.analisi import Analitzador, motius  # noqa: E402
from fauna.detector import ANIMAL  # noqa: E402
from fauna.filtres import Filtres  # noqa: E402

SEGUR = 0.6


def llegeix(cami):
    with (ARREL / cami).open(encoding="utf-8", newline="") as fitxer:
        return list(csv.DictReader(fitxer))


def obre(foto):
    with Image.open(ARREL / "imatges" / foto["fitxer"]) as imatge:
        return imatge.convert("RGB")


def main():
    filtres = Filtres(mira="animals")
    analitzador = Analitzador(filtres.llindar())
    identificador = analitzador.identificador
    grup = {nom: dades.get("grup", "ocell") for nom, dades in analitzador.llistes["ebre"].llista.items()}
    fotos_ocells, fotos = llegeix("imatges/fotos.csv"), llegeix("imatges/altres.csv")

    def encerts(quines, imatges, tots):
        return sum(p[0][0] == f["especie"] for f, p in zip(quines, identificador.identifica(imatges, tots=tots)))

    imatges_ocells = list(map(obre, fotos_ocells))
    abans, ara = (encerts(fotos_ocells, imatges_ocells, tots) for tots in (False, True))

    imatges = list(map(obre, fotos))
    files = []
    for foto, imatge, propostes in zip(fotos, imatges, identificador.identifica(imatges, tots=True)):
        nom, confianca = propostes[0]

        def per_que_no(objectes):
            return motius(objectes, imatge.size, int(foto["mes"]), None, filtres)

        objectes = analitzador.mira(imatge, per_que_no, tots=True)[0]
        caixes = [o["propostes"][0][0] for o in objectes if o["propostes"]]
        coco = sorted(o["tipus"] for o in objectes if o["tipus"] != ANIMAL and o["confianca"] >= 0.3)
        files.append({"fitxer": foto["fitxer"], "especie": foto["especie"], "grup": grup[foto["especie"]],
                      "proposada": nom, "confianca": round(confianca, 4), "encert": nom == foto["especie"],
                      "entre_les_5": foto["especie"] in [n for n, _ in propostes],
                      "grup_proposat": grup.get(nom, "ocell"), "detector": "; ".join(coco),
                      "caixes": "; ".join(caixes), "encert_caixa": foto["especie"] in caixes})
    with (ARREL / "resultats" / "altres.csv").open("w", newline="", encoding="utf-8") as fitxer:
        sortida = csv.DictWriter(fitxer, fieldnames=list(files[0]))
        sortida.writeheader()
        sortida.writerows(files)

    def mostra(titol, quines):
        def compta(condicio):
            return f"{sum(map(condicio, quines))}/{len(quines)}".rjust(12)
        print(f"{titol:26}", compta(lambda f: f["encert"]), compta(lambda f: f["entre_les_5"]),
              compta(lambda f: f["grup_proposat"] == f["grup"]), compta(lambda f: f["encert"] and f["confianca"] >= SEGUR),
              compta(lambda f: not f["encert"] and f["confianca"] >= SEGUR), compta(lambda f: bool(f["detector"])),
              compta(lambda f: bool(f["caixes"])), compta(lambda f: f["encert_caixa"]))

    print(f"{'':26}" + "".join(t.rjust(13) for t in ("espècie", "entre les 5", "grup", "bé i segur", "mal i segur", "RF-DETR", "tots", "tots, bé")))
    per_especie = defaultdict(list)
    for f in files:
        per_especie[f["especie"]].append(f)
    for especie, quines in per_especie.items():
        mostra(especie, quines)
    mostra("TOTES", files)
    print("\nQuè hi veu RF-DETR:", Counter(t for f in files for t in f["detector"].split("; ") if t).most_common())
    print(f"Fotos d'ocells encertades: {abans}/{len(fotos_ocells)} amb els noms d'ocells, {ara} amb els de tots els animals")


if __name__ == "__main__":
    main()
