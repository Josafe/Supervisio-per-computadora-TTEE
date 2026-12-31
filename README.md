# Fauna del delta de l'Ebre

Identificar ocells i altres animals en fotos, vídeos i gravacions de so del Delta i avisar quan n'apareix un que no és habitual.

- [Per situar-se](docs/context.md): com està fet, què se sap ja i què falta provar. Comença per aquí.
- [Especificació](docs/especificacio.md): què ha de fer i com es mesura.
- `dades/ocells_delta.csv`: 454 espècies, amb observacions totals, recents i per mes.
- `dades/ocells_llobregat.csv` i `dades/altres_llobregat.csv`: les mateixes llistes per al delta del Llobregat, 408 ocells i 529
  altres animals. Cada càmera diu en quin dels dos llocs és.
- `dades/classificacio.csv`: 3.053 espècies, amb si són autòctones, introduïdes o invasores, quan són al delta de l'Ebre i si
  són gregàries. De documents publicats: [d'on surt](docs/resultats.md).
- `dades/fitxes.csv`: la fitxa de 3.000 espècies, 1.860 amb text. El text és de la Viquipèdia en català, escurçat, i conserva la llicència
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.ca); cada fila diu l'article i la revisió.
- `dades/fotos_tretes.csv`: les fotos de Commons que no serveixen per a una fitxa, per què, i quina hi va en lloc seu.
- `dades/ocells_vigilats.csv`: 135 espècies del catàleg espanyol d'exòtiques invasores.
- `dades/objectes.csv`: 353 objectes i materials, amb el nom en català i en anglès, el grup, de què solen ser i una
  descripció. Escrit per l'assistent, per revisar. La prova en viu en busca els objectes.
- `dades/altres_delta.csv` i `dades/altres_vigilats.csv`: el mateix per als animals que no són ocells, 815 i
  146 espècies. De les vigilades, el cranc blau no és al catàleg: s'hi ha afegit a part. N'hi ha que són de la llista de la Unió Europea.
- `dades/plantes_delta.csv`, `dades/plantes_llobregat.csv` i `dades/plantes_vigilades.csv`: plantes i algues, 1.237, 1.022 i 117.
- `dades/aquatiques_arribades.csv`: 19 espècies aquàtiques de fora que ja són a Catalunya i no surten a les altres llistes.
- [Espècies aquàtiques de fora](docs/invasores_aquatiques.md), 274, i `dades/invasores_aquatiques.csv`: el recull de tot això.

- [Full de ruta](docs/full_de_ruta.md): què ve després i en quin ordre.
- [Resultats](docs/resultats.md): què s'ha mesurat i què falla.
- [Visió nocturna i ratpenats](docs/nit.md): què se'n sap i les tasques que venen.
- [Càmeres als miradors i el mapa](docs/miradors.md): el pla, els contactes del Parc i els permisos.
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

Per mirar tots els animals, i no només els ocells, cal un altre detector (690 MB, Apache 2.0):

```powershell
.venv/Scripts/hf download IDEA-Research/grounding-dino-tiny --revision a2bb814dd30d776dcf7e30523b00659f4f141c71 --include "*.json" "*.txt" "model.safetensors" --local-dir models/grounding-dino-tiny
python scripts/baixa_fotos.py --altres
.venv/Scripts/python scripts/mesura_altres.py
```

Reconèixer els animals pel so, amb BirdNET+ 3.0.1 (353 MB, Apache 2.0). Sense aquest model l'aplicació funciona
igual, però no escolta. De
[Zenodo](https://zenodo.org/records/24362980) calen `BirdNET+_V3.0_Global_12K_FP32.onnx`, desat com a
`models/birdnet/model.onnx`, i `BirdNET+_V3.0_Global_12K_Labels.csv`, com a `models/birdnet/noms.csv`:

```powershell
python scripts/baixa_cants.py
.venv/Scripts/python scripts/mesura_cants.py
.venv/Scripts/python scripts/mesura_cants.py cants_ocells
.venv/Scripts/python scripts/mesura_ajuda.py
.venv/Scripts/python scripts/mesura_ajuda_real.py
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

## L'aplicació

Repassar avisos, configurar càmeres i analitzar fotos, vídeos i gravacions des del navegador. La primera
vegada, i cada cop que canviï `web/`, cal preparar les pantalles (Node 24):

```powershell
cd web
npm install
npm run build
```

Per entrar cal un usuari. Es crea des de la carpeta del projecte, i la contrasenya es demana allà
mateix:

```powershell
.venv/Scripts/python scripts/usuaris.py crea NOM
```

Amb `clau NOM` es canvia la contrasenya i amb `treu NOM` es treu l'usuari. Després:

```powershell
.venv/Scripts/python scripts/serveix.py
```

S'obre a http://localhost:8770, només des d'aquest ordinador. Per obrir-la al telèfon:
[docs/telefon.md](docs/telefon.md). La documentació de l'API és a
http://localhost:8770/docs (necessita internet). Per programar les pantalles, amb el servidor
engegat, `npm run dev` dins de `web`.

Passar totes les proves, en poc més d'un minut. Les de les pantalles obren l'aplicació en un Chrome o un Edge sense finestra,
amb dades d'usar i llençar i models falsos (`npm run pantalles --prefix web`, si es volen soles):

```powershell
.venv/Scripts/python -X utf8 scripts/proves.py
```

Una càmera connectada a la xarxa es pot anar mirant sola: s'hi posa l'adreça en afegir-la o a la seva pantalla. Per provar-ho sense
tenir-ne cap, això fa veure que un vídeo és una càmera i en diu l'adreça:

```powershell
.venv/Scripts/python scripts/camera_simulada.py VIDEO
```

La base de dades és `resultats/fauna.db`. Per posar-hi el que ja han fet els scripts:

```powershell
.venv/Scripts/python scripts/importa.py
```

Tornar a crear les llistes (Python 3, sense instal·lar res):

```powershell
python scripts/llista_especies.py
python scripts/llista_especies.py --plantes
python scripts/llista_vigilades.py
python scripts/llista_vigilades.py --plantes
python scripts/llista_vigilades.py --arribades
python scripts/noms_catalans.py
```

I la classificació, que baixa els documents a `documents/` i en llegeix les taules (cal `pdftotext`, que ja ve amb Git):

```powershell
.venv/Scripts/python scripts/classifica_fauna.py
.venv/Scripts/python scripts/recull_aquatiques.py
```

I les fitxes. Amb `--fotos` baixa també les fotos, a `imatges/fitxes/`:

```powershell
.venv/Scripts/python scripts/fa_fitxes.py --fotos
```

Passar els tests:

```powershell
.venv/Scripts/python -m unittest discover tests -t .
```

I els de les pantalles, dins de `web`: `npm test`.

Dades d'observacions: [GBIF.org](https://www.gbif.org), consultades el 2026-12-23.

El mapa: © els col·laboradors d'[OpenStreetMap](https://www.openstreetmap.org/copyright). `web/src/delta.json` en deriva i té la mateixa llicència, ODbL.

Origen de les espècies: [Catàleg de la biodiversitat de Catalunya](https://ichn.iec.cat/cataleg-de-la-biodiversitat-de-catalunya/)
(Institució Catalana d'Història Natural). Espècies que preocupen a la Unió: [Reglament (UE) 1143/2014](https://eur-lex.europa.eu/eli/reg/2014/1143/oj) i les seves llistes. Quan hi són els ocells: D. Bigas i A. Curcó, *Llista Patró dels ocells del delta de
l'Ebre*, 2015 (Parc Natural del Delta de l'Ebre). Vida en grup: [Storchová i Hořák, 2018](https://doi.org/10.5061/dryad.n6k3n) (CC0).
Hàbits de les aus: [EltonTraits 1.0](https://doi.org/10.6084/m9.figshare.3559887), Wilman i altres, 2014 (CC0).
Text de les fitxes: [Viquipèdia](https://ca.wikipedia.org) (CC BY-SA 4.0). Fotos: [Wikimedia Commons](https://commons.wikimedia.org), amb l'autor i la llicència a cada fitxa.
Noms en català: [Wikidata](https://www.wikidata.org) (CC0), amb alguns corregits a mà.
Foto de l'entrada: [Dario Taraborelli](https://www.inaturalist.org/photos/712053840) (CC0).

Codi amb llicència [Apache 2.0](LICENSE). Les dades i les fotos conserven la seva.
