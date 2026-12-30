"""Fa el fons del mapa (RF-50), web/src/delta.json, amb dades d'OpenStreetMap (© els seus col·laboradors, llicència ODbL).

Les dades es baixen a mà d'Overpass amb la consulta de sota i es desen en un fitxer. Aquí es retallen, se'n treu el que és massa
petit per veure's i s'arrodoneixen: el mapa que en surt no serveix per orientar-se.

Ús: .venv/Scripts/python scripts/fa_mapa.py osm.json

[out:json][timeout:50][bbox:40.52,0.48,40.86,0.93];
(way["natural"="coastline"]; way["natural"="water"]["name"]; relation["natural"="water"]["name"];
 relation["natural"="water"]["water"="river"]; way["natural"="water"]["water"="river"]; way["natural"="water"]["water"="lagoon"];
 way["waterway"="river"]; node["place"~"^(town|village)$"];);
out geom;
"""
import json
import sys
from math import cos, hypot, radians
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
SORTIDA = ARREL / "web" / "src" / "delta.json"
OEST, SUD, EST, NORD = 0.52, 40.54, 0.91, 40.84
AMPLE = 1000  # unitats del dibuix
ESCALA = AMPLE / ((EST - OEST) * cos(radians((SUD + NORD) / 2)))
ALT = round((NORD - SUD) * ESCALA)
FI = 0.8  # unitats: el que se'n pot apartar una línia simplificada, uns 25 metres
MINIM = 25  # unitats quadrades: per sota, una llacuna o una illa no es veu
AMB_NOM = 400  # i per sota d'aquestes no se'n posa el nom


def punt(lloc):
    return (lloc["lon"] - OEST) * cos(radians((SUD + NORD) / 2)) * ESCALA, (NORD - lloc["lat"]) * ESCALA


def uneix(trossos):
    """Els trossos que es toquen pels extrems, en línies tan llargues com es pugui."""
    linies = [list(t) for t in trossos if len(t) > 1]
    unit = True
    while unit:
        unit = False
        per_inici = {linia[0]: i for i, linia in enumerate(linies) if linia[0] != linia[-1]}
        for i, linia in enumerate(linies):
            j = per_inici.get(linia[-1])
            if linia[0] != linia[-1] and j is not None and j != i:
                linia += linies[j][1:]
                del linies[j]
                unit = True
                break
    return linies


def simplifica(linia, fi=FI):
    """Douglas i Peucker."""
    if len(linia) < 3:
        return linia
    (x1, y1), (x2, y2) = linia[0], linia[-1]
    llarg = hypot(x2 - x1, y2 - y1)
    lluny = [abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / llarg if llarg else hypot(x - x1, y - y1) for x, y in linia]
    i = max(range(len(linia)), key=lluny.__getitem__)
    return simplifica(linia[:i + 1], fi)[:-1] + simplifica(linia[i:], fi) if lluny[i] > fi else [linia[0], linia[-1]]


def area(anell):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anell, anell[1:] + anell[:1]))) / 2


def es_canal(anell):
    """Llarg i prim: aquí només faria una ratlla."""
    return area(anell) < 2 * sum(hypot(x2 - x1, y2 - y1) for (x1, y1), (x2, y2) in zip(anell, anell[1:]))


def dins(anell):
    return any(0 <= x <= AMPLE and 0 <= y <= ALT for x, y in anell)


def cami(linies, tanca="Z"):
    return "".join("M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in linia) + tanca for linia in linies)


def main():
    elements = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["elements"]
    costa, aigua, riu, pobles, llacunes = [], [], [], [], []
    for e in elements:
        etiquetes = e.get("tags", {})
        if e["type"] == "node":
            x, y = punt(e)
            if 0 <= x <= AMPLE and 0 <= y <= ALT:
                pobles.append({"nom": etiquetes.get("name:ca") or etiquetes["name"], "x": round(x), "y": round(y), "gran": etiquetes["place"] == "town"})
        elif etiquetes.get("natural") == "coastline":
            costa.append([punt(p) for p in e["geometry"]])
        elif etiquetes.get("natural") == "water":
            exteriors = [m["geometry"] for m in e["members"] if m.get("role") != "inner" and "geometry" in m] if e["type"] == "relation" else [e["geometry"]]
            anells = [a for a in uneix([[punt(p) for p in g] for g in exteriors]) if a[0] == a[-1] and area(a) >= MINIM and dins(a) and not es_canal(a)]
            aigua += [simplifica(a) for a in anells]
            gros = max(anells, key=area, default=None)
            if gros and area(gros) >= AMB_NOM and etiquetes.get("name") and "Ebre" not in etiquetes["name"]:
                xs, ys = zip(*gros)
                llacunes.append({"nom": etiquetes["name"], "x": round((min(xs) + max(xs)) / 2), "y": round((min(ys) + max(ys)) / 2)})
        elif etiquetes.get("name") == "Riu Ebre":
            riu.append([punt(p) for p in e["geometry"]])
    costa = uneix(costa)
    oberta = max((linia for linia in costa if linia[0] != linia[-1]), key=lambda linia: abs(linia[0][1] - linia[-1][1]))
    fora = -50  # la terra es tanca per l'oest, fora del dibuix
    terra = [simplifica(oberta) + [(fora, oberta[-1][1]), (fora, oberta[0][1])]]
    terra += [simplifica(a) for a in costa if a[0] == a[-1] and area(a) >= MINIM and dins(a)]
    print(len(costa), "línies de costa;", len(terra), "trossos de terra,", len(aigua), "d'aigua i", len(pobles), "pobles; extrems", oberta[0], oberta[-1])
    SORTIDA.write_text(json.dumps({"font": "© els col·laboradors d'OpenStreetMap, ODbL", "oest": OEST, "sud": SUD, "est": EST, "nord": NORD, "ample": AMPLE, "alt": ALT,
                                   "terra": cami(terra), "aigua": cami(aigua), "riu": cami([simplifica(r) for r in uneix(riu)], ""), "pobles": pobles, "llacunes": llacunes}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(SORTIDA.stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
