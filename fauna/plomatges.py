"""Diu si una au és mascle o femella, adulta o jove, o quin plomatge porta, a partir del vector de BioCLIP 2 (RF-47).

Només de les espècies que van passar la prova amb fotos (docs/resultats.md, 42). Les regles les fa scripts/mesura_plomatges.py --desa.
"""
import json
import math
from functools import cache
from pathlib import Path

REGLES = Path(__file__).resolve().parent.parent / "dades" / "plomatges.json"
SEGUR = 0.8  # per sota, no se sap
ESPECIE_SEGURA = 0.7  # si el nom pot ser un altre, el sexe o l'edat no volen dir res
MINIM = 48  # píxels de llarg de l'au: les regles s'han fet i provat amb aus que els tenien


@cache
def regles():
    """{espècie: {"prova": sexe, edat o plomatge, "etiquetes": [les dues], "pesos": [...], "biaix"}}"""
    return json.loads(REGLES.read_text(encoding="utf-8"))


def diu(especie, seguretat, caixa, vector):
    """{"prova", "etiqueta", "seguretat"}. None si d'aquesta espècie no se'n sap, i etiqueta None si es mira però no és prou segur."""
    regla = regles().get(especie)
    if not regla or seguretat < ESPECIE_SEGURA:
        return None
    x1, y1, x2, y2 = caixa
    if max(x2 - x1, y2 - y1) < MINIM:
        return {"prova": regla["prova"], "etiqueta": None, "seguretat": None}
    suma = sum(p * v for p, v in zip(regla["pesos"], vector, strict=True)) + regla["biaix"]
    segona = 1 / (1 + math.exp(-max(-60, min(60, suma))))
    quina, seguretat = (1, segona) if segona >= 0.5 else (0, 1 - segona)
    return {"prova": regla["prova"], "etiqueta": regla["etiquetes"][quina] if seguretat >= SEGUR else None, "seguretat": seguretat}
