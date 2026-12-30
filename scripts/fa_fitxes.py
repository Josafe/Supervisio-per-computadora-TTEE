"""Fa la fitxa de cada espècie (RF-35): com és, on viu, què menja i una foto lliure. Escriu dades/fitxes.csv.

Les frases són de la Viquipèdia en català (CC BY-SA 4.0), escurçades. La mida, el pes i el menjar dels ocells, de Storchová i Hořák (2018, CC0).
El pes dels que no hi surten, d'EltonTraits 1.0 (Wilman et al., 2014, CC0).
L'estat de conservació, de Wikidata (CC0). Les fotos, de Wikimedia Commons: només CC0, domini públic, CC BY i CC BY-SA.
El que ja s'ha baixat queda a documents/ i no es torna a demanar.

Ús: .venv/Scripts/python scripts/fa_fitxes.py          només la taula
    .venv/Scripts/python scripts/fa_fitxes.py --fotos  baixa també les fotos a imatges/fitxes/
"""
import csv
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ARREL), str(ARREL / "scripts")]  # els tests el carreguen des de fora
from classifica_fauna import busca_segur, habits, SENSE_PES  # noqa: E402
from fauna.fitxes import CAMPS, FITXER, FOTOS, fitxer_foto

DOCUMENTS = ARREL / "documents"
CLIENT = {"User-Agent": "fitxes-especies/1.0 (python-urllib)"}
LOT = 50  # títols per petició: el màxim de la Viquipèdia
AMPLE_FOTO = 500  # una de les mides que Commons ja té fetes
LLARG = 420  # lletres de cada apartat
CONSULTA = """SELECT ?especie ?ca ?imatge ?iucn WHERE { VALUES ?especie { %s } ?taxo wdt:P225 ?especie.
  OPTIONAL { ?ca schema:about ?taxo; schema:isPartOf <https://ca.wikipedia.org/>. }
  OPTIONAL { ?taxo wdt:P18 ?imatge. } OPTIONAL { ?taxo wdt:P141 ?iucn. } }"""
IUCN = {"Q211005": "no amenaçada", "Q719675": "gairebé amenaçada", "Q278113": "vulnerable", "Q11394": "en perill", "Q96377276": "en perill",
        "Q219127": "en perill crític",
        "Q239509": "extingida en estat salvatge", "Q237350": "extingida", "Q3245245": "sense prou dades"}
APARTATS = {"com_es": r"morfologia|descripció.*|característiques.*|aspecte.*|identificació",
            "on_viu": r"hàbitat.*|distribució i hàbitat|distribució.*|àrea de distribució",
            "menja": r"alimentació.*|dieta.*|nutrició", "cria": r"reproducció.*|cria|nidificació"}
MENJA = {"Folivore_Y": "plantes", "Frugivore_Y": "fruits", "Granivore_Y": "llavors", "Arthropods_Y": "insectes i altres artròpodes",
         "Other invertebrates_Y": "altres invertebrats", "Fish_Y": "peixos", "Other vertebrates_Y": "altres vertebrats", "Carrion_Y": "carronya"}
BONA = re.compile(r"CC0|Public domain|CC BY(-SA)? \d", re.I)


def demana(adreca, dades):
    """Si la Viquipèdia diu que esperem, esperem el que digui."""
    for _ in range(12):
        try:
            peticio = urllib.request.Request(adreca, dades and urllib.parse.urlencode(dades).encode(), CLIENT)
            with urllib.request.urlopen(peticio, timeout=60) as resposta:
                return resposta.read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503):
                raise
            time.sleep(int(error.headers.get("Retry-After") or 5) + 1)
        except OSError:
            time.sleep(3)
    raise OSError(f"no respon: {adreca}")


def recorda(nom, claus, mida, busca):
    """{clau: resposta}, amb el que ja hi ha a documents/ i el que falta. busca(lot) retorna un diccionari."""
    fitxer = DOCUMENTS / f"{nom}.json"
    te = json.loads(fitxer.read_text(encoding="utf-8")) if fitxer.exists() else {}
    falten = [c for c in claus if c not in te]
    for i in range(0, len(falten), mida):
        lot = falten[i:i + mida]
        te |= {clau: None for clau in lot} | busca(lot)
        fitxer.write_text(json.dumps(te, ensure_ascii=False), encoding="utf-8")
    return te


def de_wikidata(especies):
    dades = demana("https://query.wikidata.org/sparql", {"query": CONSULTA % " ".join(f'"{e}"' for e in especies), "format": "json"})
    trobades = {}
    for fila in json.loads(dades)["results"]["bindings"]:
        seva = trobades.setdefault(fila["especie"]["value"], {})
        for camp in ("ca", "imatge", "iucn"):
            if camp in fila:
                seva.setdefault(camp, urllib.parse.unquote(fila[camp]["value"].rsplit("/", 1)[1]).replace("_", " "))
    return trobades


def consulta(lloc, titols, **opcions):
    return json.loads(demana(f"https://{lloc}/w/api.php", {
        "action": "query", "format": "json", "formatversion": 2, "titles": "|".join(titols), **opcions}))["query"]


def articles(titols):
    resposta = consulta("ca.wikipedia.org", titols, prop="revisions", rvprop="ids|content", rvslots="main", redirects=1)
    porta = {c["from"]: c["to"] for c in resposta.get("normalized", []) + resposta.get("redirects", [])}
    pagines = {p["title"]: p for p in resposta["pages"] if "revisions" in p}
    trobats = {}
    for titol in titols:
        final = titol
        while final in porta:
            final = porta[final]
        if final in pagines:
            revisio = pagines[final]["revisions"][0]
            trobats[titol] = {"titol": final, "rev": revisio["revid"], "wiki": revisio["slots"]["main"]["content"]}
    return trobats


def fotos(noms):
    resposta = consulta("commons.wikimedia.org", noms, prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=AMPLE_FOTO,
                        iiextmetadatafilter="Artist|LicenseShortName|LicenseUrl|Attribution")
    return {p["title"]: p["imageinfo"][0] for p in resposta["pages"] if "imageinfo" in p}


def sense_claus(text, obre, tanca):
    """Treu el que hi ha entre dues marques, encara que n'hi hagi unes dins de les altres."""
    fora, dins, i = [], 0, 0
    while i < len(text):
        if text.startswith(obre, i):
            dins, i = dins + 1, i + len(obre)
        elif dins and text.startswith(tanca, i):
            dins, i = dins - 1, i + len(tanca)
        else:
            if not dins:
                fora.append(text[i])
            i += 1
    return "".join(fora)


def net(wiki):
    """El text d'un tros d'article, sense plantilles, notes, taules, fotos ni enllaços."""
    text = re.sub(r"<!--.*?-->|<ref[^>/]*/>|<ref.*?</ref>|<gallery.*?</gallery>", "", wiki, flags=re.S)
    # Les mides sovint van dins d'una plantilla: {{unitats|40|cm}}. Les altres plantilles no són text.
    text = re.sub(r"\{\{\s*(?:unitats|unitat|val|convert|nowrap|format ref|fmtn?)\s*\|([^{}|=]*)(?:\|([^{}|=]*))?[^{}]*\}\}", lambda m: f"{m[1]} {m[2] or ''}".strip(), text, flags=re.I)
    text = sense_claus(sense_claus(text, "{{", "}}"), "{|", "|}")
    text = re.sub(r"\[\[(?:fitxer|imatge|file|image|imagen|archivo|categoria)\s*:(?:[^\[\]]|\[\[[^\]]*\]\])*\]\]", "", text, flags=re.I)
    text = re.sub(r"\[\[(?:[^\[\]|]*\|)?([^\[\]|]*)\]\]", r"\1", text)
    text = re.sub(r"\[https?://\S*\s*([^\]]*)\]", r"\1", text)
    text = re.sub(r"'{2,}", lambda m: "'" if len(m[0]) in (4, 6) else "", text)  # quatre: un apòstrof i negreta
    text = re.sub(r"<[^>]+>|__\w+__", "", text)
    linies = [re.sub(r"^[*#:;]+\s*", "", linia.strip()) for linia in html.unescape(text).splitlines() if not linia.lstrip().startswith("=")]
    text = " ".join(linia if re.search(r"[.!?;:]$", linia) else f"{linia}." for linia in linies if linia)
    text = re.sub(r"\(\s*[,;.\s]*\)|\[\d+\]|https?://\S+|[\[\]{}<>|]", "", re.sub(r"\s+", " ", text))
    return re.sub(r"\s+([.,;:)])", r"\1", text).strip()


def escursa(text, llarg=LLARG):
    """Les primeres frases que hi caben. Si ni la primera hi cap, es talla en una paraula."""
    if len(text) <= llarg:
        return text
    fi = [m.start() + 1 for m in re.finditer(r"(?<![A-Z])(?<!\bca)(?<!\bspp)(?<!\bsp)(?<!\baprox)\.(?= [A-ZÀ-Ü])", text) if m.start() < llarg]
    return text[:fi[-1]] if fi else f"{text[:llarg].rsplit(' ', 1)[0].rstrip(',;:')}…"


def llegeix_article(wiki):
    """{"resum", "com_es", "on_viu", "menja", "cria"}, amb el que l'article digui."""
    parts = re.split(r"^==\s*([^=].*?)\s*==\s*$", wiki, flags=re.M)
    trobat = {"resum": escursa(net(parts[0]))}
    for camp, titols in APARTATS.items():
        for titol, cos in zip(parts[1::2], parts[2::2]):
            if re.fullmatch(titols, net(titol).rstrip(".").lower()) and (text := net(cos)):
                trobat[camp] = escursa(text)
                break
    return trobat


def mides_dels_ocells():
    """{espècie: {"llargada", "pes", "menu"}}. Baixat per scripts/classifica_fauna.py."""
    with (DOCUMENTS / "ocells_europa.txt").open(encoding="latin-1", newline="") as fitxer:
        return {fila["Species"].strip(): {
            "llargada": numero(fila["LengthU_MEAN"]), "pes": numero(fila["WeightU_MEAN"]),
            "menu": ", ".join(nom for columna, nom in MENJA.items() if fila[columna] == "1")
                    or ("de tot" if fila["Omnivore_Y"] == "1" else "")} for fila in csv.DictReader(fitxer, delimiter="\t")}


def numero(text):
    try:
        valor = float(text)
    except ValueError:
        return ""
    return f"{valor:.0f}" if valor >= 20 else f"{valor:.1f}".removesuffix(".0")


def dades_foto(info):
    """El que cal per ensenyar-la, o res si la llicència no serveix o no és una foto."""
    if not info or info["mime"] not in ("image/jpeg", "image/png"):
        return {}
    diu = {camp: net(valor["value"]).rstrip(".") for camp, valor in info["extmetadata"].items()}
    llicencia = diu.get("LicenseShortName", "")
    if not BONA.match(llicencia):
        return {}
    autor = diu.get("Attribution") or diu.get("Artist") or "Autor desconegut"
    if "Naturalis_Biodiversity_Center" in info["descriptionurl"]:  # hi posen qui va descriure l'espècie, no qui va fer la foto
        autor = "Naturalis Biodiversity Center"
    return {"foto": info["thumburl"].split("?")[0], "foto_autor": autor[:120], "foto_llicencia": llicencia, "foto_pagina": info["descriptionurl"]}


def fotos_tretes(cami=ARREL / "dades" / "fotos_tretes.csv"):
    """{(espècie, pàgina): fitxer de Commons que la substitueix, o res}. Si Wikidata en tria una altra, aquella sí que val."""
    with cami.open(encoding="utf-8", newline="") as fitxer:
        return {(fila["especie"], fila["foto_pagina"]): fila["nova"] for fila in csv.DictReader(fitxer)}


def main():
    with (ARREL / "dades" / "noms_catalans.csv").open(encoding="utf-8", newline="") as fitxer:
        especies = [fila["especie"] for fila in csv.DictReader(fitxer)]
    DOCUMENTS.mkdir(exist_ok=True)
    fets = recorda("fitxes_wikidata", especies, 150, de_wikidata)
    textos = recorda("fitxes_articles", sorted({f["ca"] for f in fets.values() if f and "ca" in f}), LOT, articles)
    mides, pesos, tretes, files = mides_dels_ocells(), habits(DOCUMENTS / "BirdFuncDat.txt"), fotos_tretes(), []
    sinonims = json.loads((DOCUMENTS / "sinonims.json").read_text(encoding="utf-8"))  # també el fa scripts/classifica_fauna.py
    triades = {f["imatge"] for f in fets.values() if f and "imatge" in f} | {nova for nova in tretes.values() if nova}
    imatges = recorda("fitxes_fotos", sorted(f"File:{imatge}" for imatge in triades), LOT, fotos)
    for especie in especies:
        fet = fets.get(especie) or {}
        foto = dades_foto(imatges.get(f"File:{fet.get('imatge')}"))
        if (treta := (especie, foto.get("foto_pagina"))) in tretes:
            foto = dades_foto(imatges.get(f"File:{tretes[treta]}"))
        mida = dict(busca_segur(mides, especie, sinonims) or {})
        if not mida.get("pes") and especie not in SENSE_PES and (altre := busca_segur(pesos, especie, sinonims)):
            mida["pes"] = numero(altre["pes"])
        fila = {"especie": especie, **mida, "conservacio": IUCN.get(fet.get("iucn"), ""), **foto}
        if article := textos.get(fet.get("ca")):
            fila |= {**llegeix_article(article["wiki"]), "article": article["titol"], "revisio": article["rev"]}
        if any(valor for camp, valor in fila.items() if camp != "especie"):
            files.append(fila)
    with FITXER.open("w", encoding="utf-8", newline="") as fitxer:
        sortida = csv.DictWriter(fitxer, CAMPS, restval="")
        sortida.writeheader()
        sortida.writerows(files)
    print(f"{len(files)} de {len(especies)} espècies a {FITXER}")
    print("  " + ", ".join(f"{camp}: {sum(bool(f.get(camp)) for f in files)}" for camp in CAMPS[1:]))
    if "--fotos" in sys.argv[1:]:
        baixa_fotos([f for f in files if f.get("foto")])


def baixa_foto(fila):
    """True si ja la tenim."""
    desti = fitxer_foto(fila["especie"])
    if desti.exists():
        return True
    try:
        time.sleep(0.5)
        contingut = demana(fila["foto"], None)
    except OSError:
        return False
    if contingut[:3] != b"\xff\xd8\xff" and contingut[:4] != b"\x89PNG":
        return False
    mig = desti.with_suffix(".mig")  # si s'atura a mitges, no en queda una de tallada
    mig.write_bytes(contingut)
    mig.replace(desti)
    return True


def baixa_fotos(files):
    """D'una en una i a poc a poc: a més de dues per segon, Commons fa esperar deu minuts."""
    FOTOS.mkdir(parents=True, exist_ok=True)
    bones = sum(baixa_foto(fila) for fila in files)
    print(f"{bones} fotos a {FOTOS}; {len(files) - bones} no s'han pogut baixar")


if __name__ == "__main__":
    main()
