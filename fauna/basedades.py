"""La base de dades de les anàlisis (RF-14): un sol fitxer SQLite.

  cameres    un lloc que es vigila, amb els seus filtres i una foto per provar-los (RF-18)
  analisis   una per encàrrec, amb una còpia dels filtres i dels models amb què s'ha fet
  fitxers    les fotos, els vídeos i les gravacions de cada anàlisi
  objectes   el que s'hi ha vist o sentit i, si ja s'ha repassat, què n'ha dit la persona
  usuaris    qui pot entrar, amb el resum de la contrasenya (RF-20)
  sessions   les entrades obertes de cada usuari
  telefons   els aparells que reben avisos, cada un d'un usuari (RF-27)
  ajustos    el que el programa ha de recordar, com la clau amb què signa els avisos
  propis     els animals, les plantes i els objectes que s'afegeixen des de l'aplicació, amb les seves fotos (RF-36)

Un avís no té taula pròpia: és un objecte amb un resultat que avisa.
Els filtres amb nom continuen a filtres/NOM.json, que també fan servir els scripts.
"""
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from fauna.avisos import DUBTOSA
from fauna.detector import ANIMAL, IDENTIFICABLES
from fauna.filtres import ANIMALS, DESCARTAT, EBRE, REGISTRAT, Filtres
from fauna.fotos import AUDIOS, VIDEOS
from fauna.repas import ALTRES_TIPUS, CONFIRMADA, NO_OCELL, NO_SE
from fauna.revisio import A_LA_CUA, AVISEN
from fauna.so import CANT

PREPARANT, PENDENT, EN_MARXA, FETA, FALLADA, CANCELLADA = (
    "preparant", "pendent", "en_marxa", "feta", "fallada", "cancellada")
VIVES = PREPARANT, PENDENT, EN_MARXA  # encara s'han de fer o s'estan fent
VERSIO = 14
DIES_COLLECCIO = 90  # el que es guarda la d'un convidat des de l'últim cop que l'ha fet servir
COLLECCIONS_CONVIDAT, VISTOS_CONVIDAT = 100, 300  # quantes n'hi pot haver, i quants animals a cada una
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
# font: l'adreça d'una càmera connectada, amb la contrasenya si en porta. No ha de sortir mai per l'API (RF-25).
DIRECTE = """
ALTER TABLE cameres ADD COLUMN font TEXT;
ALTER TABLE cameres ADD COLUMN directe INTEGER NOT NULL DEFAULT 0;
ALTER TABLE analisis ADD COLUMN directe INTEGER NOT NULL DEFAULT 0;
"""
# D'una càmera en directe: quan s'ha vist per últim cop, i en quants trossos més ha sortit.
REPETICIONS = """
ALTER TABLE objectes ADD COLUMN ultim_cop TEXT;
ALTER TABLE objectes ADD COLUMN repeticions INTEGER NOT NULL DEFAULT 0;
"""
# Quants ocells de la mateixa espècie hi havia junts, com a mínim (RF-55). NULL: no se sap.
ALHORA = "ALTER TABLE objectes ADD COLUMN alhora INTEGER;"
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
# adreca, p256dh i auth els dona el navegador. error: per què no hi ha arribat l'últim avís.
TELEFONS = """
CREATE TABLE telefons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuari INTEGER NOT NULL REFERENCES usuaris(id) ON DELETE CASCADE,
    adreca TEXT NOT NULL UNIQUE,
    p256dh TEXT NOT NULL,
    auth TEXT NOT NULL,
    nom TEXT NOT NULL,
    creat TEXT NOT NULL,
    avisat TEXT,
    error TEXT
);
CREATE TABLE ajustos (nom TEXT PRIMARY KEY, valor TEXT NOT NULL);
"""
# Un convidat no és un usuari: així, cap consulta d'usuaris no el pot deixar passar (RF-31). resum: el del codi de l'enllaç.
CONVIDATS = """
CREATE TABLE invitacions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    resum TEXT NOT NULL UNIQUE,
    creada TEXT NOT NULL,
    caduca INTEGER NOT NULL
);
CREATE TABLE sessions_convidat (
    resum TEXT PRIMARY KEY,
    invitacio INTEGER NOT NULL REFERENCES invitacions(id) ON DELETE CASCADE
);
"""
# mena: animal, planta o objecte. pla: el nom sense majúscules. cerca: amb què es busca, o buit. qui: l'usuari o la invitació.
PROPIS = """
CREATE TABLE propis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mena TEXT NOT NULL,
    nom TEXT NOT NULL,
    pla TEXT NOT NULL,
    cerca TEXT NOT NULL DEFAULT '',
    grup TEXT NOT NULL DEFAULT '',
    descripcio TEXT NOT NULL DEFAULT '',
    avisa INTEGER NOT NULL DEFAULT 0,
    acceptat INTEGER NOT NULL,
    qui TEXT NOT NULL,
    creat TEXT NOT NULL,
    UNIQUE (mena, pla)
);
CREATE UNIQUE INDEX propis_cerca ON propis (mena, cerca) WHERE cerca <> '';
CREATE TABLE fotos_propies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    propi INTEGER NOT NULL REFERENCES propis(id) ON DELETE CASCADE
);
"""
# Com va començar: només per a usuaris.
COLLECCIO_USUARIS = """
CREATE TABLE colleccio (
    usuari INTEGER NOT NULL REFERENCES usuaris(id) ON DELETE CASCADE,
    especie TEXT NOT NULL,
    primera TEXT NOT NULL,
    ultima TEXT NOT NULL,
    dies INTEGER NOT NULL DEFAULT 1,
    foto BLOB,
    versio INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (usuari, especie)
);
"""
# Els animals que ha vist cadascú. convidat: el resum de la clau que en té el seu navegador. usada: el segon de l'últim cop.
# dies: en quants dies diferents. versio: quantes fotos se n'han desat; 0, cap.
# No es desa on era: la posició d'una espècie amenaçada no ha de sortir enlloc.
COLLECCIO = """
CREATE TABLE colleccions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuari INTEGER UNIQUE REFERENCES usuaris(id) ON DELETE CASCADE,
    convidat TEXT UNIQUE,
    usada INTEGER NOT NULL,
    CHECK ((usuari IS NULL) <> (convidat IS NULL))
);
CREATE TABLE vistos (
    colleccio INTEGER NOT NULL REFERENCES colleccions(id) ON DELETE CASCADE,
    especie TEXT NOT NULL,
    primera TEXT NOT NULL,
    ultima TEXT NOT NULL,
    dies INTEGER NOT NULL DEFAULT 1,
    foto BLOB,
    versio INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (colleccio, especie)
);
"""
PASSA_COLLECCIONS = """
INSERT INTO colleccions (usuari, usada) SELECT DISTINCT usuari, 0 FROM colleccio;
INSERT INTO vistos SELECT c.id, v.especie, v.primera, v.ultima, v.dies, v.foto, v.versio FROM colleccio v JOIN colleccions c ON c.usuari = v.usuari;
DROP TABLE colleccio;
"""
# On és al mapa (RF-50): {"lat", "lon", "zona"}. Si zona és cert, és el centre d'un quadre, i el lloc exacte no s'ha desat enlloc.
PUNTS = "ALTER TABLE cameres ADD COLUMN punt TEXT;"
# Una càmera que gira i fa zoom (RF-51). moviment: la configuració de fauna/ronda.py, amb la contrasenya: no ha de sortir mai per l'API.
MOVIMENT = """
ALTER TABLE cameres ADD COLUMN moviment TEXT;
ALTER TABLE cameres ADD COLUMN recorre INTEGER NOT NULL DEFAULT 0;
"""
# De cada versió a la següent.
MIGRACIONS = {1: CAMERES + "ALTER TABLE analisis ADD COLUMN camera INTEGER REFERENCES cameres(id) ON DELETE SET NULL;",
              2: USUARIS, 3: "ALTER TABLE objectes ADD COLUMN so TEXT;", 4: DIRECTE, 5: REPETICIONS, 6: TELEFONS,
              7: CONVIDATS, 8: PROPIS, 9: COLLECCIO_USUARIS, 10: COLLECCIO + PASSA_COLLECCIONS, 11: PUNTS, 12: MOVIMENT, 13: ALHORA}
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
""" + DIRECTE + REPETICIONS + TELEFONS + CONVIDATS + PROPIS + COLLECCIO + PUNTS + MOVIMENT + ALHORA
# Un objecte amb el que cal saber de la seva anàlisi.
OBJECTES = f"""(SELECT o.*, a.nom analisi_nom, a.camera, c.nom camera_nom, coalesce(json_extract(a.filtres, '$.lloc'), '{EBRE}') lloc FROM objectes o
    JOIN analisis a ON a.id = o.analisi LEFT JOIN cameres c ON c.id = a.camera)"""
# El que compta com a espècie vista: ni els descartats, ni els dubtosos que ningú no ha repassat, ni el que algú ha dit que no ho és.
VISTES = f"""CASE WHEN veredicte IS NULL THEN tipus IN {AMB_ESPECIE} AND resultat NOT IN ('{DESCARTAT}', '{REGISTRAT}', '{DUBTOSA}')
                  ELSE veredicte NOT IN ('{NO_OCELL}', '{NO_SE}') END"""
# Un grup es repassa com un sol cas (RF-22): dubtosos que surten a la mateixa foto o al mateix tram de vídeo.
GRUP_MINIM, SEGONS_GRUP = 5, 10
# D'una càmera en directe, un animal que continua al davant és el mateix cas (RF-26): si fa menys de MINUTS_FORA que
# s'ha vist, i com a molt durant MINUTS_CAS. Passat això torna a sortir, encara que no s'hagi mogut.
MINUTS_FORA, MINUTS_CAS = 10, 60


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
        FROM (SELECT o.*, a.nom analisi_nom, a.camera, c.nom camera_nom, coalesce(json_extract(a.filtres, '$.lloc'), '{EBRE}') lloc, o.tipus IN {IDENTIFICABLES} AND o.resultat = '{DUBTOSA}'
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


def _segons():
    return int(datetime.now(timezone.utc).timestamp())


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

    # --- el que s'afegeix des de l'aplicació (RF-36)

    def propis(self, acceptats=None):
        """De l'últim al primer, cada un amb els números de les seves fotos."""
        with self._obre() as con:
            fotos = {}
            for foto in con.execute("SELECT id, propi FROM fotos_propies ORDER BY id"):
                fotos.setdefault(foto["propi"], []).append(foto["id"])
            files = con.execute("SELECT id, mena, nom, cerca, grup, descripcio, avisa, acceptat, qui, creat FROM propis "
                                "WHERE ? IS NULL OR acceptat = ? ORDER BY id DESC", (acceptats, acceptats))
            return [{**dict(f), "avisa": bool(f["avisa"]), "acceptat": bool(f["acceptat"]), "fotos": fotos.get(f["id"], [])} for f in files]

    def propi(self, id_propi):
        for propi in self.propis():
            if propi["id"] == id_propi:
                return propi
        raise NoExisteix("això ja no hi és")

    def afegeix_propi(self, mena, nom, cerca, grup, descripcio, avisa, acceptat, qui, maxim_pendents=None):
        """maxim_pendents: quants en pot tenir aquesta persona esperant que els acceptin."""
        with self._obre() as con:
            con.execute("BEGIN IMMEDIATE")
            if maxim_pendents is not None and con.execute(
                    "SELECT count(*) FROM propis WHERE qui = ? AND NOT acceptat", (qui,)).fetchone()[0] >= maxim_pendents:
                raise Conflicte("ja n'has proposat molts: espera que els mirin")
            return self._propi_unic(con, "INSERT INTO propis (mena, nom, pla, cerca, grup, descripcio, avisa, acceptat, qui, creat) "
                                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
                                    (mena, nom, nom.casefold(), cerca, grup, descripcio, avisa, acceptat, qui, ara()))["id"]

    def canvia_propi(self, id_propi, nom, cerca, grup, descripcio, avisa):
        """Qui el desa, l'accepta."""
        with self._obre() as con:
            if self._propi_unic(con, "UPDATE propis SET nom = ?, pla = ?, cerca = ?, grup = ?, descripcio = ?, avisa = ?, acceptat = 1 "
                                "WHERE id = ? RETURNING id", (nom, nom.casefold(), cerca, grup, descripcio, avisa, id_propi)) is None:
                raise NoExisteix("això ja no hi és")

    @staticmethod
    def _propi_unic(con, ordre, valors):
        try:
            return con.execute(ordre, valors).fetchone()
        except sqlite3.IntegrityError:
            raise Conflicte("ja n'hi ha un d'afegit amb aquest nom") from None

    def esborra_propi(self, id_propi):
        with self._obre() as con:
            con.execute("DELETE FROM propis WHERE id = ?", (id_propi,))

    def afegeix_foto_propia(self, id_propi, maxim):
        with self._obre() as con:
            con.execute("BEGIN IMMEDIATE")
            if con.execute("SELECT 1 FROM propis WHERE id = ?", (id_propi,)).fetchone() is None:
                raise NoExisteix("això ja no hi és")
            if con.execute("SELECT count(*) FROM fotos_propies WHERE propi = ?", (id_propi,)).fetchone()[0] >= maxim:
                raise Conflicte(f"ja té {maxim} fotos")
            return con.execute("INSERT INTO fotos_propies (propi) VALUES (?) RETURNING id", (id_propi,)).fetchone()["id"]

    def esborra_foto_propia(self, id_foto):
        with self._obre() as con:
            con.execute("DELETE FROM fotos_propies WHERE id = ?", (id_foto,))

    # --- la col·lecció de cadascú (RF-37). amo: («usuari», el nom) o («convidat», el resum de la clau que en té el navegador).

    @staticmethod
    def _colleccio(con, amo):
        """El seu número, o None si encara no en té."""
        fila = con.execute("SELECT id FROM colleccions WHERE " + {
            "usuari": "usuari = (SELECT id FROM usuaris WHERE nom = ?)", "convidat": "convidat = ?"}[amo[0]], (amo[1],)).fetchone()
        return fila and fila["id"]

    def colleccio(self, amo):
        """De l'últim animal vist al primer."""
        with self._obre() as con:
            return [dict(f) for f in con.execute("SELECT especie, primera, ultima, dies, versio FROM vistos WHERE colleccio = ? "
                                                 "ORDER BY ultima DESC, especie", (self._colleccio(con, amo),))]

    def apunta_vist(self, amo, especie):
        """Dues vegades el mateix dia compten com una. Els convidats tenen un límit, perquè ocupen lloc a l'ordinador d'un altre."""
        with self._obre() as con:
            con.execute("BEGIN IMMEDIATE")
            seva, convidat = self._colleccio(con, amo), amo[0] == "convidat"
            if seva is None:
                if convidat:
                    self._neteja_colleccions(con)
                    if con.execute("SELECT count(*) FROM colleccions WHERE convidat IS NOT NULL").fetchone()[0] >= COLLECCIONS_CONVIDAT:
                        raise Conflicte("ara no hi caben més col·leccions de convidats")
                seva = con.execute("INSERT INTO colleccions (usuari, convidat, usada) VALUES ((SELECT id FROM usuaris WHERE nom = ?), ?, 0) RETURNING id",
                                   (None, amo[1]) if convidat else (amo[1], None)).fetchone()["id"]
            con.execute("UPDATE colleccions SET usada = ? WHERE id = ?", (_segons(), seva))
            if convidat and con.execute("SELECT count(*) FROM vistos WHERE colleccio = ? AND especie <> ?", (seva, especie)).fetchone()[0] >= VISTOS_CONVIDAT:
                raise Conflicte(f"la col·lecció d'un convidat pot tenir {VISTOS_CONVIDAT} animals")
            con.execute("""INSERT INTO vistos (colleccio, especie, primera, ultima) VALUES (?, ?, ?, ?)
                           ON CONFLICT (colleccio, especie) DO UPDATE SET ultima = excluded.ultima,
                               dies = dies + (substr(ultima, 1, 10) <> substr(excluded.ultima, 1, 10))""", (seva, especie, ara(), ara()))

    def desa_foto_vist(self, amo, especie, foto):
        with self._obre() as con:
            if not con.execute("UPDATE vistos SET foto = ?, versio = versio + 1 WHERE colleccio = ? AND especie = ?",
                               (foto, self._colleccio(con, amo), especie)).rowcount:
                raise NoExisteix("aquest animal no és a la teva col·lecció")

    def foto_vist(self, amo, especie):
        with self._obre() as con:
            fila = con.execute("SELECT foto FROM vistos WHERE colleccio = ? AND especie = ?", (self._colleccio(con, amo), especie)).fetchone()
        if fila is None or fila["foto"] is None:
            raise NoExisteix("d'aquest animal no en tens cap foto")
        return fila["foto"]

    def treu_vist(self, amo, especie):
        with self._obre() as con:
            con.execute("DELETE FROM vistos WHERE colleccio = ? AND especie = ?", (self._colleccio(con, amo), especie))

    def esborra_colleccio(self, amo):
        with self._obre() as con:
            con.execute("DELETE FROM colleccions WHERE id = ?", (self._colleccio(con, amo),))

    def torna_convidat(self, resum):
        """Un convidat que ja tenia col·lecció ha tornat a entrar. False si ja no hi és."""
        with self._obre() as con:
            self._neteja_colleccions(con)
            return con.execute("UPDATE colleccions SET usada = ? WHERE convidat = ?", (_segons(), resum)).rowcount == 1

    @staticmethod
    def _neteja_colleccions(con):
        con.execute("DELETE FROM colleccions WHERE convidat IS NOT NULL AND usada <= ?", (_segons() - DIES_COLLECCIO * 24 * 3600,))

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
        """Tanca també totes les seves sessions, i els seus aparells deixen de rebre avisos."""
        with self._obre() as con:
            fila = con.execute("UPDATE usuaris SET clau = ? WHERE pla = ? RETURNING id", (clau, nom.casefold())).fetchone()
            if fila is None:
                raise NoExisteix(f"no hi ha cap usuari que es digui {nom}")
            con.execute("DELETE FROM sessions WHERE usuari = ?", (fila["id"],))
            con.execute("DELETE FROM telefons WHERE usuari = ?", (fila["id"],))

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
            con.execute("DELETE FROM sessions_convidat WHERE resum = ?", (resum,))

    # --- convidats

    def invitacions(self):
        """Les que encara valen, i amb quants aparells s'hi ha entrat."""
        with self._obre() as con:
            return [{**dict(f), "caduca": datetime.fromtimestamp(f["caduca"]).astimezone().isoformat(timespec="seconds")}
                    for f in con.execute("SELECT i.id, i.nom, i.creada, i.caduca, count(s.resum) aparells FROM invitacions i "
                                         "LEFT JOIN sessions_convidat s ON s.invitacio = i.id WHERE i.caduca > ? "
                                         "GROUP BY i.id ORDER BY i.id DESC", (_segons(),))]

    def convida(self, nom, resum, dies):
        with self._obre() as con:
            self._neteja_colleccions(con)
            con.execute("DELETE FROM invitacions WHERE caduca <= ?", (_segons(),))
            return con.execute("INSERT INTO invitacions (nom, resum, creada, caduca) VALUES (?, ?, ?, ?) RETURNING id",
                               (nom, resum, ara(), _segons() + dies * 24 * 3600)).fetchone()["id"]

    def entra_convidat(self, codi, sessio, maxim):
        """Els dos primers són resums. Retorna (el nom de la invitació, quants segons li queden), o None si no val."""
        with self._obre() as con:
            con.execute("BEGIN IMMEDIATE")  # dos que entren alhora no poden passar del màxim
            fila = con.execute("SELECT id, nom, caduca - ? queden FROM invitacions WHERE resum = ? AND caduca > ?",
                               (_segons(), codi, _segons())).fetchone()
            if fila is None:
                return None
            if con.execute("SELECT count(*) FROM sessions_convidat WHERE invitacio = ?", (fila["id"],)).fetchone()[0] >= maxim:
                raise Conflicte(f"amb aquest enllaç ja han entrat {maxim} aparells: demana'n un altre a qui t'ha convidat")
            con.execute("INSERT INTO sessions_convidat (resum, invitacio) VALUES (?, ?)", (sessio, fila["id"]))
            return fila["nom"], fila["queden"]

    def quin_convidat(self, resum):
        """El nom de la invitació d'una sessió de convidat, o None."""
        with self._obre() as con:
            fila = con.execute("SELECT i.nom FROM sessions_convidat s JOIN invitacions i ON i.id = s.invitacio "
                               "WHERE s.resum = ? AND i.caduca > ?", (resum, _segons())).fetchone()
            return fila and fila["nom"]

    def treu_invitacio(self, id_invitacio):
        """Els que hi havien entrat queden fora."""
        with self._obre() as con:
            if not con.execute("DELETE FROM invitacions WHERE id = ?", (id_invitacio,)).rowcount:
                raise NoExisteix("aquesta invitació ja no hi és")

    # --- avisos al telèfon

    def ajust(self, nom, crea):
        """Un valor que es crea el primer cop i ja no canvia."""
        with self._obre() as con:
            fila = con.execute("SELECT valor FROM ajustos WHERE nom = ?", (nom,)).fetchone()
            if fila is None:
                con.execute("INSERT OR IGNORE INTO ajustos (nom, valor) VALUES (?, ?)", (nom, crea()))
                fila = con.execute("SELECT valor FROM ajustos WHERE nom = ?", (nom,)).fetchone()
            return fila["valor"]

    def telefons(self, usuari=None):
        """Els aparells d'un usuari o, si no es diu, tots."""
        with self._obre() as con:
            return [dict(f) for f in con.execute(
                "SELECT t.*, u.nom usuari FROM telefons t JOIN usuaris u ON u.id = t.usuari "
                "WHERE ? IS NULL OR u.nom = ? ORDER BY t.id", (usuari, usuari))]

    def afegeix_telefon(self, usuari, adreca, p256dh, auth, nom):
        """Si ja hi era, passa a ser d'aquest usuari: és qui té l'aparell a les mans."""
        with self._obre() as con:
            return con.execute(
                """INSERT INTO telefons (usuari, adreca, p256dh, auth, nom, creat)
                   VALUES ((SELECT id FROM usuaris WHERE nom = ?), ?, ?, ?, ?, ?)
                   ON CONFLICT (adreca) DO UPDATE SET usuari = excluded.usuari, p256dh = excluded.p256dh,
                       auth = excluded.auth, nom = excluded.nom, error = NULL RETURNING id""",
                (usuari, adreca, p256dh, auth, nom, ara())).fetchone()["id"]

    def treu_telefon(self, id_telefon):
        with self._obre() as con:
            con.execute("DELETE FROM telefons WHERE id = ?", (id_telefon,))

    def telefon_avisat(self, id_telefon, error):
        with self._obre() as con:
            con.execute("UPDATE telefons SET error = ?, avisat = coalesce(?, avisat) WHERE id = ?",
                        (error, None if error else ara(), id_telefon))

    # --- anàlisis

    def crea(self, nom, filtres_nom, filtres, data=None, mes=None, camera=None, directe=False):
        with self._obre() as con:
            return con.execute(
                """INSERT INTO analisis (nom, creada, estat, data, mes, filtres_nom, filtres, camera, directe)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (nom, ara(), PREPARANT, data and str(data), data.month if data else mes, filtres_nom,
                 _text(filtres), camera, directe)).lastrowid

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

    def analisis(self, limit=50, salta=0, directe=False):
        """Retorna (quantes n'hi ha, les demanades), de més nova a més antiga: les pujades o les de les càmeres en directe."""
        with self._obre() as con:
            files = con.execute("SELECT * FROM analisis WHERE directe = ? ORDER BY id DESC LIMIT ? OFFSET ?",
                                (directe, limit, salta)).fetchall()
            return (con.execute("SELECT count(*) FROM analisis WHERE directe = ?", (directe,)).fetchone()[0],
                    [self._resum(con, f) for f in files])

    def en_directe_pendent(self, id_camera):
        """Si encara hi ha un tros d'aquesta càmera per analitzar."""
        with self._obre() as con:
            return con.execute("SELECT 1 FROM analisis WHERE camera = ? AND directe AND estat IN (?, ?, ?)",
                               (id_camera, PREPARANT, PENDENT, EN_MARXA)).fetchone() is not None

    def esborra_analisi(self, id_analisi):
        with self._obre() as con:
            con.execute("DELETE FROM analisis WHERE id = ?", (id_analisi,))

    def elimina_analisi(self, id_analisi):
        """La que algú ja no vol, si no s'està fent. Retorna la seva carpeta de resultats, o None si no en té."""
        with self._obre() as con:
            fila = con.execute(f"DELETE FROM analisis WHERE id = ? AND estat NOT IN ({_marques(VIVES)}) RETURNING carpeta",
                               (id_analisi, *VIVES)).fetchone()
            if fila:
                return fila["carpeta"]
            if con.execute("SELECT 1 FROM analisis WHERE id = ?", (id_analisi,)).fetchone():
                raise Conflicte("aquesta anàlisi encara no s'ha acabat: cancel·la-la abans")
            raise NoExisteix("aquesta anàlisi no existeix")

    def directes_antigues(self, dies):
        """Les carpetes de les càmeres en directe acabades fa més d'aquests dies."""
        limit = (datetime.now().astimezone() - timedelta(days=dies)).isoformat(timespec="seconds")
        with self._obre() as con:
            return [f["carpeta"] for f in con.execute(
                "SELECT carpeta FROM analisis WHERE directe AND estat = ? AND datetime(acabada) < datetime(?)", (FETA, limit))]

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
        return {**{c: fila[c] for c in camps}, "directe": bool(fila["directe"]), "camera_nom": camera and camera["nom"], **dict(fitxers), **dict(comptes)}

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
            self._neteja_colleccions(con)
            tallades = [f["id"] for f in con.execute("SELECT id FROM analisis WHERE estat = ?", (EN_MARXA,))]
            con.execute("UPDATE analisis SET estat = ?, acabada = ?, error = ? WHERE estat IN (?, ?)",
                        (FALLADA, ara(), "el programa es va tancar abans d'acabar", PREPARANT, EN_MARXA))
            con.execute("DELETE FROM analisis WHERE directe AND estat = ?", (FALLADA,))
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
        """Desa tots els resultats de cop, o cap si l'han cancel·lada: llavors retorna None.

        Retorna les files que no s'han desat perquè són la repetició d'un cas d'abans (RF-26).

        files: les de fauna.passada. errors: {número de fitxer: per què no s'ha pogut obrir}.
        """
        with self._obre() as con:
            fila = con.execute("""
                UPDATE analisis SET estat = ?, acabada = ?, fet = total, models = ?, carpeta = ?
                WHERE id = ? AND estat = ? RETURNING data, camera, creada, directe""",
                (FETA, ara(), json.dumps(models), carpeta, id_analisi, EN_MARXA)).fetchone()
            if fila is None:
                return None
            con.executemany("UPDATE fitxers SET error = ? WHERE analisi = ? AND numero = ?",
                            [(error, id_analisi, numero) for numero, error in errors.items()])
            repetides = self._repetides(con, id_analisi, fila, files) if fila["directe"] else []
            self._desa_objectes(con, id_analisi, [f for f in files if f not in repetides], fila["data"])
            return repetides

    @staticmethod
    def _repetides(con, id_analisi, analisi, files):
        """Les files que ja tenen un cas obert a la mateixa càmera, on s'apunta que encara hi és.

        Han de coincidir l'espècie i el resultat: si una de dubtosa passa a ser segura, o a avisar, surt.
        """
        oberts = {}
        for o in con.execute("""
                SELECT o.id, o.tipus, o.proposada, o.resultat FROM objectes o JOIN analisis a ON a.id = o.analisi
                WHERE a.camera = ? AND a.directe AND a.id != ? AND datetime(a.creada) > datetime(?, ?)
                      AND datetime(coalesce(o.ultim_cop, a.creada)) > datetime(?, ?)
                ORDER BY o.confianca DESC, o.id""",
                (analisi["camera"], id_analisi, analisi["creada"], f"-{MINUTS_CAS} minutes",
                 analisi["creada"], f"-{MINUTS_FORA} minutes")):
            oberts.setdefault((o["tipus"], o["proposada"], o["resultat"]), o["id"])
        repetides = [f for f in files if (f["objecte"], f["proposada"], f["resultat"]) in oberts]
        casos = {}  # {cas: quants n'hi ha junts ara}
        for f in repetides:
            cas = oberts[f["objecte"], f["proposada"], f["resultat"]]
            casos[cas] = max(casos.get(cas, 0), int(f.get("alhora") or 0))
        con.executemany("""UPDATE objectes SET ultim_cop = ?, repeticions = repeticions + 1,
                                  alhora = nullif(max(coalesce(alhora, 0), ?), 0) WHERE id = ?""",
                        [(analisi["creada"], junts, cas) for cas, junts in casos.items()])
        return repetides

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
                 "primer_segon", "fotogrames", "vots", "retall", "so", "alhora")
        con.executemany(f"INSERT INTO objectes (analisi, {', '.join(camps)}) VALUES (?, {_marques(camps)})",
                        [(id_analisi, *(f[c] for c in camps)) for f in (_objecte(f, data) for f in files)])

    # --- objectes i repàs

    def objectes(self, analisi=None, grup=None, tipus=None, especie=None, repassat=None, limit=50, salta=0, camera=None, vistes=False):
        """Retorna (quants n'hi ha, els demanats): primer els avisos i, dins de cada grup, els més segurs.

        vistes: només els que compten a especies().
        """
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
        if vistes:
            filtra(VISTES)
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

    def encerts(self, analisi=None, camera=None):
        """Què ha encertat el sistema en el que ja ha repassat una persona (RF-11). «No ho sé» només compta com a repassat.

        Un avís calia si l'animal havia d'avisar, encara que l'espècie proposada fos una altra. «de_la_cua» són els dubtes que ho havien de fer.
        """
        avisen = _marques(AVISEN)
        with self._obre() as con:
            fila = con.execute(f"""
                SELECT count(*) repassats, coalesce(sum(sap), 0) identificats, coalesce(sum(sap AND veredicte = '{CONFIRMADA}'), 0) encerts,
                       coalesce(sum(sap AND avisava), 0) avisos, coalesce(sum(sap AND avisava AND calia), 0) avisos_certs,
                       coalesce(sum(sap AND NOT avisava AND calia), 0) de_la_cua
                FROM (SELECT o.veredicte, o.veredicte != '{NO_SE}' sap, o.resultat IN ({avisen}) avisava, o.resultat_repas IN ({avisen}) calia
                      FROM objectes o JOIN analisis a ON a.id = o.analisi
                      WHERE o.veredicte IS NOT NULL AND (? IS NULL OR a.id = ?) AND (? IS NULL OR a.camera = ?))""",
                (*AVISEN, *AVISEN, analisi, analisi, camera, camera)).fetchone()
        return dict(fila)

    def elimina(self, ids):
        """Treu aquests objectes, tot o res. Retorna [(anàlisi, carpeta, retall)]. Els que ja no hi són no fan nosa."""
        with self._obre() as con:
            con.execute("BEGIN IMMEDIATE")
            tretes = []
            for id_objecte in ids:
                tretes += con.execute("SELECT a.id, a.carpeta, o.retall FROM objectes o JOIN analisis a ON a.id = o.analisi "
                                      "WHERE o.id = ?", (id_objecte,)).fetchall()
                con.execute("DELETE FROM objectes WHERE id = ?", (id_objecte,))
            return [tuple(f) for f in tretes]

    def especies(self, des_de=None, fins_a=None):
        """Les espècies vistes. No hi compten les dubtoses que ningú no ha repassat.

        «vegades» són animals trobats, no individus: el mateix animal pot sortir en moltes fotos. «sentides»
        són les que només és el seu cant.
        «objecte» és el que es pot ensenyar: el que té el retall més segur, o None.
        «alhora» és el màxim que se n'ha vist junts, com a mínim, o None. Si algú ha canviat l'espècie, aquell no compta.
        «lloc» és el de l'última vegada. Amb dates, no hi surt el que no se sap de quin dia és.
        """
        with self._obre() as con:
            return [dict(f) for f in con.execute(f"""
                SELECT nom especie, count(*) vegades, sum(tipus = '{CANT}') sentides, sum(veredicte IS NOT NULL) confirmades,
                       coalesce(sum(que IN ({_marques(AVISEN)})), 0) avisen, min(data) primera, max(data) ultima, max(junts) alhora,
                       substr(max(coalesce(data, '          ') || printf('%012d', id) || lloc), 23) lloc,
                       (SELECT id FROM objectes f WHERE f.retall != '' AND coalesce(f.especie, f.proposada) = nom
                        ORDER BY f.tipus = '{CANT}', f.confianca DESC LIMIT 1) objecte
                FROM (SELECT id, tipus, lloc, veredicte, data, CASE WHEN veredicte IS NULL OR especie = proposada THEN alhora END junts, coalesce(resultat_repas, resultat) que, CASE WHEN veredicte IS NULL THEN proposada ELSE especie END nom
                      FROM {OBJECTES}
                      WHERE {VISTES})
                WHERE nom NOT IN ({_marques(ALTRES_TIPUS)}) AND (? IS NULL OR data >= ?) AND (? IS NULL OR data <= ?)
                GROUP BY nom ORDER BY vegades DESC, nom""", (
                    *AVISEN, *ALTRES_TIPUS, des_de, des_de, fins_a, fins_a))]

    # --- càmeres (RF-18)

    def crea_camera(self, nom, filtres):
        with self._obre() as con, _nom_unic(nom):
            return con.execute("INSERT INTO cameres (nom, creada, filtres) VALUES (?, ?, ?)",
                               (nom, ara(), _text(filtres))).lastrowid

    def filtres_de(self, nom):
        """Els filtres de la càmera que es diu així, per als scripts."""
        with self._obre() as con:
            fila = con.execute("SELECT filtres FROM cameres WHERE nom = ?", (nom,)).fetchone()
        if fila is None:
            raise NoExisteix(f"no hi ha cap càmera que es digui {nom}")
        return Filtres.de_dades(json.loads(fila["filtres"]))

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
        mostra, moviment = json.loads(fila["mostra"] or "null"), json.loads(fila["moviment"] or "null")
        return {"id": fila["id"], "nom": fila["nom"], "creada": fila["creada"], "filtres": json.loads(fila["filtres"]),
                "foto": {"estat": fila["foto_estat"], "error": fila["foto_error"], "versio": fila["foto"],
                         **({k: mostra.get(k) for k in ("mida", "mes", "hora", "tots")} if mostra else {})},
                "directe": bool(fila["directe"]), "font": amaga(fila["font"]), **dict(per_repassar), "ultima": ultima and dict(ultima),
                "punt": json.loads(fila["punt"] or "null"), "recorre": bool(fila["recorre"]),
                "moviment": moviment and {**moviment, "clau": None, "te_clau": bool(moviment["clau"])}}

    def canvia_camera(self, id_camera, nom=None, filtres=None, font=None, directe=None, recorre=None):
        """Els None no es toquen. font: "" la treu, i llavors la càmera deixa d'estar en directe.

        recorre: que es mogui pel paisatge. En fer-ho ja queda en directe, i si se'n treu, també deixa de recórrer.
        """
        directe = True if recorre else directe
        with self._obre() as con, _nom_unic(nom):
            fila = con.execute("""
                UPDATE cameres SET nom = coalesce(?, nom), filtres = coalesce(?, filtres),
                                   font = nullif(coalesce(?, font), ''), directe = coalesce(?, directe) AND coalesce(?, font, '') != '',
                                   recorre = coalesce(?, recorre) AND coalesce(?, directe) AND coalesce(?, font, '') != ''
                WHERE id = ? RETURNING filtres, directe, font, recorre, moviment""",
                (nom, filtres and _text(filtres), font, directe, font, recorre, directe, font, id_camera)).fetchone()
            if fila is None:
                raise NoExisteix("aquesta càmera no existeix")
            if directe and not fila["font"]:
                raise Conflicte("per connectar-la cal l'adreça de la càmera")
            if fila["recorre"] and not fila["moviment"]:
                raise Conflicte("primer cal dir com es mou aquesta càmera")
            if fila["directe"] and not fila["recorre"] and json.loads(fila["filtres"]).get("mira") == ANIMALS:
                raise Conflicte("una càmera en directe només pot mirar ocells, no tots els animals")

    def posa_punt(self, id_camera, punt):
        """On és al mapa. None l'en treu."""
        with self._obre() as con:
            if not con.execute("UPDATE cameres SET punt = ? WHERE id = ?", (punt and json.dumps(punt), id_camera)).rowcount:
                raise NoExisteix("aquesta càmera no existeix")

    def connexio(self, id_camera):
        """(adreça del vídeo, configuració del moviment), amb les contrasenyes. None el que no té."""
        with self._obre() as con:
            fila = con.execute("SELECT font, moviment FROM cameres WHERE id = ?", (id_camera,)).fetchone()
        if fila is None:
            raise NoExisteix("aquesta càmera no existeix")
        return fila["font"], json.loads(fila["moviment"] or "null")

    def posa_moviment(self, id_camera, moviment):
        """Com es mou. None ho treu, i si estava recorrent el paisatge, queda desconnectada."""
        with self._obre() as con:
            if not con.execute("UPDATE cameres SET moviment = ?1, directe = directe AND NOT (recorre AND ?1 IS NULL), recorre = recorre AND ?1 IS NOT NULL "
                               "WHERE id = ?2", (moviment and json.dumps(moviment, ensure_ascii=False), id_camera)).rowcount:
                raise NoExisteix("aquesta càmera no existeix")

    def que_se_n_ha_dit(self, carpeta, numero):
        """(si encara hi és, el veredicte o None) d'un objecte d'una anàlisi."""
        with self._obre() as con:
            fila = con.execute("SELECT o.veredicte FROM objectes o JOIN analisis a ON a.id = o.analisi WHERE a.carpeta = ? AND o.numero = ?", (carpeta, numero)).fetchone()
        return fila is not None, fila and fila["veredicte"]

    def vistes_als_punts(self, des_de):
        """{càmera: espècies vistes des d'aquell dia}, de les que són al mapa (RF-50).

        Com a especies(), sense les dubtoses; i les que avisen, com les invasores, només si algú les ha confirmat.
        El que no se sap de quin dia és no hi surt.
        """
        punts = {}
        with self._obre() as con:
            for fila in con.execute(f"""
                    SELECT camera, nom especie, count(*) vegades, sum(tipus = '{CANT}') sentides, max(data) ultima
                    FROM (SELECT camera, tipus, data, CASE WHEN veredicte IS NULL THEN proposada ELSE especie END nom FROM {OBJECTES}
                          WHERE {VISTES} AND (veredicte IS NOT NULL OR resultat NOT IN ({_marques(AVISEN)})))
                    WHERE data >= ? AND nom NOT IN ({_marques(ALTRES_TIPUS)}) AND camera IN (SELECT id FROM cameres WHERE punt IS NOT NULL)
                    GROUP BY camera, nom ORDER BY vegades DESC, nom""", (*AVISEN, des_de, *ALTRES_TIPUS)):
                punts.setdefault(fila["camera"], []).append({k: fila[k] for k in fila.keys() if k != "camera"})
        return punts

    def connectades(self):
        """{càmera: (adreça sencera, com es mou o None si ha d'estar quieta)} de les que estan en directe."""
        with self._obre() as con:
            return {f["id"]: (f["font"], json.loads(f["moviment"]) if f["recorre"] else None)
                    for f in con.execute("SELECT id, font, moviment, recorre FROM cameres WHERE directe")}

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


def amaga(font):
    """D'una adreça, només on és la càmera: n'hi ha que porten la contrasenya al camí o als paràmetres."""
    if not font:
        return None
    parts = urlsplit(font)
    lloc = parts.netloc.rpartition("@")[2]
    return f"{parts.scheme}://{'***@' if '@' in parts.netloc else ''}{lloc}{'/…' if parts.path.strip('/') or parts.query else ''}"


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
            "so": fila.get("so") or None, "alhora": numero("alhora")}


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
