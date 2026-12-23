"""Qui pot entrar a l'aplicació (RF-20). La contrasenya es demana aquí i no es veu mentre s'escriu.

Ús: .venv/Scripts/python scripts/usuaris.py              diu quins usuaris hi ha
    .venv/Scripts/python scripts/usuaris.py crea NOM
    .venv/Scripts/python scripts/usuaris.py clau NOM     canvia la contrasenya i tanca les seves sessions
    .venv/Scripts/python scripts/usuaris.py treu NOM     treu l'usuari; el que ha repassat es conserva
"""
import argparse
import sys
from getpass import getpass
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.basedades import BaseDades, Conflicte, NoExisteix  # noqa: E402
from fauna.usuaris import MINIM, resum_clau  # noqa: E402


def demana_clau(pregunta=getpass):
    clau = pregunta(f"Contrasenya ({MINIM} caràcters o més; una frase va bé): ")
    resum = resum_clau(clau)
    if pregunta("Torna-la a escriure: ") != clau:
        raise ValueError("les dues contrasenyes no són iguals")
    return resum


def fes(bd, accio, nom, pregunta=getpass):
    """Retorna què s'ha fet."""
    if accio is None:
        return "\n".join(f"{u['nom']} (creat el {u['creat'][:10]})" for u in bd.usuaris()) or "Encara no hi ha cap usuari."
    nom = (nom or "").strip()
    if not nom or len(nom) > 100 or not nom.isprintable():
        raise ValueError("falta el nom de l'usuari, o no és vàlid")
    if accio == "crea":
        if bd.usuari(nom):
            raise Conflicte(f"ja hi ha un usuari que es diu {nom}")
        bd.crea_usuari(nom, demana_clau(pregunta))
        return f"Fet: {nom} ja pot entrar."
    if accio == "clau":
        if not bd.usuari(nom):
            raise NoExisteix(f"no hi ha cap usuari que es digui {nom}")
        bd.canvia_clau(nom, demana_clau(pregunta))
        return f"Fet: contrasenya canviada. {nom} ha de tornar a entrar a tot arreu."
    bd.esborra_usuari(nom)
    return f"Fet: {nom} ja no pot entrar."


def main():
    opcions = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcions.add_argument("accio", nargs="?", choices=["crea", "clau", "treu"])
    opcions.add_argument("nom", nargs="?")
    triades = opcions.parse_args()
    try:
        print(fes(BaseDades(ARREL / "resultats" / "fauna.db"), triades.accio, triades.nom))
    except (ValueError, Conflicte, NoExisteix) as error:
        sys.exit(f"No s'ha fet: {error}")


if __name__ == "__main__":
    main()
