"""La base de dades de les anàlisis (RF-14): un sol fitxer SQLite.

  cameres    un lloc que es vigila, amb els seus filtres i una foto per provar-los (RF-18)
  analisis   una per encàrrec, amb una còpia dels filtres i dels models amb què s'ha fet
  fitxers    les fotos, els vídeos i les gravacions de cada anàlisi
  objectes   el que s'hi ha vist o sentit i, si ja s'ha repassat, què n'ha dit la persona
  usuaris    qui pot entrar, amb el resum de la contrasenya (RF-20)
  sessions   les entrades obertes de cada usuari

Un avís no té taula pròpia: és un objecte amb un resultat que avisa.
Els filtres amb nom continuen a filtres/NOM.json, que també fan servir els scripts.
"""
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fauna.avisos import DUBTOSA
from fauna.detector import ANIMAL, IDENTIFICABLES
from fauna.filtres import DESCARTAT, REGISTRAT
from fauna.fotos import AUDIOS, VIDEOS
from fauna.repas import ALTRES_TIPUS, NO_OCELL, NO_SE
from fauna.revisio import A_LA_CUA, AVISEN
from fauna.so import CANT

PREPARANT, PENDENT, EN_MARXA, FETA, FALLADA, CANCELLADA = (
    "preparant", "pendent", "en_marxa", "feta", "fallada", "cancellada")
VERSIO = 4
AMB_ESPECIE = (*IDENTIFICABLES, CANT)
# foto_num: quina és l'última foto pujada. foto: la que es veu, ja tapada, que pot ser una d'anterior.
CAMERES = """
CREATE TABLE cameres (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE,
    creada TEXT NOT NULL,
    filtres TEXT NOT NULL,
    foto_num INTEGER NOT NULL DEFAULT 0,
    foto_estat TEXT NOT NULL DEFAULT 'cap',
    foto_error TEXT,
    foto TEXT,
    mostra TEXT
);
"""
# El nom no distingeix majúscules. caduca: segons des de 1970.
USUARIS = """
CREATE TABLE usuaris (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE,
    pla TEXT NOT NULL UNIQUE,
    clau TEXT NOT NULL,
    creat TEXT NOT NULL
);
CREATE TABLE sessions (
    resum TEXT PRIMARY KEY,
    usuari INTEGER NOT NULL REFERENCES usuaris(id) ON DELETE CASCADE,
    caduca INTEGER NOT NULL
);
"""
# De cada versió a la següent.
MIGRACIONS = {1: CAMERES + "ALTER TABLE analisis ADD COLUMN camera INTEGER REFERENCES cameres(id) ON DELETE SET NULL;",
              2: USUARIS, 3: "ALTER TABLE objectes ADD COLUMN so TEXT;"}
ESQUEMA = CAMERES + USUARIS + """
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
    carpeta TEXT UNIQUE,
    camera INTEGER REFERENCES cameres(id) ON DELETE SET NULL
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
    repassat TEXT,
    so TEXT
);
CREATE INDEX objectes_analisi ON objectes(analisi);
CREATE INDEX objectes_resultat ON objectes(resultat, veredicte);
"""
# Un objecte amb el que cal saber de la seva anàlisi.
OBJECTES = """(SELECT o.*, a.nom analisi_nom, a.camera, c.nom camera_nom FROM objectes o
    JOIN analisis a ON a.id = o.analisi LEFT JOIN cameres c ON c.id = a.camera)"""
# Un grup es repassa com un sol cas (RF-22): dubtosos que surten a la mateixa foto o al mateix tram de vídeo.
GRUP_MINIM, SEGONS_GRUP = 5, 10


def _casos(condicio="1"):
    """El que falta per repassar, amb la columna «cas»: l'id més petit del seu grup, o el seu si va sol.

    S'agrupa pel moment i no per l'espècie: en els dubtosos, la proposada no és fiable. Els
    pocs que es treuen d'un grup ja no en fan cap. Un ocell que sí que té una espècie prou segura, i és
    dubtós perquè s'ha vist només un moment (RF-9), va sempre sol. Els de tipus «animal» s'ajunten
    encara que siguin de fotos diferents: el seu detector en veu a moltes fotos buides (RF-23). Els cants
    no s'agrupen: de cada gravació n'hi ha un per espècie, i una sola resposta no pot valer per a totes.
    """
    return f"""(
        SELECT *, CASE WHEN fluix AND count(*) OVER grup >= {GRUP_MINIM} THEN min(id) OVER grup ELSE id END cas
        FROM (SELECT o.*, a.nom analisi_nom, a.camera, c.nom camera_nom, o.tipus IN {IDENTIFICABLES} AND o.resultat = '{DUBTOSA}'
                     AND o.confianca < json_extract(a.filtres, '$.confianca_minima') fluix
              FROM objectes o JOIN analisis a ON a.id = o.analisi LEFT JOIN cameres c ON c.id = a.camera
              WHERE o.retall != '' AND o.veredicte IS NULL AND {condicio})
        WINDOW grup AS (PARTITION BY analisi, tipus, CASE tipus WHEN '{ANIMAL}' THEN '' ELSE fitxer END, fluix, CAST(coalesce(primer_segon, 0) / {SEGONS_GRUP} AS INTEGER)))"""


class NoExisteix(LookupError):
    pass


class Conflicte(Exception):
    """L'anàlisi no està en un estat que ho permeti."""


def ara():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _acaba_en(extensions):
    return "(" + " OR ".join(f"nom LIKE '%{e}'" for e in sorted(extensions)) + ")"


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
            elif versio in MIGRACIONS:
                con.execute("VACUUM INTO ?", (f"{self.cami}.versio{versio}",))  # una còpia, per si de cas
                while versio in MIGRACIONS:
                    con.executescript(f"BEGIN; {MIGRACIONS[versio]} PRAGMA user_version = {versio + 1}; COMMIT;")
                    versio += 1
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

    # --- usuaris i sessions

    def usuaris(self):
        with self._obre() as con:
            return [dict(f) for f in con.execute("SELECT nom, creat FROM usuaris ORDER BY pla")]

    def usuari(self, nom):
        """Amb el resum de la contrasenya. None si no existeix."""
        with self._obre() as con:
            fila = con.execute("SELECT id, nom, clau FROM usuaris WHERE pla = ?", (nom.casefold(),)).fetchone()
            return fila and dict(fila)

    def crea_usuari(self, nom, clau):
        with self._obre() as con:
            try:
                con.execute("INSERT INTO usuaris (nom, pla, clau, creat) VALUES (?, ?, ?, ?)",
                            (nom, nom.casefold(), clau, ara()))
            except sqlite3.IntegrityError:
                raise Conflicte(f"ja hi ha un usuari que es diu {nom}") from None

    def canvia_clau(self, nom, clau):
        """Tanca també totes les seves sessions."""
        with self._obre() as con:
            fila = con.execute("UPDATE usuaris SET clau = ? WHERE pla = ? RETURNING id", (clau, nom.casefold())).fetchone()
            if fila is None:
                raise NoExisteix(f"no hi ha cap usuari que es digui {nom}")
            con.execute("DELETE FROM sessions WHERE usuari = ?", (fila["id"],))

    def esborra_usuari(self, nom):
        with self._obre() as con:
            if not con.execute("DELETE FROM usuaris WHERE pla = ?", (nom.casefold(),)).rowcount:
                raise NoExisteix(f"no hi ha cap usuari que es digui {nom}")

    def obre_sessio(self, resum, id_usuari, dies):
        ara_mateix = datetime.now(timezone.utc)
        with self._obre() as con:
            con.execute("DELETE FROM sessions WHERE caduca <= ?", (int(ara_mateix.timestamp()),))
            con.execute("INSERT INTO sessions (resum, usuari, caduca) VALUES (?, ?, ?)",
                        (resum, id_usuari, int((ara_mateix + timedelta(days=dies)).timestamp())))

    def qui_es(self, resum):
        """El nom de l'usuari d'una sessió oberta, o None."""
        with self._obre() as con:
            fila = con.execute("SELECT u.nom FROM sessions s JOIN usuaris u ON u.id = s.usuari "
                               "WHERE s.resum = ? AND s.caduca > ?",
                               (resum, int(datetime.now(timezone.utc).timestamp()))).fetchone()
            return fila and fila["nom"]

    def tanca_sessio(self, resum):
        with self._obre() as con:
            con.execute("DELETE FROM sessions WHERE resum = ?", (resum,))

    # --- anàlisis

    def crea(self, nom, filtres_nom, filtres, data=None, mes=None, camera=None):
        with self._obre() as con:
            return con.execute(
                """INSERT INTO analisis (nom, creada, estat, data, mes, filtres_nom, filtres, camera)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (nom, ara(), PREPARANT, data and str(data), data.month if data else mes, filtres_nom,
                 _text(filtres), camera)).lastrowid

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
                   (SELECT count(DISTINCT cas) FROM {_casos("o.analisi = ?")}) per_repassar
            FROM objectes WHERE analisi = ?""", (*AVISEN, *A_LA_CUA, fila["id"], fila["id"])).fetchone()
        fitxers = con.execute(f"""
            SELECT count(*) fitxers_total, coalesce(sum({_acaba_en(VIDEOS)}), 0) videos, coalesce(sum({_acaba_en(AUDIOS)}), 0) sons
            FROM fitxers WHERE analisi = ?""", (fila["id"],)).fetchone()
        camera = con.execute("SELECT nom FROM cameres WHERE id = ?", (fila["camera"],)).fetchone()
        camps = ("id", "nom", "creada", "acabada", "estat", "fet", "total", "error", "data", "mes", "filtres_nom", "camera")
        return {**{c: fila[c] for c in camps}, "camera_nom": camera and camera["nom"], **dict(fitxers), **dict(comptes)}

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
            con.execute("UPDATE cameres SET foto_estat = ?, foto_error = ? WHERE foto_estat = ?",
                        (FALLADA, "el programa es va tancar abans de mirar-la: torna-la a pujar", PENDENT))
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
                (carpeta, ara(), ara(), FETA, len(noms), len(noms), _text(filtres), carpeta)).lastrowid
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
                 "primer_segon", "fotogrames", "vots", "retall", "so")
        con.executemany(f"INSERT INTO objectes (analisi, {', '.join(camps)}) VALUES (?, {_marques(camps)})",
                        [(id_analisi, *(f[c] for c in camps)) for f in (_objecte(f, data) for f in files)])

    # --- objectes i repàs

    def objectes(self, analisi=None, grup=None, tipus=None, especie=None, repassat=None, limit=50, salta=0, camera=None):
        """Retorna (quants n'hi ha, els demanats): primer els avisos i, dins de cada grup, els més segurs."""
        on, valors = [], []

        def filtra(condicio, *nous):
            on.append(condicio)
            valors.extend(nous)

        if analisi is not None:
            filtra("analisi = ?", analisi)
        if camera is not None:
            filtra("camera = ?", camera)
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
            total = con.execute(f"SELECT count(*) FROM {OBJECTES}{condicio}", valors).fetchone()[0]
            files = con.execute(
                f"""SELECT * FROM {OBJECTES}{condicio}
                    ORDER BY resultat IN ({_marques(AVISEN)}) DESC, confianca DESC, id LIMIT ? OFFSET ?""",
                (*valors, *AVISEN, limit, salta)).fetchall()
        return total, [_llegible(f) for f in files]

    def casos(self, analisi=None, camera=None, limit=50, salta=0):
        """El que falta per repassar, en casos. Retorna (quants casos, quants objectes, els casos demanats).

        Cada cas és una llista d'objectes, els més segurs primer: un de sol o els d'un grup.
        """
        demanats = [("o.analisi = ?", analisi), ("a.camera = ?", camera)]
        demanats = [(condicio, valor) for condicio, valor in demanats if valor is not None]
        taula, valors = _casos(" AND ".join(["1", *(c for c, _ in demanats)])), [v for _, v in demanats]
        with self._obre() as con:
            total, objectes = con.execute(
                f"SELECT count(DISTINCT cas), count(*) FROM {taula}", valors).fetchone()
            casos = {f["cas"]: [] for f in con.execute(f"""
                SELECT cas FROM {taula} GROUP BY cas
                ORDER BY max(resultat IN ({_marques(AVISEN)})) DESC, max(confianca) DESC, cas LIMIT ? OFFSET ?""",
                (*valors, *AVISEN, limit, salta))}
            for fila in con.execute(f"""SELECT * FROM {taula} WHERE cas IN ({_marques(casos)})
                                        ORDER BY confianca DESC, id""", (*valors, *casos)):
                casos[fila["cas"]].append(_llegible(fila))
        return total, objectes, list(casos.values())

    def objecte(self, id_objecte):
        with self._obre() as con:
            fila = con.execute(f"SELECT * FROM {OBJECTES} WHERE id = ?", (id_objecte,)).fetchone()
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

    def so(self, id_objecte):
        """(carpeta de resultats, camí de la gravació a dins), o NoExisteix si no en té."""
        with self._obre() as con:
            fila = con.execute("SELECT a.carpeta, json_extract(o.so, '$.audio') audio FROM objectes o "
                               "JOIN analisis a ON a.id = o.analisi WHERE o.id = ?", (id_objecte,)).fetchone()
        if fila is None or fila["audio"] is None:
            raise NoExisteix("aquest objecte no té so")
        return fila["carpeta"], fila["audio"]

    def apunta(self, respostes):
        """Desa el repàs d'una persona, tot o res: [(id, veredicte, espècie, resultat)]. Sense veredicte, l'esborra."""
        with self._obre() as con:
            con.executemany(
                "UPDATE objectes SET veredicte = ?, especie = ?, resultat_repas = ?, repassat = ? WHERE id = ?",
                [(veredicte, especie, resultat, veredicte and ara(), id_objecte)
                 for id_objecte, veredicte, especie, resultat in respostes])

    def especies(self, des_de=None, fins_a=None):
        """Les espècies vistes. No hi compten les dubtoses que ningú no ha repassat.

        «vegades» són animals trobats, no individus: el mateix animal pot sortir en moltes fotos. «sentides»
        són les que només és el seu cant.
        «objecte» és el que es pot ensenyar: el que té el retall més segur, o None.
        Amb dates, no hi surt el que no se sap de quin dia és.
        """
        fora = (NO_OCELL, NO_SE)
        with self._obre() as con:
            return [dict(f) for f in con.execute(f"""
                SELECT nom especie, count(*) vegades, sum(tipus = '{CANT}') sentides, sum(veredicte IS NOT NULL) confirmades,
                       coalesce(sum(que IN ({_marques(AVISEN)})), 0) avisen, min(data) primera, max(data) ultima,
                       (SELECT id FROM objectes f WHERE f.retall != '' AND coalesce(f.especie, f.proposada) = nom
                        ORDER BY f.tipus = '{CANT}', f.confianca DESC LIMIT 1) objecte
                FROM (SELECT tipus, veredicte, data, coalesce(resultat_repas, resultat) que, CASE WHEN veredicte IS NULL THEN proposada ELSE especie END nom
                      FROM objectes
                      WHERE CASE WHEN veredicte IS NULL
                                 THEN tipus IN {AMB_ESPECIE} AND resultat NOT IN (?, ?, 'dubtosa')
                                 ELSE veredicte NOT IN (?, ?) END)
                WHERE nom NOT IN ({_marques(ALTRES_TIPUS)}) AND (? IS NULL OR data >= ?) AND (? IS NULL OR data <= ?)
                GROUP BY nom ORDER BY vegades DESC, nom""", (
                    *AVISEN, DESCARTAT, REGISTRAT, *fora, *ALTRES_TIPUS, des_de, des_de, fins_a, fins_a))]

    # --- càmeres (RF-18)

    def crea_camera(self, nom, filtres):
        with self._obre() as con, _nom_unic(nom):
            return con.execute("INSERT INTO cameres (nom, creada, filtres) VALUES (?, ?, ?)",
                               (nom, ara(), _text(filtres))).lastrowid

    def camera(self, id_camera):
        with self._obre() as con:
            fila = con.execute("SELECT * FROM cameres WHERE id = ?", (id_camera,)).fetchone()
            if fila is None:
                raise NoExisteix("aquesta càmera no existeix")
            return self._camera(con, fila)

    def cameres(self):
        with self._obre() as con:
            return [self._camera(con, f) for f in con.execute("SELECT * FROM cameres ORDER BY id").fetchall()]

    @staticmethod
    def _camera(con, fila):
        """Una càmera amb els avisos que té per repassar i la seva última anàlisi acabada."""
        per_repassar = con.execute(f"""
            SELECT coalesce(sum(resultat IN ({_marques(AVISEN)})), 0) avisos, count(DISTINCT cas) per_repassar
            FROM {_casos("a.camera = ?")}""", (*AVISEN, fila["id"])).fetchone()
        ultima = con.execute("SELECT id, nom, data, acabada FROM analisis WHERE camera = ? AND estat = ? "
                             "ORDER BY id DESC LIMIT 1", (fila["id"], FETA)).fetchone()
        mostra = json.loads(fila["mostra"] or "null")
        return {"id": fila["id"], "nom": fila["nom"], "creada": fila["creada"], "filtres": json.loads(fila["filtres"]),
                "foto": {"estat": fila["foto_estat"], "error": fila["foto_error"], "versio": fila["foto"],
                         **({k: mostra.get(k) for k in ("mida", "mes", "hora", "tots")} if mostra else {})},
                **dict(per_repassar), "ultima": ultima and dict(ultima)}

    def canvia_camera(self, id_camera, nom=None, filtres=None):
        with self._obre() as con, _nom_unic(nom):
            if not con.execute("UPDATE cameres SET nom = coalesce(?, nom), filtres = coalesce(?, filtres) WHERE id = ?",
                               (nom, filtres and _text(filtres), id_camera)).rowcount:
                raise NoExisteix("aquesta càmera no existeix")

    def esborra_camera(self, id_camera):
        """Les seves anàlisis es queden, sense càmera."""
        with self._obre() as con:
            if not con.execute("DELETE FROM cameres WHERE id = ?", (id_camera,)).rowcount:
                raise NoExisteix("aquesta càmera no existeix")

    def espera_foto(self, id_camera):
        """N'ha arribat una de nova. Retorna quin número té."""
        with self._obre() as con:
            fila = con.execute("UPDATE cameres SET foto_num = foto_num + 1, foto_estat = ?, foto_error = NULL WHERE id = ? "
                               "RETURNING foto_num", (PENDENT, id_camera)).fetchone()
            if fila is None:
                raise NoExisteix("aquesta càmera no existeix")
            return fila["foto_num"]

    def desa_foto(self, id_camera, numero, foto, mostra):
        """Retorna False si mentrestant n'ha arribat una altra o han esborrat la càmera."""
        with self._obre() as con:
            return con.execute("UPDATE cameres SET foto_estat = ?, foto = ?, mostra = ? WHERE id = ? AND foto_num = ?",
                               (FETA, foto, json.dumps(mostra), id_camera, numero)).rowcount == 1

    def foto_fallada(self, id_camera, numero, error):
        with self._obre() as con:
            con.execute("UPDATE cameres SET foto_estat = ?, foto_error = ? WHERE id = ? AND foto_num = ?",
                        (FALLADA, error, id_camera, numero))

    def mostra(self, id_camera):
        """El que s'ha trobat a la foto de la càmera, o None si encara no en té."""
        with self._obre() as con:
            fila = con.execute("SELECT mostra FROM cameres WHERE id = ?", (id_camera,)).fetchone()
        if fila is None:
            raise NoExisteix("aquesta càmera no existeix")
        return json.loads(fila["mostra"] or "null")


@contextmanager
def _nom_unic(nom):
    try:
        yield
    except sqlite3.IntegrityError:
        raise Conflicte(f"ja hi ha una càmera que es diu {nom}") from None


def _text(filtres):
    return json.dumps(asdict(filtres), ensure_ascii=False)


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
            "fotogrames": numero("fotogrames"), "vots": numero("vots"), "retall": fila["retall"],
            "so": fila.get("so") or None}


def _llegible(fila):
    """La fila d'un objecte com la veu l'API: sense camins del disc."""
    objecte = {clau: valor for clau, valor in dict(fila).items() if clau not in ("fluix", "cas")}
    objecte["altres"] = json.loads(objecte["altres"])
    objecte["caixa"] = json.loads(objecte["caixa"] or "null")
    so = json.loads(objecte.pop("so") or "{}")
    objecte["te_so"] = "audio" in so
    objecte["ajuda"] = {k: so[k] for k in ("abans", "sentides")} if "abans" in so else None
    objecte["te_retall"] = bool(objecte.pop("retall"))
    return objecte
