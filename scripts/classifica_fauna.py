"""Escriu dades/classificacio.csv: d'on és cada espècie, quan és al delta de l'Ebre si viu en grup (RF-34) i quins hàbits té (RF-45).

Llegeix documents publicats, que es baixen a documents/ si no hi són. Cal el programa pdftotext, que ja ve amb Git.
  origen     Catàleg de la biodiversitat de Catalunya, Institució Catalana d'Història Natural (ICHN), 2019-2026.
             Invasora: també ho són les del Catálogo Español de Especies Exóticas Invasoras, que ja tenim a dades/.
             D'un ocell que no hi surt, també el document següent: les seves categories A i B són les que hi arriben soles.
  presencia  Bigas, D. i Curcó, A. (2015). Llista Patró dels ocells del delta de l'Ebre, edició 2.0. Parc Natural.
  social     Storchová, L. i Hořák, D. (2018). Life-history characteristics of European birds. doi 10.5061/dryad.n6k3n (CC0).
  activitat  Wilman, H. et al. (2014). EltonTraits 1.0. doi 10.6084/m9.figshare.3559887 (CC0). De dia o de nit, on busquen el menjar i el pes.
  on_menja   Cada lloc on hi passen com a mínim 3 de cada 10 estones. Només ocells.
El que cap document no diu queda en blanc: aquí no s'endevina res.
"""
import csv
import json
import re
import subprocess
import sys
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ARREL), str(ARREL / "scripts")]  # els tests el carreguen des de fora
from fauna.classificacio import CAMPS, FITXER  # noqa: E402
from fauna.identificador import carrega_llistes, carrega_vigilats, ALTRES_VIGILATS, PLANTES_VIGILADES, VIGILATS  # noqa: E402
from llista_especies import demana  # noqa: E402

DOCUMENTS = ARREL / "documents"
ICHN = "https://ichn.iec.cat/wp-content/uploads/"
CATALEG = ("2019/12/Ocells.pdf", "2025/09/Vertebrats_ocells_alloctons_no_establerts.pdf",
           "2026/05/Vertebrats_mamifers-a2603.pdf", "2026/01/Vertebrats_mamifers_alloctons_no_establerts-2512.pdf",
           "2025/09/Vertebrats_reptils-c2507.pdf", "2025/09/Vertebrats_reptils_alloctons_no_establerts-c2507.pdf",
           "2025/09/Vertebrats_amfibis-c2507.pdf", "2025/09/Vertebrats_amfibis_alloctons_no_establerts-c2507.pdf",
           "2025/07/Vertebrats_peixos_continentals-c2506.pdf", "2025/09/Vertebrats_peixos_alloctons_no_establerts-c2506.pdf",
           "2026/02/Vertebrats_peixos_marins-c2602.pdf", "2026/05/Molluscs_continentals-c2605.pdf",
           "2026/05/Molluscs_marins-c2605.pdf", "2026/05/Crustacis_decapodes-a2603.pdf",
           "2022/02/Crustacis_isopodes_continentals.pdf", "2022/02/Crustacis_branquiopodes.pdf",
           "2024/03/Crustacis_amfipodes_continentals.pdf", "2024/03/Crustacis_amfipodes_marins-c2401.pdf",
           "2026/05/Crustacis_estomatopodes-a2603.pdf", "2026/12/Crustacis_misidacis-c2611.pdf",
           "2026/09/Cnidaris-c2607.pdf", "2021/12/Ctenofors.pdf", "2024/09/Cordats_no_vertebrats_tunicats-c2407.pdf",
           "2023/01/Poliquets.pdf", "2020/11/Briozous.pdf", "2022/07/Esponges-c2204.pdf", "2025/05/Hirudinis.pdf",
           "2026/12/Plantes_vasculars-c2610.pdf", "2022/02/Algues_marines_rodofits.pdf",
           "2023/02/Algues_marines_feofits-c2301.pdf", "2025/07/Algues_marines_clorofits.pdf")
PARC = ("https://parcsnaturals.gencat.cat/web/.content/Xarxa-de-parcs/delta_de_lebre/coneix_nostra_feina/centre_documentacio/"
        "publicacions/revistes_i_butlletins/noticiari_ornitologic/Nova_Edicio_llista_patro_ocells_Delta2015_web.pdf")
TRETS = "https://zenodo.org/records/4935784/files/Life-history%20characteristics%20of%20European%20birds.txt?download=1"
HABITS = "https://ndownloader.figshare.com/files/5631081"
NOM = re.compile(r"\b([A-Z][a-z]+)(?: \([A-Z][a-z]+\))? ([a-z][a-z-]{2,})\b")
# El que diu la columna de l'origen, amb les maneres d'escriure-ho que surten als documents.
ORIGENS = (("invasora", r"invasora"), ("introduïda", r"a[l·]*[òo]cton\w*|introd[uü][iï]d[ao]|exòtic[ao]?"),
           ("autòctona", r"autòcton\w*|endèmic[ao]"), ("", r"criptogènic[ao]|domèstica?"))
ORIGEN = re.compile("|".join(f"(?P<o{i}>{patro})" for i, (_, patro) in enumerate(ORIGENS)), re.IGNORECASE)
# Aquest document només marca els que són de fora.
NOMES_MARCA_ELS_DE_FORA = "Vertebrats_peixos_marins"
FILA_PARC = re.compile(r"([A-Z][a-z]+ [a-z]+) .*?\s((?:Ab|AC|Ac|C|U|S|R),? ?(?:BR|BS|NbS|NbY|W|P)\b.*?)\s+(A|B|C[1-5]|D|E[1-3])\s*$")
ABUNDANCIES = ("ac", "r", "s", "u", "c", "ab")  # d'accidental a abundant
# Noms que GBIF no relaciona, o que un document escriu malament.
ALTRES_NOMS = {"Mareca strepera": "Anas strepera", "Curruca melanocephala": "Sylvia melanocephala",
               "Hydroprogne caspia": "Hydropogne caspia", "Phylloscopus sibillatrix": "Phylloscopus sibilatrix",
               "Saxicola rubicola": "Saxicola torquatus"}  # abans que se separessin, el d'Europa es deia així
EN_GRUP = {"GR": "gregària", "PA": "en parella", "SO": "solitària"}
CRIA = {"C": "en colònia", "SC": "en colònia laxa", "S": "sola"}

# Els noms del 2014 que GBIF no relaciona: només canvien de gènere, l'espècie és la mateixa.
NOMS_HABITS = {
    "Aquila fasciata": "Hieraaetus fasciatus", "Ardea alba": "Casmerodius albus", "Calidris falcinellus": "Limicola falcinellus",
    "Calidris pugnax": "Philomachus pugnax", "Cecropis daurica": "Hirundo daurica", "Chloris chloris": "Carduelis chloris",
    "Curruca cantillans": "Sylvia cantillans", "Cyanistes caeruleus": "Parus caeruleus", "Emberiza calandra": "Miliaria calandra",
    "Gelochelidon nilotica": "Sterna nilotica", "Hydrocoloeus minutus": "Larus minutus", "Leucophaeus atricilla": "Larus atricilla",
    "Linaria cannabina": "Carduelis cannabina", "Lophophanes cristatus": "Parus cristatus", "Microcarbo pygmaeus": "Phalacrocorax pygmeus",
    "Onychoprion anaethetus": "Sterna anaethetus", "Onychoprion fuscatus": "Sterna fuscata", "Pastor roseus": "Sturnus roseus",
    "Periparus ater": "Parus ater", "Ploceus ocularius": "Ploceus ocularis", "Ptyonoprogne rupestris": "Hirundo rupestris",
    "Spatula cyanoptera": "Anas cyanoptera", "Spinus spinus": "Carduelis spinus", "Sternula albifrons": "Sterna albifrons",
    "Thalasseus bengalensis": "Sterna bengalensis"}
ON_MENJA = {"a l'aigua": ("watbelowsurf", "wataroundsurf"), "a terra": ("ground",),
            "entre la vegetació": ("understory", "midhigh", "canopy"), "volant": ("aerial",)}
# La taula mira a quina alçada mengen: una oreneta que vola baix hi surt «entre la vegetació». Aquestes famílies i espècies cacen al vol.
CACEN_AL_VOL = {"Hirundinidae", "Apodidae", "Meropidae", "Caprimulgidae", "Falco peregrinus", "Glareola pratincola"}
# La taula només diu de nit les òlibes, els mussols i els enganyapastors. D'aquests, l'article de la Viquipèdia en català la contradiu.
ACTIVITATS = {"Nycticorax nycticorax": "crepuscular", "Scolopax rusticola": "crepuscular", "Burhinus oedicnemus": "nocturna",
              "Dendrocygna bicolor": "nocturna", "Dendrocygna viduata": "nocturna", "Dendrocygna autumnalis": ""}  # aquesta, a qualsevol hora
SENSE_PES = {"Gallus gallus"}  # el de la taula és el del gall salvatge de l'Àsia; una gallina en pesa el doble o més


def baixa(url, nom=None):
    cami = DOCUMENTS / (nom or url.rsplit("/", 1)[1])
    if not cami.exists():
        print("baixo", cami.name)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as resposta:
            cami.write_bytes(resposta.read())
    return cami


def text(cami, manera):
    return subprocess.run(["pdftotext", "-enc", "UTF-8", manera, str(cami), "-"], capture_output=True, check=True).stdout.decode("utf-8")


def diu(linia):
    """"autòctona", "introduïda", "invasora", "" si diu una altra cosa, o None si no diu res de l'origen."""
    trobat = ORIGEN.search(linia)
    return ORIGENS[int(trobat.lastgroup[1:])][0] if trobat else None


def origens(cami):
    """{espècie: origen}, d'un document del catàleg. Una cel·la de més d'una línia pot començar abans de la de l'espècie."""
    linies = [linia for linia in text(cami, "-table").splitlines() if linia.strip()]
    noms = [NOM.search(linia) for linia in linies]
    trobats = {}
    for i, (linia, nom) in enumerate(zip(linies, noms)):
        if not nom:
            continue
        que = diu(linia[nom.end():])
        # L'origen és la primera paraula de la cel·la: si no és en aquesta línia, és en una de les de sobre.
        for j in (i - 1, i - 2):
            if que is not None or j < 0 or noms[j]:
                break
            que = diu(linies[j])
        if que is None and cami.stem.startswith(NOMES_MARCA_ELS_DE_FORA):
            que = "autòctona"
        if que is not None:
            trobats.setdefault(f"{nom[1]} {nom[2]}", que)
    return trobats


def presencia(estatus):
    """Quan hi és una espècie, a partir de tots els estatus de les seves subespècies: {"BR": 4, "W": 5…}.

    BR hi cria i s'hi queda; BS hi cria i se'n va; NbS i NbY hi són sense criar, a l'estiu o tot l'any; P hi passa; W hi hiverna.
    El que és rar o accidental no compta si hi ha res de més habitual.
    """
    if max(estatus.values()) == 0:
        return "accidental"
    solen = {e for e, quant in estatus.items() if quant >= 2} or {e for e, quant in estatus.items() if quant == 1}
    if solen & {"BR", "NbY"} or ("W" in solen and "BS" in solen):
        return "tot l'any"
    return "estival" if "BS" in solen else "hivernant" if "W" in solen else "de pas" if "P" in solen else "estival"


def estatus_parc(cami):
    """{espècie: {estatus: abundància}} i les espècies de les categories A i B, que són les que hi han arribat soles.

    Una fila diu, per exemple, «Ab, W & P / S, NbS / Ac, BR A».
    """
    tots, soles = {}, set()
    for linia in text(cami, "-raw").replace("\f", "\n").splitlines():
        if fila := FILA_PARC.match(linia):
            quant = 0
            if fila[3] in "AB":
                soles.add(fila[1])
            for paraula in re.findall(r"\w+", fila[2]):
                if paraula.lower() in ABUNDANCIES:
                    quant = ABUNDANCIES.index(paraula.lower())
                else:
                    seus = tots.setdefault(fila[1], {})
                    seus[paraula] = max(quant, seus.get(paraula, 0))
    return tots, soles


def trets(cami):
    files = csv.DictReader(cami.read_text("latin-1").splitlines(), delimiter="\t")
    return {f["Species"].strip(): (EN_GRUP.get(f["Association outside the breeding season"], ""),
                                   CRIA.get(f["Association during nesting"], "")) for f in files}


def sinonims_segurs(especie, sinonims):
    """Dels sinònims de GBIF, només els que canvien de gènere: els altres poden ser una espècie veïna, i no valdria per a la mida ni els hàbits."""
    return [nom for nom in sinonims.get(especie, ()) if nom.split()[-1][:5] == especie.split()[-1][:5]]


def busca_segur(font, especie, sinonims):
    """El que en diu la font, o None."""
    return next((font[nom] for nom in (especie, ALTRES_NOMS.get(especie), NOMS_HABITS.get(especie), *sinonims_segurs(especie, sinonims)) if nom in font), None)


def habits(cami):
    """{espècie: {"activitat", "on_menja", "pes"}}, amb els noms de la taula. El que hi és deduït d'espècies semblants queda en blanc."""
    fets = {}
    for fila in csv.DictReader(cami.read_text("latin-1").splitlines(), delimiter="\t"):
        if nom := fila["Scientific"].strip():
            llocs = [lloc for lloc, estrats in ON_MENJA.items() if sum(int(fila[f"ForStrat-{e}"] or 0) for e in estrats) >= 30]
            if CACEN_AL_VOL & {nom, fila["BLFamilyLatin"]}:
                llocs = ["volant"]
            fets[nom] = {"activitat": {"0": "diürna", "1": "nocturna"}.get(fila["Nocturnal"], ""),
                         "on_menja": ", ".join(llocs) if fila["ForStrat-SpecLevel"] == "1" else "",
                         "pes": fila["BodyMass-Value"] if fila["BodyMass-SpecLevel"] == "1" else ""}
    return fets


def altres_noms(especies, claus):
    """{espècie: [sinònims]}, de GBIF: cada document fa servir els noms del seu any. Es guarden per no tornar-los a demanar."""
    cami = DOCUMENTS / "sinonims.json"
    fets = json.loads(cami.read_text("utf-8")) if cami.exists() else {}

    def demana_un(especie):
        files = demana(f"/species/{claus[especie]}/synonyms", limit=200)["results"]
        return list(dict.fromkeys(" ".join(f["canonicalName"].split()[:2]) for f in files if len(f.get("canonicalName", "").split()) > 1))

    falten = [e for e in especies if e not in fets]
    with ThreadPoolExecutor(max_workers=4) as fils:
        fets.update(zip(falten, fils.map(demana_un, falten)))
    cami.write_text(json.dumps(fets, ensure_ascii=False, indent=0), "utf-8")
    return fets


def main():
    DOCUMENTS.mkdir(exist_ok=True)
    llistes = carrega_llistes()
    especies = sorted({*llistes.ocells, *llistes.altres, *llistes.plantes})
    claus = {f["especie"]: f["clau_gbif"] for cami in (ARREL / "dades").glob("*.csv") if cami.stem.startswith(("ocells_", "altres_", "plantes_", "aquatiques_"))
             for f in csv.DictReader(cami.open(encoding="utf-8", newline=""))}
    del_cataleg = {}
    for cami in CATALEG:  # els no establerts van després: si surt als dos llocs, mana la llista de debò
        for especie, origen in origens(baixa(ICHN + cami)).items():
            del_cataleg.setdefault(especie, origen)
    del_parc, soles = estatus_parc(baixa(PARC))
    del_parc = {e: presencia(estatus) for e, estatus in del_parc.items()}
    for especie in soles:  # el catàleg es deixa algun ocell, com el pardal comú
        del_cataleg.setdefault(especie, "autòctona")
    socials = trets(baixa(TRETS, "ocells_europa.txt"))
    dels_habits = habits(baixa(HABITS, "BirdFuncDat.txt"))
    fonts = (del_cataleg, del_parc, socials)
    ocells = set(llistes.ocells)
    sinonims = altres_noms([e for e in especies if any(e not in f for f in (fonts if e in ocells else fonts[:1]))], claus)
    vigilats = carrega_vigilats(VIGILATS) | carrega_vigilats(ALTRES_VIGILATS) | carrega_vigilats(PLANTES_VIGILADES)

    def busca(font, especie, si_no):
        return next((font[nom] for nom in (especie, ALTRES_NOMS.get(especie), *sinonims.get(especie, ())) if nom in font), si_no)

    files = []
    for especie in especies:
        origen = "invasora" if especie in vigilats else busca(del_cataleg, especie, "")
        quan, (en_grup, cria) = busca(del_parc, especie, ""), busca(socials, especie, ("", ""))
        seus = especie in ocells and busca_segur(dels_habits, especie, sinonims) or {"activitat": "", "on_menja": ""}
        activitat = ACTIVITATS.get(especie, seus["activitat"])
        if any(valors := (origen, quan, en_grup, cria, activitat, seus["on_menja"])):
            files.append(dict(zip(CAMPS, (especie, *valors))))
    with FITXER.open("w", encoding="utf-8", newline="") as sortida:
        escriptor = csv.DictWriter(sortida, CAMPS, lineterminator="\n")
        escriptor.writeheader()
        escriptor.writerows(files)
    print(f"{len(files)} de {len(especies)} espècies a {FITXER}")
    for camp in CAMPS[1:]:
        print(f"  {camp}: {dict(Counter(f[camp] for f in files))}")


if __name__ == "__main__":
    main()
