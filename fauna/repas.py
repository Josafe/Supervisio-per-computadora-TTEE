"""El repàs d'una persona: confirma, corregeix o descarta cada animal que avisa o va a la cua (RF-11)."""
import csv
import json
import re
from collections import Counter
from pathlib import Path

from fauna.detector import IDENTIFICABLES, TIPUS
from fauna.filtres import Filtres, decideix, decideix_objecte
from fauna.revisio import AVISEN, CARPETES

CONFIRMADA, CORREGIDA, NO_OCELL, NO_SE = "confirmada", "corregida", "no_ocell", "no_se"
VEREDICTES = (CONFIRMADA, CORREGIDA, NO_OCELL, NO_SE)
COLUMNES = ["retall", "veredicte", "especie", "resultat"]
ALTRES_TIPUS = tuple(t for t in TIPUS if t not in IDENTIFICABLES)


def jutja(proposada, mes, veredicte, especie, filtres, llista, vigilats):
    """El que queda després que una persona miri un cas: (espècie, resultat).

    mes: d'1 a 12 o None. Un ValueError vol dir que la resposta no és vàlida.
    """
    if veredicte not in VEREDICTES:
        raise ValueError("veredicte desconegut")
    if veredicte in (NO_OCELL, NO_SE):
        return "", veredicte
    if veredicte == CONFIRMADA:
        especie = proposada
    # Pot no ser a la llista: justament es busquen espècies noves (RF-5).
    elif especie not in ALTRES_TIPUS and not re.fullmatch(r"[A-Z][a-z]+( [a-z-]+){1,2}", especie):
        raise ValueError("cal el nom científic, per exemple Egretta garzetta, o un tipus d'objecte")
    if especie in ALTRES_TIPUS:
        return especie, decideix_objecte(especie, filtres)
    # Una persona ja ha dit quina espècie és: la confiança és total.
    return especie, decideix(especie, mes, 1.0, filtres, llista, vigilats)


class Repas:
    """Els ocells per repassar d'una carpeta de resultats i el que n'ha dit la persona."""

    def __init__(self, carpeta, llista, vigilats):
        self.carpeta, self.llista, self.vigilats = Path(carpeta), llista, vigilats
        with (self.carpeta / "taula.csv").open(encoding="utf-8", newline="") as fitxer:
            taula = csv.DictReader(fitxer)
            if "retall" not in (taula.fieldnames or []):
                raise ValueError("aquests resultats són d'una versió anterior: torna a passar la revisió")
            casos = [fila for fila in taula if fila["resultat"] in CARPETES]
        # Primer els avisos; dins de cada grup, primer els més segurs.
        self.casos = sorted(casos, key=lambda c: (c["resultat"] not in AVISEN, -float(c["confianca"])))
        self.filtres = Filtres.de_dades(json.loads((self.carpeta / "filtres.json").read_text(encoding="utf-8")))
        self.fitxer = self.carpeta / "repas.csv"
        self.fets = {}
        if self.fitxer.exists():
            with self.fitxer.open(encoding="utf-8", newline="") as fitxer:
                self.fets = {fila["retall"]: fila for fila in csv.DictReader(fitxer)}

    def apunta(self, i, veredicte, especie=""):
        """Desa el veredicte d'un cas. Sense veredicte (None), l'esborra."""
        cas = self.casos[i]
        fets = dict(self.fets)
        if veredicte is None:
            fets.pop(cas["retall"], None)
        else:
            especie, que = jutja(cas["proposada"], int(cas["mes"]) if cas["mes"] else None, veredicte, especie,
                                 self.filtres, self.llista, self.vigilats)
            fets[cas["retall"]] = dict(zip(COLUMNES, (cas["retall"], veredicte, especie, que)))
        self._desa(fets)
        self.fets = fets

    def _desa(self, fets):
        provisional = self.fitxer.with_suffix(".tmp")
        with provisional.open("w", encoding="utf-8", newline="") as fitxer:
            taula = csv.DictWriter(fitxer, fieldnames=COLUMNES)
            taula.writeheader()
            taula.writerows(fets.values())
        provisional.replace(self.fitxer)  # si es talla a mitges, el repàs anterior no es perd

    def resum(self):
        """Què ha encertat el sistema en els casos ja repassats i quines espècies avisen de debò."""
        identificats = encerts = avisos = avisos_certs = de_la_cua = 0
        especies = Counter()
        for cas in self.casos:
            fet = self.fets.get(cas["retall"])
            if fet is None or fet["veredicte"] == NO_SE:
                continue
            identificats += 1
            encerts += fet["veredicte"] == CONFIRMADA
            # Un avís és bo si l'ocell havia d'avisar, encara que l'espècie proposada fos una altra.
            cert = fet["resultat"] in AVISEN
            if cas["resultat"] in AVISEN:
                avisos += 1
                avisos_certs += cert
            else:
                de_la_cua += cert
            if cert:
                especies[fet["especie"]] += 1
        return {"total": len(self.casos), "repassats": sum(c["retall"] in self.fets for c in self.casos),
                "identificats": identificats, "encerts": encerts, "avisos": avisos, "avisos_certs": avisos_certs, "de_la_cua": de_la_cua,
                "especies": especies.most_common()}
