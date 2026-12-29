"""Fa el recull de les espècies aquàtiques de fora (RF-38): dades/invasores_aquatiques.csv i docs/invasores_aquatiques.md.

Ajunta el que ja diuen les altres taules de dades/: qui les té per invasores, si s'han observat als dos deltes i si l'aplicació les
reconeix i avisa. L'únic que es tria aquí és quines són aquàtiques. No hi ha els ocells, encara que visquin a l'aigua.

Ús: python scripts/recull_aquatiques.py   (després de llista_especies.py, llista_vigilades.py i classifica_fauna.py)
"""
import csv
import sys
from collections import Counter
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.avisos import carrega_noms  # noqa: E402
from fauna.classificacio import carrega_classificacio  # noqa: E402
from fauna.identificador import ALGA, PLANTA, carrega_llistes  # noqa: E402
from llista_vigilades import LLISTA_UNIO, UNIO_COM  # noqa: E402

DADES = ARREL / "dades"
GRUPS = {"peix": "Peixos", "crustaci": "Crancs, gambes i altres crustacis", "cargol": "Cargols", "bivalve": "Musclos i cloïsses",
         "medusa": "Meduses, pòlips i ctenòfors", "altres": "Altres invertebrats", "amfibi": "Amfibis", "rèptil": "Tortugues d'aigua",
         "mamífer": "Mamífers", PLANTA: "Plantes", ALGA: "Algues"}
SEMPRE = {"peix", "crustaci", "bivalve", "medusa", "altres", "amfibi", ALGA}
# Dels altres grups, els gèneres que viuen a l'aigua o a la vora.
GENERES = set("""Pomacea Melanoides Potamopyrgus Crepidula Marisa Planorbella Pseudosuccinea Physella Gyraulus Ferrissia Tarebia
    Orientogalba Colus Tritia Steromphala Anteaeolidiella
    Trachemys Pseudemys Chrysemys Mauremys Graptemys Chelydra Macrochelys Sternotherus Pelodiscus Apalone
    Myocastor Ondatra Neovison Neogale Castor
    Alternanthera Azolla Cabomba Crassula Elodea Egeria Hydrocharis Hydrocotyle Ludwigia Myriophyllum Nymphaea Pistia Pontederia Salvinia
    Gymnocoronis Lagarosiphon Lysichiton Zostera Sporobolus Heteranthera Paspalum Baccharis Lemna Hydrilla Najas Bacopa Lindernia
    Sagittaria Bergia Ammannia Rotala Eclipta Cyperus Echinochloa Diplachne Leptochloa""".split())
SI = {"Mustela vison", "Cotula coronopifolia", "Bidens frondosa"}
NO = {"Paspalum notatum", "Crassula ovata", "Crassula multicava", "Alternanthera pungens", "Sporobolus indicus"}
JUNTES = 20  # de tantes espècies d'un mateix gènere que no s'hi han vist mai, al document se'n fa una sola línia
CAMPS = ("especie", "nom", "grup", "estat", "observacions_ebre", "recents_ebre", "observacions_llobregat", "avisa", "es_reconeix")


def llegeix(nom):
    with (DADES / nom).open(encoding="utf-8", newline="") as fitxer:
        return list(csv.DictReader(fitxer))


def majuscula(text):
    return text[0].upper() + text[1:]


def files():
    noms, origens, llistes = carrega_noms(), carrega_classificacio(), carrega_llistes()
    entrades = {f["especie"]: f["entrada_cataleg"] for quina in ("altres", "plantes")
                for f in llegeix(f"{quina}_{'vigilats' if quina == 'altres' else 'vigilades'}.csv")}
    vistes = {zona: {f["especie"]: int(f["total"]) for quines in ("altres", "plantes") for f in llegeix(f"{quines}_{zona}.csv")}
              for zona in ("delta", "llobregat")}
    for especie in (*llistes.altres, *llistes.plantes):
        dades, origen = llistes.llista[especie], origens.get(especie, {}).get("origen")
        if origen not in ("invasora", "introduïda") or especie in NO or not (
                dades["grup"] in SEMPRE or especie.split()[0] in GENERES or especie in SI):
            continue
        entrada = entrades.get(especie)
        estat = (f"{origen} a Catalunya (ICHN)" if entrada is None else LLISTA_UNIO if entrada == LLISTA_UNIO
                 else "triada per al projecte" if entrada == "fora del catàleg" else "catàleg espanyol")
        yield dict(zip(CAMPS, (especie, noms.get(especie, ""), dades["grup"], estat, vistes["delta"].get(especie, 0), dades["recents"],
                               vistes["llobregat"].get(especie, 0), "sí" if especie in llistes.vigilats else "no", "sí")))
    for especie, (grup, com) in UNIO_COM.items():
        yield dict(zip(CAMPS, (especie, "", grup, LLISTA_UNIO, 0, 0, 0, "no", f"en diria {com}")))


def main():
    totes = sorted(files(), key=lambda f: (list(GRUPS).index(f["grup"]), -f["observacions_ebre"], f["especie"]))
    with (DADES / "invasores_aquatiques.csv").open("w", encoding="utf-8", newline="") as fitxer:
        sortida = csv.DictWriter(fitxer, CAMPS, lineterminator="\n")
        sortida.writeheader()
        sortida.writerows(totes)
    generes = Counter(f["especie"].split()[0] for f in totes if not f["observacions_ebre"])
    hi_son = [f for f in totes if f["observacions_ebre"]]
    text = [f"""# Espècies aquàtiques de fora

El fa `scripts/recull_aquatiques.py`. La taula sencera, amb el delta del Llobregat, és a `dades/invasores_aquatiques.csv`.

**{len(totes)} espècies**, sense comptar els ocells. De {len(hi_son)} hi ha observacions publicades al delta de l'Ebre (GBIF); les altres hi
poden arribar. **{sum(f["avisa"] == "sí" for f in totes)}** avisen quan surten: les del catàleg espanyol d'espècies exòtiques invasores, les de la llista
europea i el cranc blau. Les càmeres encara no miren plantes ni algues: aquestes només surten marcades a la prova en viu.

Que no hi hagi observacions no vol dir que no hi sigui: de musclos, cucs i algues gairebé ningú no en publica.
«Introduïda» o «invasora a Catalunya» és el que en diu el catàleg de la Institució Catalana d'Història Natural (ICHN)."""]
    for grup, titol in GRUPS.items():
        seves = [f for f in totes if f["grup"] == grup]
        if seves:
            text.append(f"\n## {titol}\n\n| Espècie | Qui ho diu | Al delta de l'Ebre | Avisa |\n|---|---|---|---|")
            for f in seves:
                genere = f["especie"].split()[0]
                if not f["observacions_ebre"] and generes[genere] >= JUNTES:
                    if f is next(x for x in seves if x["especie"].startswith(genere)):
                        text.append(f"| *{genere}*, {generes[genere]} espècies | {majuscula(f['estat'])} | | {f['avisa']} |")
                    continue
                nom = f"{f['nom']} (*{f['especie']}*)" if f["nom"] else f"*{f['especie']}*"
                vista = f"{f['observacions_ebre']} observacions" if f["observacions_ebre"] > 1 else "1 observació" if f["observacions_ebre"] else ""
                avisa = f["avisa"] if f["es_reconeix"] == "sí" else f"{f['es_reconeix'].replace('en diria ', 'es confon amb *')}*"
                text.append(f"| {nom} | {majuscula(f['estat'])} | {vista} | {avisa} |")
    (ARREL / "docs" / "invasores_aquatiques.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    print(f"{len(totes)} espècies, {len(hi_son)} observades al delta de l'Ebre")


if __name__ == "__main__":
    main()
