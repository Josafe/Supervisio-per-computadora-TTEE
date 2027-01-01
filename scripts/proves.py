"""Passa totes les proves, les de Python, les de la web i les de les pantalles al navegador, en grups que van alhora.

    .venv/Scripts/python -X utf8 scripts/proves.py

Acaba amb 0 només si han passat totes.
"""
import ast
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
# Els fitxers lents van a part, trossejats en aquest nombre de grups. La resta es reparteix en dos.
LENTS = {"test_directe": 3, "test_ronda": 3, "test_api": 1, "test_video": 1}


def proves(fitxer):
    """Els noms complets de les proves d'un fitxer, sense carregar-lo."""
    arbre = ast.parse(fitxer.read_text(encoding="utf-8"))
    return [f"tests.{fitxer.stem}.{classe.name}.{f.name}"
            for classe in arbre.body if isinstance(classe, ast.ClassDef)
            for f in classe.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith("test")]


def grups():
    fitxers = sorted((ARREL / "tests").glob("test_*.py"))
    for f in fitxers:
        if n := LENTS.get(f.stem):
            totes = proves(f)
            yield from ((f"{f.stem} {k + 1}/{n}", totes[k::n]) for k in range(n))
    resta = [f for f in fitxers if f.stem not in LENTS]
    for k in range(2):
        yield f"la resta {k + 1}/2", [p for f in resta[k::2] for p in proves(f)]


def executa(nom, ordre, carpeta, esperades=None):
    inici = time.monotonic()
    r = subprocess.run(ordre, cwd=carpeta, capture_output=True, text=True, encoding="utf-8", errors="replace")
    text = r.stdout + r.stderr
    fetes = re.search(r"^Ran (\d+) test", text, re.M) if esperades is not None else re.search(r"^\S* ?pass (\d+)", text, re.M)
    fetes = int(fetes[1]) if fetes else 0
    be = r.returncode == 0 and (esperades is None or fetes == esperades)
    print(f"{'bé  ' if be else 'MAL '} {nom}: {fetes or ''} ({time.monotonic() - inici:.0f} s)", flush=True)
    return be, fetes, "" if be else f"\n--- {nom}\n{text[-4000:]}"


def main():
    python = [sys.executable, "-X", "utf8", "-m", "unittest"]
    npm = shutil.which("npm")
    feines = [(nom, python + llista, ARREL, len(llista)) for nom, llista in grups() if llista]
    if npm:
        feines += [("tipus de la web", [npm, "run", "check"], ARREL / "web"), ("web", [npm, "test"], ARREL / "web")]
    with ThreadPoolExecutor(len(feines) + 1) as fils:
        fets = [fils.submit(executa, *f) for f in feines]
        if npm:
            # El navegador carrega molt l'ordinador, i les càmeres en directe van amb el rellotge: no van alhora.
            wait([fet for fet, f in zip(fets, feines) if f[0].startswith("test_directe")])
            fets.append(fils.submit(executa, "pantalles", [npm, "run", "pantalles"], ARREL / "web"))
        fets = [fet.result() for fet in fets]
    print("".join(error for _, _, error in fets))
    if not npm:
        print("No s'ha trobat npm: les proves de la web NO s'han passat.")
    be = bool(npm) and all(f[0] for f in fets)
    print(f"{'Totes bé' if be else 'N’hi ha que fallen'}: {sum(f[1] for f in fets)} proves.")
    return 0 if be else 1


if __name__ == "__main__":
    sys.exit(main())
