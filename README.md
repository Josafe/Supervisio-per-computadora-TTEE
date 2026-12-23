# Fauna del delta de l'Ebre

Identificar ocells en fotos del Delta i avisar quan n'apareix un que no és habitual.

- [Especificació](docs/especificacio.md): què ha de fer i com es mesura.
- `dades/ocells_delta.csv`: 454 espècies, amb observacions totals, recents i per mes.
- `dades/ocells_vigilats.csv`: 135 espècies del catàleg espanyol d'exòtiques invasores.

- [Full de ruta](docs/full_de_ruta.md): què ve després i en quin ordre.
- [Resultats](docs/resultats.md): què s'ha mesurat i què falla.
- [Comparativa](docs/comparativa_yolo.md) amb el projecte anterior, fet amb YOLO.

Preparar l'entorn i mesurar (BioCLIP 2 va a `models/bioclip-2` i els pesos de
RF-DETR Medium a `models/rf-detr/medium_coco.pth`):

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
python scripts/baixa_fotos.py
python scripts/baixa_fotos.py --invasores
.venv/Scripts/python scripts/mesura_especies.py
.venv/Scripts/python scripts/mesura_especies.py --detector
.venv/Scripts/python scripts/mesura_especies.py --detector --invasores
```

Revisar una carpeta de fotos o un vídeo:

```powershell
.venv/Scripts/python scripts/revisa.py CARPETA --mes 5
.venv/Scripts/python scripts/revisa_video.py VIDEO --mes 5
```

Ajustar els filtres mirant les teves fotos i vídeos, i després fer-los servir:

```powershell
.venv/Scripts/python scripts/panell.py CARPETA
.venv/Scripts/python scripts/revisa.py CARPETA --filtres llacuna-1
```

Per defecte només es miren els ocells. Al panell es pot dir què es fa amb persones, vehicles,
barques, gossos, gats i bestiar, i en quines zones, mesos i hores. Les persones es tapen sempre
als retalls i als vídeos que es desen.

El panell s'obre a http://localhost:8765, només des d'aquest ordinador. Els filtres es
desen a `filtres/NOM.json`. Sense `--filtres` es fan servir els de `general`.

Repassar al navegador els avisos i la cua (sense carpeta, els últims resultats):

```powershell
.venv/Scripts/python scripts/repassa.py
```

Les respostes es desen a `repas.csv`, dins de la carpeta de resultats.

Engegar l'API, amb la base de dades i la cua d'anàlisis:

```powershell
.venv/Scripts/python scripts/serveix.py
```

Es pot provar al navegador a http://localhost:8770/docs (la pàgina de proves necessita internet).
La base de dades és `resultats/fauna.db`. Per posar-hi el que ja han fet els scripts:

```powershell
.venv/Scripts/python scripts/importa.py
```

Tornar a crear les llistes (Python 3, sense instal·lar res):

```powershell
python scripts/llista_especies.py
python scripts/llista_vigilades.py
```

Passar els tests:

```powershell
.venv/Scripts/python -m unittest discover tests -t .
```

Dades d'observacions: [GBIF.org](https://www.gbif.org), consultades el 2026-12-23.

Codi amb llicència [Apache 2.0](LICENSE). Les dades i les fotos conserven la seva.
