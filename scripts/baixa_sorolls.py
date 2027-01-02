"""Sorolls gravats de debò, amb llicència lliure, per repetir la prova del soroll (docs/resultats.md, 63).

--llista tria les gravacions i en fa dades/sorolls.csv: llegeix els índexs, i no en baixa cap.
Sense res, baixa a imatges/sorolls les que diu la llista. De cada zip només n'agafa els trossos que toquen.

Que a les dels telèfons no s'hi sent cap ocell ho van dir les persones que les van escoltar per a la prova Bird Audio Detection de 2016.

Ús: python scripts/baixa_sorolls.py [--llista]
"""
import argparse
import csv
import io
import random
import re
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
LLISTA = ARREL / "dades" / "sorolls.csv"
SOROLLS = ARREL / "imatges" / "sorolls"
MIDA_MAXIMA = 40_000_000
COLUMNES = ["fitxer", "tipus", "aparell", "segons", "bytes", "autor", "llicencia", "origen", "url", "dins"]

WARBLR = "https://archive.org/download/warblrb10k_public/warblrb10k_public_wav.zip"
ETIQUETES = "https://ndownloader.figshare.com/files/6035817"
VENT = "https://zenodo.org/api/records/6687982/files/wind_noise_dataset.zip/content"
DEMAND = "https://zenodo.org/api/records/1227121/files/{}_48k.zip/content"
ESC = "https://raw.githubusercontent.com/karolpiczak/ESC-50/master/"


def demana(url, **capcaleres):
    peticio = urllib.request.Request(url, headers={"User-Agent": "audio-dataset/1.0", **capcaleres})
    return urllib.request.urlopen(peticio, timeout=60)


class Remot(io.RawIOBase):
    """Un fitxer d'internet que es llegeix a trossos, perquè zipfile no l'hagi de tenir sencer."""

    def __init__(self, url):
        with demana(url, Range="bytes=0-0") as resposta:
            self.mida, self.url = int(resposta.headers["Content-Range"].split("/")[1]), resposta.geturl()
        self.lloc = 0

    def readable(self):
        return True

    seekable = readable

    def tell(self):
        return self.lloc

    def seek(self, on, des_de=0):
        self.lloc = on + (0, self.lloc, self.mida)[des_de]
        return self.lloc

    def readinto(self, espai):
        fi = min(self.lloc + len(espai), self.mida)
        if fi <= self.lloc:
            return 0
        with demana(self.url, Range=f"bytes={self.lloc}-{fi - 1}") as resposta:
            tros = resposta.read(fi - self.lloc)
        espai[:len(tros)] = tros
        self.lloc += len(tros)
        return len(tros)


def obre(url):
    return zipfile.ZipFile(io.BufferedReader(Remot(url), 1 << 18))


def text(url):
    with demana(url) as resposta:
        return resposta.read(5_000_000).decode("utf-8")


def telefons(atzar, quants=60, tipus="de tot, sense ocells", menys=()):
    sense_ocell = {f["itemid"] for f in csv.DictReader(io.StringIO(text(ETIQUETES))) if f["hasbird"] == "0"}
    dins = sorted((i for i in obre(WARBLR).infolist() if Path(i.filename).stem in sense_ocell and i.filename not in menys), key=lambda i: i.filename)
    for i in atzar.sample(dins, quants):
        yield {"fitxer": f"telefon/{Path(i.filename).stem}.wav", "tipus": tipus, "aparell": "telèfons",
               "segons": round(i.file_size / 88200), "bytes": i.compress_size, "autor": "Dan Stowell i usuaris de Warblr",
               "llicencia": "CC BY 4.0", "origen": "https://archive.org/details/warblrb10k_public", "url": WARBLR, "dins": i.filename}


def vent(atzar, quants=30):
    dins = [i for i in obre(VENT).infolist() if "mobilephone" in i.filename and i.filename.endswith(".wav")]
    for carpeta, nom in (("normal_wind", "vent"), ("strong_wind", "vent fort")):
        per_gravacio = {}
        for i in sorted(dins, key=lambda i: i.filename):
            if f"/{carpeta}/" in i.filename:
                per_gravacio.setdefault(Path(i.filename).stem.split("_")[0], []).append(i)
        for trossos in per_gravacio.values():
            atzar.shuffle(trossos)
        torns = [t[k] for k in range(max(map(len, per_gravacio.values()))) for t in per_gravacio.values() if k < len(t)]
        for i in torns[:quants]:  # de tantes gravacions diferents com es pugui
            yield {"fitxer": f"{carpeta}/{Path(i.filename).stem}.wav", "tipus": nom, "aparell": "telèfons", "segons": 3, "bytes": i.compress_size,
                   "autor": "Yang", "llicencia": "CC BY 4.0", "origen": "https://zenodo.org/records/6687982", "url": VENT, "dins": i.filename}


def onades_i_pluja(atzar, quants=25):
    autors = {nom: (origen, autor, {"CC0": "CC0", "CC-BY": "CC BY 3.0"}.get(llicencia)) for nom, origen, autor, llicencia in
              re.findall(r"- \[([\w-]+)\.ogg\]:.*\((https?://\S+)\) by (.+) \[([^\]]+)\]", text(ESC + "LICENSE"))}
    clips = [c for c in csv.DictReader(io.StringIO(text(ESC + "meta/esc50.csv"))) if c["esc10"] == "True"]
    for categoria, nom in (("rain", "pluja"), ("sea_waves", "onades")):
        per_gravacio = {c["src_file"]: c for c in clips if c["category"] == categoria}
        for c in atzar.sample(sorted(per_gravacio.values(), key=lambda c: c["filename"]), quants):
            origen, autor, llicencia = autors[c["filename"].rsplit("-", 1)[0]]
            if not llicencia:
                continue
            yield {"fitxer": f"{categoria}/{c['filename']}", "tipus": nom, "aparell": "diversos", "segons": 5, "bytes": 441044, "autor": autor,
                   "llicencia": llicencia, "origen": origen, "url": ESC + "audio/" + c["filename"], "dins": ""}


def llargs():
    for lloc, nom in (("NRIVER", "riu"), ("NFIELD", "camp obert"), ("STRAFFIC", "trànsit"), ("SPSQUARE", "plaça amb gent")):
        url = DEMAND.format(lloc)
        i = obre(url).getinfo(f"{lloc}/ch01.wav")
        yield {"fitxer": f"llargs/{lloc}.wav", "tipus": nom, "aparell": "micròfon bo", "segons": 300, "bytes": i.compress_size,
               "autor": "Thiemann, Ito i Vincent", "llicencia": "CC BY 4.0", "origen": "https://zenodo.org/records/1227121", "url": url, "dins": i.filename}


def fes_llista():
    atzar = random.Random(7)
    files = [*telefons(atzar), *vent(atzar), *onades_i_pluja(atzar), *llargs()]
    files += telefons(random.Random(8), 120, "telèfons, per comprovar", {f["dins"] for f in files})  # docs/resultats.md, 65
    with LLISTA.open("w", encoding="utf-8", newline="") as fitxer:
        sortida = csv.DictWriter(fitxer, COLUMNES, lineterminator="\n")
        sortida.writeheader()
        sortida.writerows(files)
    for tipus in dict.fromkeys(f["tipus"] for f in files):
        seus = [f for f in files if f["tipus"] == tipus]
        print(f"{tipus:22} {len(seus):>3} gravacions {sum(f['segons'] for f in seus) / 60:5.1f} min {sum(f['bytes'] for f in seus) / 1e6:6.1f} MB")
    print(f"{'TOT':22} {len(files):>3} gravacions {sum(f['segons'] for f in files) / 60:5.1f} min {sum(f['bytes'] for f in files) / 1e6:6.1f} MB")


def baixa(url, files):
    """Totes les d'un mateix lloc, d'una en una."""
    paquet = obre(url) if files[0]["dins"] else None
    for f in files:
        desti = SOROLLS / f["fitxer"]
        if desti.exists():
            continue
        if paquet:
            if paquet.getinfo(f["dins"]).file_size > MIDA_MAXIMA:
                continue
            contingut = paquet.read(f["dins"])
        else:
            with demana(f["url"]) as resposta:
                contingut = resposta.read(MIDA_MAXIMA)
        desti.parent.mkdir(parents=True, exist_ok=True)
        desti.write_bytes(contingut)
        time.sleep(0.3)


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--llista", action="store_true")
    if opcions.parse_args().llista:
        return fes_llista()
    with LLISTA.open(encoding="utf-8", newline="") as fitxer:
        files = list(csv.DictReader(fitxer))
    llocs = {}
    for f in files:
        if not (SOROLLS / f["fitxer"]).exists():
            llocs.setdefault(f["url"] if f["dins"] else "solts", []).append(f)
    feines = [(url, seus[k::3]) for url, seus in llocs.items() for k in range(3) if seus[k::3]]
    with ThreadPoolExecutor(max_workers=4) as fils:
        list(fils.map(lambda feina: baixa(*feina), feines))
    print(f"{sum((SOROLLS / f['fitxer']).exists() for f in files)} sorolls de {len(files)}")


if __name__ == "__main__":
    main()
