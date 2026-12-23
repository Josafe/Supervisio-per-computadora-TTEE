"""La base de dades de les anàlisis (RF-14): un sol fitxer SQLite.

  analisis   una per encàrrec, amb una còpia dels filtres i dels models amb què s'ha fet
  fitxers    les fotos i els vídeos de cada anàlisi
  objectes   el que s'hi ha trobat i, si ja s'ha repassat, què n'ha dit la persona

Un avís no té taula pròpia: és un objecte amb un resultat que avisa.
Els filtres amb nom continuen a filtres/NOM.json, que també fan servir els scripts.
"""
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from fauna.filtres import DESCARTAT, REGISTRAT
from fauna.repas import ALTRES_TIPUS, NO_OCELL, NO_SE
from fauna.revisio import A_LA_CUA, AVISEN

PREPARANT, PENDENT, EN_MARXA, FETA, FALLADA, CANCELLADA = (
    "preparant", "pendent", "en_marxa", "feta", "fallada", "cancellada")
VERSIO = 1
ESQUEMA = """
CREATE TABLE analisis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    creada TEXT NOT NULL,
    acabada TEXT,
    estat TEXT NOT NULL,
    fet INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    data TEXT,
    mes INTEGER,
    filtres_nom TEXT NOT NULL,
    filtres TEXT NOT NULL,
    models TEXT,
    carpeta TEXT UNIQUE
);
CREATE TABLE fitxers (
    analisi INTEGER NOT NULL REFERENCES analisis(id) ON DELETE CASCADE,
    numero INTEGER NOT NULL,
    nom TEXT NOT NULL,
    rebut INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    PRIMARY KEY (analisi, numero),
    UNIQUE (analisi, nom)
);
CREATE TABLE objectes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    analisi INTEGER NOT NULL REFERENCES analisis(id) ON DELETE CASCADE,
    fitxer TEXT NOT NULL,
    numero INTEGER NOT NULL,
    tipus TEXT NOT NULL,
    data TEXT,
    mes INTEGER,
    proposada TEXT NOT NULL,
    confianca REAL NOT NULL,
    resultat TEXT NOT NULL,
    altres TEXT NOT NULL,
    caixa TEXT,
    primer_segon REAL,
    fotogrames INTEGER,
    vots INTEGER,
    retall TEXT NOT NULL,
    veredicte TEXT,
    especie TEXT,
    resultat_repas TEXT,
    repassat TEXT
);
CREATE INDEX objectes_analisi ON objectes(analisi);
CREATE INDEX objectes_resultat ON objectes(resultat, veredicte);
"""


class NoExisteix(LookupError):
    pass


class Conflicte(Exception):
    """L'anàlisi no està en un estat que ho permeti."""


def ara():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _marques(valors):
    return ", ".join("?" * len(valors))


class BaseDades:
    def __init__(self, cami):
        self.cami = Path(cami)
        self.cami.parent.mkdir(parents=True, exist_ok=True)
        with self._obre() as con:
            versio = con.execute("PRAGMA user_version").fetchone()[0]
            if versio == 0:
                con.executescript(f"BEGIN; {ESQUEMA} PRAGMA user_version = {VERSIO}; COMMIT;")
            elif versio != VERSIO:
                raise RuntimeError(f"la base de dades és de la versió {versio} i el programa espera la {VERSIO}")

    @contextmanager
    def _obre(self):
        """Una connexió per operació: les peticions i les anàlisis van en fils diferents."""
        con = sqlite3.connect(self.cami, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            con.execute("PRAGMA foreign_keys = ON")
            with con:  # desa si tot va bé i ho desfà tot si no
                yield con
        finally:
            con.close()

    # --- anàlisis

    def crea(self, nom, filtres_nom, filtres, data=None, mes=None):
        with self._obre() as con:
            return con.execute(
                "INSERT INTO analisis (nom, creada, estat, data, mes, filtres_nom, filtres) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (nom, ara(), PREPARANT, data and str(data), data.month if data else mes, filtres_nom,
                 json.dumps(asdict(filtres), ensure_ascii=False))).lastrowid

    def analisi(self, id_analisi):
        with self._obre() as con:
            fila = con.execute("SELECT * FROM analisis WHERE id = ?", (id_analisi,)).fetchone()
            if fila is None:
                raise NoExisteix("aquesta anàlisi no existeix")
            fitxers = con.execute("SELECT numero, nom, rebut, error FROM fitxers WHERE analisi = ? ORDER BY numero",
                                  (id_analisi,)).fetchall()
            return {**self._resum(con, fila), "filtres": json.loads(fila["filtres"]),
                    "models": json.loads(fila["models"] or "null"),
                    "fitxers": [{**f, "rebut": bool(f["rebut"])} for f in map(dict, fitxers)]}

    def analisis(self, limit=50, salta=0):
        """Retorna (quantes n'hi ha, les demanades), de més nova a més antiga."""
        with self._obre() as con:
            files = con.execute("SELECT * FROM analisis ORDER BY id DESC LIMIT ? OFFSET ?", (limit, salta)).fetchall()
            return (con.execute("SELECT count(*) FROM analisis").fetchone()[0], [self._resum(con, f) for f in files])

    def _resum(self, con, fila):
        """Una anàlisi sense la còpia dels filtres, amb el recompte del que s'hi ha trobat."""
        comptes = con.execute(f"""
            SELECT count(*) objectes,
                   coalesce(sum(resultat IN ({_marques(AVISEN)})), 0) avisos,
                   coalesce(sum(resultat IN ({_marques(A_LA_CUA)})), 0) cua,
                   coalesce(sum(retall != '' AND veredicte IS NULL), 0) per_repassar
            FROM objectes WHERE analisi = ?""", (*AVISEN, *A_LA_CUA, fila["id"])).fetchone()
        camps = ("id", "nom", "creada", "acabada", "estat", "fet", "total", "error", "data", "mes", "filtres_nom")
        return {**{c: fila[c] for c in camps}, **dict(comptes)}

    def carpeta(self, id_analisi):
        """El nom de la carpeta de resultats, o None si no en té."""
        with self._obre() as con:
            fila = con.execute("SELECT carpeta FROM analisis WHERE id = ?", (id_analisi,)).fetchone()
        if fila is None:
            raise NoExisteix("aquesta anàlisi no existeix")
        return fila["carpeta"]

    def canvia(self, id_analisi, des_de, estat, error=None):
        """Canvia l'estat només si ara és un dels de des_de. Retorna si s'ha canviat."""
        acabada = ara() if estat in (FALLADA, CANCELLADA) else None
        with self._obre() as con:
            return con.execute(
                f"UPDATE analisis SET estat = ?, error = ?, acabada = ? WHERE id = ? AND estat IN ({_marques(des_de)})",
                (estat, error, acabada, id_analisi, *des_de)).rowcount == 1

    # --- fitxers

    def afegeix_fitxer(self, id_analisi, nom):
        """Reserva un número per a un fitxer que es començarà a rebre."""
        with self._obre() as con:
            con.execute("BEGIN IMMEDIATE")
            self._exigeix_preparant(con, id_analisi)
            numero = con.execute("SELECT coalesce(max(numero), 0) + 1 FROM fitxers WHERE analisi = ?",
                                 (id_analisi,)).fetchone()[0]
            try:
                con.execute("INSERT INTO fitxers (analisi, numero, nom) VALUES (?, ?, ?)", (id_analisi, numero, nom))
            except sqlite3.IntegrityError:
                raise Conflicte(f"ja hi ha un fitxer que es diu {nom}") from None
            return numero

    def fitxer_rebut(self, id_analisi, numero):
        with self._obre() as con:
            con.execute("BEGIN IMMEDIATE")
            self._exigeix_preparant(con, id_analisi)
            con.execute("UPDATE fitxers SET rebut = 1 WHERE analisi = ? AND numero = ?", (id_analisi, numero))

    def treu_fitxer(self, id_analisi, numero):
        with self._obre() as con:
            con.execute("DELETE FROM fitxers WHERE analisi = ? AND numero = ?", (id_analisi, numero))

    def encua(self, id_analisi):
        """Ja s'han rebut tots els fitxers: es pot analitzar."""
        with self._obre() as con:
            con.execute("BEGIN IMMEDIATE")
            self._exigeix_preparant(con, id_analisi)
            quants, rebuts = con.execute("SELECT count(*), coalesce(sum(rebut), 0) FROM fitxers WHERE analisi = ?",
                                         (id_analisi,)).fetchone()
            if not quants:
                raise Conflicte("encara no hi ha cap fitxer")
            if rebuts != quants:
                raise Conflicte("encara s'està rebent algun fitxer")
            con.execute("UPDATE analisis SET estat = ? WHERE id = ?", (PENDENT, id_analisi))

    @staticmethod
    def _exigeix_preparant(con, id_analisi):
        fila = con.execute("SELECT estat FROM analisis WHERE id = ?", (id_analisi,)).fetchone()
        if fila is None:
            raise NoExisteix("aquesta anàlisi no existeix")
        if fila["estat"] != PREPARANT:
            raise Conflicte("aquesta anàlisi ja no admet canvis")

    # --- el que fa servir qui analitza

    def recupera(self):
        """En engegar: el que va quedar a mitges no es pot continuar.

        Retorna (les que encara esperen torn, les que es van tallar mentre s'analitzaven).
        """
        with self._obre() as con:
            tallades = [f["id"] for f in con.execute("SELECT id FROM analisis WHERE estat = ?", (EN_MARXA,))]
            con.execute("UPDATE analisis SET estat = ?, acabada = ?, error = ? WHERE estat IN (?, ?)",
                        (FALLADA, ara(), "el programa es va tancar abans d'acabar", PREPARANT, EN_MARXA))
            return [f["id"] for f in con.execute("SELECT id FROM analisis WHERE estat = ?", (PENDENT,))], tallades

    def seguent(self):
        """Agafa l'anàlisi que fa més que espera i la marca en marxa. Retorna l'id o None."""
        with self._obre() as con:
            fila = con.execute("""
                UPDATE analisis SET estat = ? WHERE id = (SELECT min(id) FROM analisis WHERE estat = ?)
                RETURNING id""", (EN_MARXA, PENDENT)).fetchone()
            return fila and fila["id"]

    def progres(self, id_analisi, fet, total):
        """Apunta el progrés. Retorna False si algú l'ha cancel·lada."""
        with self._obre() as con:
            return con.execute("UPDATE analisis SET fet = ?, total = ? WHERE id = ? AND estat = ?",
                               (fet, total, id_analisi, EN_MARXA)).rowcount == 1

    def acaba(self, id_analisi, files, errors, models, carpeta):
        """Desa tots els resultats de cop, o cap si l'han cancel·lada. Retorna si s'han desat.

        files: les de fauna.passada. errors: {número de fitxer: per què no s'ha pogut obrir}.
        """
        with self._obre() as con:
            fila = con.execute("""
                UPDATE analisis SET estat = ?, acabada = ?, fet = total, models = ?, carpeta = ?
                WHERE id = ? AND estat = ? RETURNING data""",
                (FETA, ara(), json.dumps(models), carpeta, id_analisi, EN_MARXA)).fetchone()
            if fila is None:
                return False
            con.executemany("UPDATE fitxers SET error = ? WHERE analisi = ? AND numero = ?",
                            [(error, id_analisi, numero) for numero, error in errors.items()])
            self._desa_objectes(con, id_analisi, files, fila["data"])
            return True

    def importa(self, carpeta, filtres, files, respostes):
        """Una carpeta feta pels scripts, amb el seu repas.csv. Retorna False si ja hi era. Tot o res."""
        with self._obre() as con:
            con.execute("BEGIN IMMEDIATE")
            if con.execute("SELECT 1 FROM analisis WHERE carpeta = ?", (carpeta,)).fetchone():
                return False
            noms = list(dict.fromkeys(_nom(f) for f in files))
            id_analisi = con.execute(
                """INSERT INTO analisis (nom, creada, acabada, estat, fet, total, filtres_nom, filtres, carpeta)
                   VALUES (?, ?, ?, ?, ?, ?, '', ?, ?)""",
                (carpeta, ara(), ara(), FETA, len(noms), len(noms), json.dumps(asdict(filtres), ensure_ascii=False),
                 carpeta)).lastrowid
            con.executemany("INSERT INTO fitxers (analisi, numero, nom, rebut) VALUES (?, ?, ?, 1)",
                            [(id_analisi, i, nom) for i, nom in enumerate(noms, 1)])
            self._desa_objectes(con, id_analisi, files, None)
            con.executemany(
                """UPDATE objectes SET veredicte = ?, especie = ?, resultat_repas = ?, repassat = ?
                   WHERE analisi = ? AND retall = ? AND retall != ''""",
                [(r["veredicte"], r["especie"], r["resultat"], ara(), id_analisi, r["retall"]) for r in respostes])
            return True

    @staticmethod
    def _desa_objectes(con, id_analisi, files, data):
        camps = ("fitxer", "numero", "tipus", "data", "mes", "proposada", "confianca", "resultat", "altres", "caixa",
                 "primer_segon", "fotogrames", "vots", "retall")
        con.executemany(f"INSERT INTO objectes (analisi, {', '.join(camps)}) VALUES (?, {_marques(camps)})",
                        [(id_analisi, *(f[c] for c in camps)) for f in (_objecte(f, data) for f in files)])

    # --- objectes i repàs

    def objectes(self, analisi=None, grup=None, tipus=None, especie=None, repassat=None, limit=50, salta=0):
        """Retorna (quants n'hi ha, els demanats): primer els avisos i, dins de cada grup, els més segurs."""
        on, valors = [], []

        def filtra(condicio, *nous):
            on.append(condicio)
            valors.extend(nous)

        if analisi is not None:
            filtra("analisi = ?", analisi)
        if grup is not None:
            resultats = {"avis": AVISEN, "cua": A_LA_CUA, "repas": AVISEN | A_LA_CUA}[grup]
            filtra(f"resultat IN ({_marques(resultats)})", *resultats)
        if tipus is not None:
            filtra("tipus = ?", tipus)
        if especie is not None:
            filtra("CASE WHEN veredicte IS NULL THEN proposada ELSE especie END = ?", especie)
        if repassat is not None:
            filtra("veredicte IS NOT NULL" if repassat else "veredicte IS NULL")
        condicio = " WHERE " + " AND ".join(on) if on else ""
        with self._obre() as con:
            total = con.execute("SELECT count(*) FROM objectes" + condicio, valors).fetchone()[0]
            files = con.execute(
                f"""SELECT * FROM objectes{condicio}
                    ORDER BY resultat IN ({_marques(AVISEN)}) DESC, confianca DESC, id LIMIT ? OFFSET ?""",
                (*valors, *AVISEN, limit, salta)).fetchall()
        return total, [_llegible(f) for f in files]

    def objecte(self, id_objecte):
        with self._obre() as con:
            fila = con.execute("SELECT * FROM objectes WHERE id = ?", (id_objecte,)).fetchone()
        if fila is None:
            raise NoExisteix("aquest objecte no existeix")
        return _llegible(fila)

    def retall(self, id_objecte):
        """(carpeta de resultats, camí del retall a dins), o NoExisteix si no en té."""
        with self._obre() as con:
            fila = con.execute("SELECT a.carpeta, o.retall FROM objectes o JOIN analisis a ON a.id = o.analisi "
                               "WHERE o.id = ? AND o.retall != ''", (id_objecte,)).fetchone()
        if fila is None:
            raise NoExisteix("aquest objecte no té retall")
        return fila["carpeta"], fila["retall"]

    def apunta(self, id_objecte, veredicte, especie=None, resultat=None):
        """Desa el repàs d'una persona. Sense veredicte (None), l'esborra."""
        with self._obre() as con:
            con.execute("UPDATE objectes SET veredicte = ?, especie = ?, resultat_repas = ?, repassat = ? WHERE id = ?",
                        (veredicte, especie, resultat, veredicte and ara(), id_objecte))

    def especies(self):
        """Les espècies d'ocell vistes. No hi compten les dubtoses que ningú no ha repassat.

        «vegades» són ocells trobats, no individus: el mateix ocell pot sortir en moltes fotos.
        """
        fora = (NO_OCELL, NO_SE)
        with self._obre() as con:
            return [dict(f) for f in con.execute(f"""
                SELECT nom especie, count(*) vegades, sum(veredicte IS NOT NULL) confirmades,
                       min(data) primera, max(data) ultima
                FROM (SELECT veredicte, data, CASE WHEN veredicte IS NULL THEN proposada ELSE especie END nom
                      FROM objectes
                      WHERE CASE WHEN veredicte IS NULL
                                 THEN tipus = 'ocell' AND resultat NOT IN (?, ?, 'dubtosa')
                                 ELSE veredicte NOT IN (?, ?) END)
                WHERE nom NOT IN ({_marques(ALTRES_TIPUS)})
                GROUP BY nom ORDER BY vegades DESC, nom""", (DESCARTAT, REGISTRAT, *fora, *ALTRES_TIPUS))]


def _nom(fila):
    return fila.get("foto") or fila.get("video") or ""


def _objecte(fila, data_analisi):
    """Passa una fila de fauna.passada, o del CSV que en surt, a les columnes de la taula."""
    def numero(clau, tipus=int):
        return tipus(fila[clau]) if fila.get(clau) not in (None, "") else None

    caixa = [numero(c) for c in ("x1", "y1", "x2", "y2")]
    return {"fitxer": _nom(fila), "numero": numero("numero"), "tipus": fila["objecte"],
            "data": str(fila.get("data") or "") or data_analisi, "mes": numero("mes"), "proposada": fila["proposada"],
            "confianca": numero("confianca", float), "resultat": fila["resultat"],
            "altres": json.dumps([a for a in (fila.get("altres") or "").split("; ") if a]),
            "caixa": None if None in caixa else json.dumps(caixa), "primer_segon": numero("primer_segon", float),
            "fotogrames": numero("fotogrames"), "vots": numero("vots"), "retall": fila["retall"]}


def _llegible(fila):
    """La fila d'un objecte com la veu l'API: sense camins del disc."""
    objecte = dict(fila)
    objecte["altres"] = json.loads(objecte["altres"])
    objecte["caixa"] = json.loads(objecte["caixa"] or "null")
    objecte["te_retall"] = bool(objecte.pop("retall"))
    return objecte
