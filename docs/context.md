# Per situar-se

Un resum per a qui s'hi posa de nou, persona o assistent. No repeteix els detalls: diu on són. Els números entre parèntesis són les
seccions de [resultats.md](resultats.md). Al dia el 2027-01-01.

## Què és

Una aplicació que troba animals en fotos, vídeos, so i càmeres, en diu l'espècie i avisa quan n'hi ha un que no és habitual al delta de
l'Ebre. Té dues cares:

- **La vigilància:** càmeres i fitxers analitzats, avisos i una cua de dubtes que repassa una persona.
- **La guia de butxaca:** la prova en viu amb el telèfon, amb la fitxa de cada animal i la col·lecció de cadascú.

El que ve després és posar càmeres als miradors i un mapa: [miradors.md](miradors.md).

## Paraules que es repeteixen

| Paraula | Què vol dir |
|---|---|
| habitual, inesperada, dubtosa, vigilada | Els quatre resultats possibles d'una espècie (RF-3). Avisen la inesperada i la vigilada; la dubtosa va a la cua |
| vigilada | Invasora d'un catàleg oficial, i el cranc blau. Avisa encara que sigui comuna, tret de tres al Llobregat |
| Repàs, o la cua | On una persona confirma, corregeix o descarta |
| regla, filtre | Què es fa amb cada tipus d'objecte a cada càmera (RF-12) |
| prova en viu | La pantalla `/viu`: es mira amb el telèfon i només es desa la col·lecció |
| fitxa | El text i la foto d'una espècie (RF-35) |
| recorregut, ronda | La càmera que gira i fa zoom sola (RF-51) |

## De la imatge a l'avís

```text
foto, vídeo ──> detector.py ───> filtres.py ──> identificador.py ──> avisos.py i revisio.py ──> basedades.py
                (RF-DETR)        (regles)       (BioCLIP 2)          (avís, cua o res)
                animals.py
                (Grounding DINO, tots els animals)
so ──────────> so.py (BirdNET+)
```

| Si toques | Mira |
|---|---|
| El camí comú de fotos i vídeos | `fauna/analisi.py`, `fauna/passada.py`, `fauna/seguiment.py` |
| La cua d'anàlisis i les càmeres connectades | `fauna/cua.py`, `fauna/directe.py`, `fauna/vigila.py` |
| La càmera que gira i fa zoom | `fauna/recorregut.py` (cap on), `ptz.py` (moure-la), `video.py` (la imatge), `guaita.py` (què se'n fa), `ronda.py` (tot junt) |
| La prova en viu, al servidor | `fauna/viu.py`, `fauna/plomatges.py`, i `fauna/torns.py` (qui passa primer) |
| La prova en viu, al telèfon | `web/src/pantalles/Viu.tsx` i `Visor.tsx`; `noms.ts`, `rastre.ts`, `zoom.ts`, `rafega.ts`, `xarxa.ts`, `escolta.ts` |
| Les adreces de l'API | `fauna/api.py`, i `web/src/api.ts` a l'altra banda |
| Entrada, convidats i seguretat | `fauna/usuaris.py`, `fauna/proteccio.py`, `fauna/persones.py` |
| Les proves de les pantalles | `web/pantalles/`, i `tests/servidor_pantalles.py`, l'aplicació de prova |
| Espècies, orígens i fitxes | `dades/*.csv`, fets pels guions `llista_*.py`, `classifica_fauna.py` i `fa_fitxes.py`. No s'editen a mà si un guió els refà |

Cada fitxer comença dient què fa.

## El que ja sabem

Abans de provar una idea, mira si és aquí.

**Imatge**

- BioCLIP 2 encerta l'espècie en un 90 % de les fotos bones, sense entrenar-lo (1). Afegir-hi milers de noms no ha empitjorat els ocells (17, 35).
- Els ocells petits són el límit. Per trobar-los, trossos de 1.280 píxels (13), o de 640 si la càmera s'està quieta (48). Per dir-ne el nom, uns 70
  píxels (15). Per desar-lo sol, 48 com a mínim (37).
- El zoom digital no afegeix detall: estira els píxels, i amb pocs píxels de veritat hi ha més noms dolents (45).
- Aclarir una imatge fosca o treure'n el soroll fa que es trobin **menys** ocells (26).
- RF-DETR no coneix granotes, peixos ni crancs, i sovint en diu «ocell» (17). Grounding DINO els troba, però s'inventa caixes i és lent per al vídeo (18, 49).
- Es confonen sovint el bernat pescaire amb l'agró roig, i el martinet blanc amb l'agró blanc (45).
- El sexe, l'edat o el plomatge es veuen bé en 16 de les 18 proves. El xoriguer no hi arriba, la polla d'aigua queda en dubte i les races de gallina no surten (42).

**So**

- BirdNET+ 3.0.1 encerta 59 de 67 gravacions d'amfibis i ocells de nit (20), i 47 de 57 de gavines, xatracs i gambes (22).
- Netejar el so abans d'escoltar-lo ho **empitjora**, i la cancel·lació del navegador també. El vent molesta poc; la pluja i les onades, molt (44, i 64 amb soroll gravat).
- El cant ajuda a decidir un ocell dubtós, però només entre les espècies que ja proposa la imatge (22).
- El filtre de veus no és prou bo per deixar un micròfon fix on passi gent (21).

**Càmeres**

- El vídeo arriba tard: quan la càmera diu que ja és quieta, encara ensenya el lloc d'abans. Cal mirar el vídeo mateix (51).
- Recórrer el paisatge per franges va sis vegades millor que fer-ho tot amb el màxim zoom, segons el càlcul (47).
- En un grup dens, el seguiment no serveix per comptar (14): surten molts més números que ocells. Els noms i els avisos aguanten (59).
- Un reflex a l'aigua es reconeix perquè és la còpia cap per avall de l'ocell que té a sobre. S'ha de comparar també amb l'ocell dret: si no, es treuen
  ocells de veritat. La confiança de l'espècie no separa una taca d'un ocell; la mida i la simetria sí (61).
- Dos ocells borrosos que es toquen poden semblar una altra espècie amb prou confiança per avisar: dos esplugabous, un pelicà (61). No n'hi ha prou de mirar si les
  caixes se solapen en aquell moment: de vegades en fan una de sola. Ho evita demanar que un ocell sol digui el mateix nom (62).
- Amb una targeta de 12 GB, la prova en viu dona unes 3 imatges per segon **entre tots** els telèfons. Dos terços del temps són de Grounding DINO (60).

**Pantalles**

- El navegador avisa que una finestra s'ha tancat una mica més tard. Si mentrestant s'ha tornat a obrir, l'avís vell la tancava. Passava en tornar molt de
  pressa de la càmera del telèfon; ara té prova.

**Dades**

- GBIF barreja fòssils i observacions sense data: cal treure-les (31). Diu on miren els observadors, no quants animals hi ha.
- A Commons hi ha fotos mal etiquetades: s'han de mirar totes (35).

## Què s'ha provat de veritat i què no

| | Provat | No provat |
|---|---|---|
| Fotos | Fotos lliures, de prop i triades | Fotos llunyanes del Delta |
| Vídeo | Divuit vídeos de Commons, tretze sense haver-los fet servir per ajustar res (59), i un del propietari, en una terrassa | Una càmera fixa al Delta |
| Molts telèfons alhora | Fins a 24 de simulats, amb els models de veritat (60) | Telèfons i xarxes de veritat |
| Telèfon | La prova en viu, pel propietari: requadres i zoom al seu Android (RF-46), i la foto (RF-53) | RF-47 a RF-52, RF-54 i RF-56, un iPhone, el camp amb dades mòbils |
| Comptar quants n'hi ha alhora | 84 fotos i 15 imatges de vídeo, fins a una desena d'ocells (57) | Un estol de veritat al Delta |
| So | Gravacions fetes a prop, barrejades amb soroll inventat i gravat | Un telèfon a fora, un micròfon fix |
| Càmera connectada | Càmeres simulades | Cap de veritat |
| Càmera amb zoom | Càmera, vídeo i paisatge simulats | Cap de veritat |

**No es pot dir quants animals trobarà al camp.** Tots els percentatges surten de fotos i gravacions fetes per persones, o de simulacions.
