# Resultats

## 1. BioCLIP 2 sense detector ni entrenament (2026-12-23)

263 fotos CC BY o CC0: 164 de 20 espècies habituals fetes al Delta i 99 d'ibis sagrat
d'arreu del món. El model tria entre els 454 noms de `dades/ocells_delta.csv`.

| Mesura | Resultat |
|---|---|
| Encert d'espècie, habituals | 147/164 (90 %) |
| Encert d'espècie, ibis sagrat | 89/99 (90 %) |
| CA-1, ibis sagrats que generen avís* | 98/99 (99 %) |
| CA-2, habituals amb avís fals* | 25/164 (15 %) |

\* Amb una solució de referència de `classifica()`, confiança mínima de 0,6 i mínim de
10 observacions. Són valors provisionals i no s'han ajustat amb aquestes fotos.

La pitjor espècie és el xatrac comú (*Sterna hirundo*), amb 2 encerts de 6.

### Què s'ha vist mirant les 27 fotos fallades

- **Ocell petit o llunyà:** més de la meitat. Al model li arriba sobretot paisatge.
- **Ocell fora del centre:** el model retalla el quadrat central de la foto. En una foto
  clara amb dos ibis, un a cada costat, això en pot treure una bona part.
- **No és un ocell sencer:** dues fotos són de plomes.
- **Espècies semblants:** xatracs en vol, i un martinet blanc confós amb un agró blanc
  amb una confiança de 0,94.
- **L'únic ibis sense avís** era lluny i el model el va prendre per un becplaner amb 0,98.
  Una confiança alta no garanteix l'encert.

### Límits d'aquest mesurament

- BioCLIP 2 es va entrenar amb moltes fotos públiques, i algunes d'aquestes hi poden ser.
  El 90 % pot ser optimista.
- Són fotos fetes per persones. Amb una càmera fixa és probable que vagi pitjor.
- Hi ha entre 6 i 10 fotos per espècie habitual: el percentatge de cada una és orientatiu.
- L'ibis sagrat ja és a la llista de noms perquè té observacions antigues. Una espècie que
  no hi sigui rebrà sempre el nom d'una altra. Cal una llista d'espècies vigilades.

### Conclusió

Sembla que el primer problema és trobar i retallar l'ocell, no entrenar un classificador.
El pas següent és afegir el detector i repetir la prova amb les mateixes fotos.

## 2. Amb el detector RF-DETR (2026-12-23)

Mateixes 263 fotos. RF-DETR Medium, sense entrenar, amb llindar 0,3 triat abans de
mesurar. Troba algun ocell en 258 fotos i en total en surten 651 retalls.

| Mesura | Foto sencera | Només l'ocell més gran | Tots els ocells |
|---|---|---|---|
| Encert, habituals (164) | 147 | 150 | **153** |
| Encert, ibis sagrat (99) | 89 | 87 | **93** |
| Fotos d'ibis amb algun avís* | 98 | 96 | **99** |
| Fotos d'ibis amb una *inesperada** | 87 | 86 | **93** |
| Fotos d'habituals amb algun avís* | 25 | 10 | 32 |
| Fotos d'habituals amb una *inesperada** | 1 | 0 | 1 |

\* Amb la solució de referència de `classifica()`, igual que a la prova 1.

### Què n'hem après

- **Retallar només l'ocell més gran gairebé no millora l'encert** (236 i 237 de 263). La
  conclusió de la prova 1 era massa optimista.
- **Part dels errors eren de la prova, no del model:** la fitxa només diu una espècie, però
  a la foto n'hi ha més. El model encertava un flamenc o un agró blanc que no eren a la fitxa.
- **Mirar tots els ocells és el que més encerta,** i és el que demana RF-2.
- ***Inesperada* i *dubtosa* s'han de tractar diferent.** *Inesperada* surt en 93 de 99
  fotos d'ibis i només en 1 de 164 d'habituals. Quasi tots els avisos falsos són *dubtosa*,
  sovint per ocells molt petits.

### Límits

- Amb tots els ocells, una foto compta com a encert si **algun** retall l'encerta. És una
  mesura més fàcil que les altres dues, i part de la millora pot venir d'això.
- Les diferències són de poques fotos. No demostren que un mètode sigui sempre millor.
- El detector també s'equivoca: ha pres un tronc i una ploma per ocells.
- Continuen fallant els xatracs (3 de 6 encerts per al xatrac comú).

### Decisió

*Inesperada* genera un avís immediat; *dubtosa* va a una cua per revisar amb calma. Amb
tots els ocells i la solució de referència:

| Fotos | Avís | Cua de revisió | Ni avís ni cua |
|---|---|---|---|
| Ibis sagrat (99) | 93 | 6 | 0 |
| Habituals (164) | 1 | 31 | 132 |

Els retalls massa petits es podrien descartar: es mira a la prova 3.

## 3. Espècies vigilades i espècies fora de llista (2026-12-23)

Mateixes fotos, amb tots els ocells i la solució de referència de `classifica()`.

| Noms que coneix el sistema | Ibis (99): avís / cua / res | Habituals (164): avís / cua |
|---|---|---|
| Delta (454) | 93 / 6 / 0 | 1 / 31 |
| Delta i vigilades (575) | 93 / 6 / 0 | 1 / 31 |
| Delta **sense** l'ibis sagrat | 26 / 72 / 1 | 1 / 31 |

- **Si el nom no és a la llista, l'avís clar gairebé desapareix:** de 93 a 26 fotos. El
  sistema li posa el nom d'un altre ocell, sobretot *Mycteria ibis* o *Platalea alba*.
- **La cua fa de xarxa:** 72 de les altres 73 fotos hi van a parar. Per això no es pot
  ignorar: és on apareixerà una espècie que ningú no havia previst.
- **Afegir els 121 noms vigilats que faltaven no ha empitjorat res** mirant tots els ocells.
  Amb la foto sencera, sense detector, l'encert d'habituals baixa de 147 a 145.
- **Descartar dubtosos petits té un preu.** Per sota del 0,5 % de la foto, la cua
  d'habituals baixa de 31 a 18, però es perden del tot 2 fotos d'ibis. No s'ha aplicat.

Límit: només s'ha provat amb una espècie. L'ibis sagrat és gran i fàcil de reconèixer.

## 4. Cinc invasores més (2026-12-23)

138 fotos CC BY o CC0 fetes a Europa, de 87 autors. Tots els ocells de cada foto, 575 noms
i la solució de referència de `classifica()`.

| Espècie | Encert | Avís | Cua | Es perd |
|---|---|---|---|---|
| Cotorra argentina (*Myiopsitta monachus*) | 29/30 | **6** | 2 | **22** |
| Cotorra de Kramer (*Psittacula krameri*) | 29/30 | 28 | 2 | 0 |
| Bec de corall senegalès (*Estrilda astrild*) | 29/30 | 23 | 7 | 0 |
| Oca del Nil (*Alopochen aegyptiaca*) | 29/30 | 30 | 0 | 0 |
| Malvasia de Jamaica (*Oxyura jamaicensis*) | 15/18 | 15 | 2 | 1 |
| **Total** | **131/138** | **102** | **13** | **23** |

- **El model les reconeix bé**, també l'ocell petit i les dues cotorres.
- **La regla actual deixa passar la cotorra argentina.** El model l'encerta, però com que ja
  té 41 observacions recents al Delta surt com a *habitual*.
- **Si les vigilades avisessin sempre**, serien 125 avisos, 12 a la cua i 1 perduda, sense
  cap avís fals nou a les 164 fotos d'habituals de les proves anteriors.
- **L'única que es perdria igualment** és una malvasia de Jamaica llunyana, presa per una
  malvasia capblanca (*Oxyura leucocephala*), espècie amenaçada, amb confiança de 0,90.
  Confondre-les és greu: cap actuació no s'ha de decidir només amb el model.

Límits: les fotos públiques són més fàcils que les d'una càmera fixa, i el model en pot
haver vist algunes durant l'entrenament.

### Després de fer que les vigilades avisin sempre

| Fotos | Avís | Cua | Es perd |
|---|---|---|---|
| Cinc invasores (138) | 125 | 12 | 1 |
| Ibis sagrat (99) | 93 | 6 | 0 |
| Habituals (164) | 1 | 31 | 132 sense avís, com toca |

La cotorra argentina passa de 6 a 29 avisos de 30.

## 5. Seguiment i votació en vídeo (2026-12-23)

26 vídeos de 3 segons, un per espècie, fets amb `scripts/video_prova.py`: la càmera passa
per sobre d'una foto, amb soroll i canvis de llum. S'identifica 1 de cada 5 fotogrames.

- **24 de 26 vídeos** amb l'espècie correcta en algun dels ocells seguits.
- **La votació corregeix els canvis d'opinió.** En 5 ocells el model canviava d'espècie d'un
  fotograma a l'altre (10 fotogrames equivocats). En tots 5 ha guanyat l'espècie correcta.
- **Quan el model dubta molt, l'ocell va a la cua:** el xatrac comú (6 vots de 9) queda amb
  0,50 i el bec de corall amb 0,30.
- Uns 25 fotogrames per segon amb dues proves alhora, sense comptar el dibuix del vídeo.

### Què falla

- **Cotorra de Kramer:** ocells camuflats entre branques, de nit. El detector no en troba cap
  i, per tant, no hi ha ni avís ni cua: **es perden sense que ningú ho sàpiga**.
- **Malvasia de Jamaica:** silueta fosca i llunyana. Queda com a dubtosa i va a la cua.

### Límits

- **No són vídeos de veritat:** l'ocell no es mou, no vola ni passa per darrere d'un altre. Això
  prova que les peces encaixen, no que el sistema funcioni amb una càmera al camp.
- Els fotogrames surten d'una mateixa foto i s'assemblen molt. Amb un vídeo real hi hauria més
  varietat, i encara no sabem si la votació ajudaria més o menys.

## 6. Repetició amb la `classifica()` definitiva (2026-12-23)

Les proves anteriors feien servir una solució de referència. Repetides amb la funció del
propietari (`fauna/avisos.py`), amb detector i tots els ocells, surten els mateixos números:

| Fotos | Avís | Cua |
|---|---|---|
| Ibis sagrat (99) | 93 | 6 |
| Cinc invasores (138) | 125 | 12 |
| Habituals (164) | 1 | 31 |

## 7. Motor de filtres d'objectes (2026-12-23)

Amb els filtres per defecte, abans i després del canvi:

| Què | Resultat |
|---|---|
| 411 fotos amb `revisa.py` | Les 919 files de la taula són iguals |
| 26 vídeos sintètics amb `revisa_video.py` | Els 45 ocells seguits són iguals |
| `mesura_especies.py --detector`, amb i sense `--invasores` | Els fitxers són idèntics |

- **El detector posa a vegades dos noms a la mateixa caixa.** En 401 fotos d'ocells, i a partir
  de 0,2, posa «ovella», «gos» o «persona» a sobre d'un ocell. Per això val el nom més segur, i un
  ocell no es treu mai.
- **Persones tapades:** en 5 dels 647 retalls. Totes les que s'han mirat són mans.
- **Té un preu:** si algú té l'ocell a la mà, el retall pot quedar tapat del tot i no es pot
  repassar. Passa en fotos d'anellament; amb una càmera fixa hauria de ser rar.
- **Provat amb barques, motos i persones**, en fotos i en dos vídeos sintètics. **No s'ha provat
  amb gossos, gats ni bestiar de veritat:** no n'hi ha a les fotos que tenim.

## 8. Base de dades i API (2026-12-23)

Amb els models de veritat i un servidor local:

- **Mateixos resultats:** les 411 fotos pujades per l'API donen les mateixes 919 files que
  `revisa.py`. Els 26 vídeos amb l'script continuen donant els mateixos 45 ocells.
- **Temps:** 7 s per pujar les 411 fotos i 51 s per analitzar-les amb 3 vídeos, comptant la càrrega
  dels models i amb altres proves en marxa alhora.
- **Tancament brusc a mitja anàlisi:** en tornar a engegar, la tallada queda com a fallada, sense
  resultats, i la que esperava torn es fa. Els originals pujats no hi queden.
- **Importació:** 27 carpetes fetes pels scripts, 51 objectes. Una carpeta no entra dues vegades.

Límit: s'ha provat amb una sola persona fent-lo servir i sense cap vídeo llarg.

## 9. Aplicació web (2026-12-24)

Provada a mà al navegador, amb els models de veritat i una carpeta de dades a part:

- **Càmera nova:** foto de cinc flamencs, amb els cinc trobats. En dibuixar una zona que en deixa
  un fora, diu «Abans 5, Ara 4: 1 fora de la zona».
- **Anàlisis:** dues, amb 8 fotos i 2 vídeos sintètics. Una foto trencada posada expressament surt a la
  llista de fitxers que no s'han pogut mirar i no atura la resta. El vídeo es reprodueix.
- **Repàs, espècies i CSV:** funcionen. Cap error a la consola del navegador.
- **Mòbil (390 píxels d'ample):** cap pantalla es desborda. Provat amb la mida emulada, no amb un telèfon.
- **La primera foto va trigar més d'un minut**, amb un altre programa ocupant gairebé tota la
  targeta gràfica. Amb els models ja carregats, les dues anàlisis van trigar menys de 15 s.

Límit: no s'ha provat amb cap vídeo llarg ni amb ningú que no conegui el projecte.

## 10. Entrada amb usuari (2026-12-24)

- **Sense entrar no surt cap dada:** un test recorre totes les adreces de l'API i totes responen que
  cal entrar. Una adreça nova queda tancada encara que ningú hi pensi.
- **Provat al navegador**, a l'ordinador i amb la mida d'un mòbil: contrasenya dolenta, entrar, sortir i
  cinc errors seguits.
- **Si l'entrada caduca a mitja feina**, en tornar a entrar el que s'havia escrit continua allà.
- Una base de dades de la versió anterior s'actualitza sola i en queda una còpia.

Límits: el recompte d'errors es perd si es tanca el servidor. Encara no s'ha provat per HTTPS ni des
d'un altre aparell.

## 11. Preparació per al telèfon (2026-12-24)

El servidor de veritat s'ha provat darrere d'un intermediari HTTPS fet per a la prova, que envia les
mateixes capçaleres que el codi font de Tailscale:

- Funcionen les pantalles, entrar i sortir, els retalls, el vídeo per trossos i una pujada de 200 MB.
- Es rebutgen un altre nom i una petició que ve d'una altra web. La galeta només viatja per HTTPS.

Amb Tailscale instal·lat, l'adreça privada respon amb un certificat vàlid, però amb «Invalid host header»:
l'aplicació s'havia engegat amb l'adreça d'exemple de la guia. Ara amb `--telefon` la demana ella mateixa.

**Falta** entrar-hi per l'adreça de veritat i des d'un telèfon.

## 12. Primers vídeos reals (2026-12-24)

Cinc vídeos de Wikimedia Commons (`dades/videos_reals.csv`), tres imatges fixes de cadascun, triades
per una regla fixa. Els ocells s'han comptat abans de passar el sistema (`dades/recompte_videos.csv`)
i després s'han mirat les caixes una per una. Filtres per defecte.

| Vídeo | Ocells | Ben trobats | Caixes de més |
|---|---|---|---|
| Cigonyes volant | 15 | 14 | 0 |
| Gavià, de prop | 3 | 3 | 1: l'ocell mort que es menja |
| Arpella, lluny | 3 | 3 | 0 |
| Platja, per un telescopi | 21 | 19 | 1: un ocell trobat dues vegades |
| **Corbs marins, petits i entre onades** | **uns 75** | **3** | 0 |

- **Els ocells petits d'una imatge gran es perden gairebé tots, i ningú no ho sabria:** no hi ha ni
  avís ni cua. La imatge és de 3840 × 2160 i el detector la redueix molt abans de mirar-la.
- **Quan el sistema està segur de l'espècie (0,6 o més), l'encerta:** 24 de 24. Tots els noms
  equivocats queden per sota i van a la cua. Els tres corbs marins trobats tenien nom equivocat.
- Dues cigonyes que s'encreuen compten com una de sola.

### Prova: mirar la imatge per trossos

El mateix detector, amb trossos que se solapen un 20 %. És un experiment: no és al programa.

| | Imatge sencera | Trossos de 1280 | Trossos de 640 |
|---|---|---|---|
| Caixes als corbs marins (uns 75) | 3 | **40** | 40 |
| Caixes a la resta (42 ocells) | 40 | 41 | 45 |
| Segons per imatge de 1920 × 1080 | 0,06–0,11 | 0,10–0,19 | 0,36–0,54 |
| Segons per imatge de 3840 × 2160 | 0,13–0,17 | 0,56–0,62 | 1,8–2,0 |

- **Amb 1280 es troba més de la meitat dels corbs marins:** de les 40 caixes, 39 són ocells diferents.
  A la resta de vídeos no se'n perd cap de nou.
- **Amb 640 no se'n troben més**, és més lent i trenca els ocells grans: 6 caixes per a un sol gavià.

### Límits

- El recompte l'ha fet Claude, no una persona, i el dels corbs marins és aproximat. L'espècie de cada
  vídeo és la que en diu l'autor.
- Són 15 imatges de 5 vídeos, i les de cada vídeo s'assemblen: serveix per trobar problemes, no per
  donar un percentatge d'encert.
- Falta mesurar els vídeos sencers: quantes vegades un ocell canvia de número i quants avisos falsos
  hi ha per minut.

## 13. Mirar per trossos, ja al programa (2026-12-24)

Una imatge de més de 1280 píxels es mira sencera i per trossos (RF-21). Mateixes 15 imatges:

| | Abans | Ara |
|---|---|---|
| Corbs marins trobats (uns 75) | 3 | **unes 40 caixes** |
| La resta (42 ocells): ben trobats | 39 | 40 |
| La resta: caixes de més | 2 | 1 |
| Segons per imatge de 1920 × 1080 | 0,07 | 0,12 |
| Segons per imatge de 3840 × 2160 | 0,11–0,14 | 0,4 |

- **Trobar-los no és reconèixer-los.** De les 40 caixes, només 2 tenen el nom correcte. A les imatges
  fixes tots els noms són dubtosos i cap no avisa.
- **Les fotos antigues no canvien:** cap de les 406 no passa de 1280 píxels. En 60 triades a l'atzar, el
  resultat és idèntic.

### Vídeos sencers

| Vídeo | Objectes amb número, abans | Ara | Avisos falsos, abans | Ara |
|---|---|---|---|---|
| Arpella: **un sol ocell** | 14 | **10** | 0 | 0 |
| Cigonyes (18 s) | 58 | 55 | 2 | 1 |
| Platja: 7 ocells | 10 | 9 | 0 | 0 |
| Corbs marins (tall de 6 s) | 25 | **147** | 0 | 2 |
| Gavià: un ocell viu i un de mort | no mesurat | **22** | – | 0 |

- **El seguiment no aguanta amb vídeo real.** Un mateix ocell rep molts números. Als vídeos sintètics no
  es veia, perquè l'ocell no es movia. Comptar ocells amb aquests números no serveix.
- **La cua s'ompliria:** 145 dubtosos en 6 segons de corbs marins.
- **Els 5 avisos falsos, d'abans i d'ara, surten d'ocells vistos 5 fotogrames o menys, amb un sol
  vot.** Exigir un temps mínim (`segons_minims`, que ja existeix) els trauria. No s'ha provat encara.
- Causa probable dels canvis de número: les deteccions per sota de 0,3 es treuen abans d'arribar al
  seguidor, que les necessita per no perdre un ocell quan es veu pitjor. S'ha de comprovar.

## 14. Seguiment arreglat (2026-12-24)

- **Causa principal:** dues caixes només eren el mateix ocell si se solapaven, i quan un ocell bat les
  ales la caixa canvia de forma de cop. Ara es fa servir DIoU, que també mira a quina distància són.
- **Causa secundària:** les deteccions fluixes es treien abans d'arribar al seguidor. Ara les que passen
  de 0,2 poden continuar un ocell, però no començar-ne cap. Soles baixaven l'arpella de 10 a 8.
- **Un ocell vist menys de mig segon no avisa:** va a la cua (RF-9).

| Vídeo | Números, secció 13 | Ara | Avisos falsos, secció 13 | Ara |
|---|---|---|---|---|
| Arpella: un ocell | 10 | **2** | 0 | 0 |
| Platja: 7 ocells | 9 | **7** | 0 | 0 |
| Cigonyes (18 s) | 55 | 43 | 1 | 0 |
| Corbs marins (tall de 6 s) | 147 | 107 | 2 | 0 |
| Gavià: un de viu i un de mort | 22 | 18 | 0 | 0 |

El llindar de DIoU (-0,3) s'ha triat mirant dues coses: quants números surten i quants salts bruscos fa
cada número. Amb -0,4 els corbs marins passen de 36 a 77 salts: comença a confondre ocells.

- **Els avisos falsos els ha tret el seguiment, no la regla del mig segon:** cap dels ocells vistos menys
  de mig segon hauria avisat. La regla queda per protecció, amb tests, però aquí no s'ha posat a prova.

### Límits

- **S'ha triat i mesurat amb els mateixos cinc vídeos.** Amb vídeos nous pot anar pitjor.
- **En un grup dens encara no serveix per comptar**, i la cua s'omple: 107 dubtosos en 6 segons.
- El gavià s'ha mesurat amb les deteccions desades abans, no amb una passada sencera.
- El número d'ocells de debò dels vídeos de cigonyes i corbs marins no se sap.
- **De vegades es tapa un ocell com si fos una persona.** Mirar per trossos ho empitjorava: de 7 a 54
  fotogrames, d'uns 3100 (platja, gavià i arpella). Amb una correcció en queden 24. No s'ha estret més
  per no deixar cap persona sense tapar. L'espècie es decideix abans de tapar i no hi perd res, però el
  retall i el vídeo desats poden sortir amb l'ocell tapat.
- Els números de la taula són d'abans d'aquesta correcció, que només treu caixes de persona.

## 15. Quants píxels ha de fer un ocell (2026-12-24)

Retalls de tres vídeos, encongits a poc a poc i identificats un per un, sense votar entre fotogrames.
La mida és la del costat llarg de l'ocell. Percentatge amb l'espècie correcta:

| Mida | Arpella | Cigonyes | Gavià |
|---|---|---|---|
| Original | 76 % | 52 % | 50 % |
| 100 px | 71 % | 46 % | 40 % |
| 70 px | 71 % | 42 % | 46 % |
| 50 px | 74 % | 37 % | 38 % |
| 35 px | 68 % | 24 % | 31 % |
| 25 px | 35 % | 8 % | 15 % |

- Per sota d'uns 50 píxels es perd molt; per sobre de 70 gairebé no es guanya res. **Objectiu
  provisional: 70 píxels.**
- La mida no ho és tot: els corbs marins del vídeo fan 86 píxels i gairebé cap no surt bé.
- Límits: tres espècies, entre 17 i 79 retalls, molts del mateix ocell. Un ocell encongit es veu més net
  que un de llunyà de debò (aire, boira, vibració del teleobjectiu), i aquí el detector ja l'havia trobat.
- Amb una càmera 4K (3840 píxels d'ample), 70 píxels per ocell vol dir una franja d'uns 65 m d'ample per a
  un ocell d'1,2 m, uns 50 m per a un de 0,9 m i uns 9 m per a un de 17 cm. La distància no canvia aquests
  metres: canvia el teleobjectiu que cal.

## 16. Grups a la cua (2026-12-24)

Amb els vídeos de cigonyes, corbs marins, platja i gavià, els 139 dubtosos queden en **24 casos** (RF-22):
els 107 corbs marins en un, 5 ocells de la platja en un altre i 6 deteccions de les cigonyes en un altre.

- Els 10 segons i el mínim de 5 són una tria raonada, provada amb aquests vídeos i prou.
- Un ocell rar i dubtós dins d'un grup es veu menys que sol. Per això les imatges es poden mirar totes, i
  treure'n les que no hi toquin.
- El número del grup són deteccions, no ocells: un mateix ocell hi pot sortir més d'un cop.

## 17. Altres animals: què en sap el sistema d'ara (2026-12-24)

160 fotos lliures de 16 espècies (amfibis, rèptils, peixos, crancs, caragol poma, senglar i guineu), fetes a
Europa. Cada foto es compara amb els 1158 noms possibles: els ocells d'abans i 584 espècies més, de
`dades/altres_delta.csv`. No s'ha entrenat res. Ho repeteix `scripts/mesura_altres.py`.

| Què es mira | Resultat |
|---|---|
| L'espècie és la correcta | **141 de 160 (88 %)** |
| És entre les cinc primeres | 153 de 160 |
| El grup és el correcte | 155 de 160 |
| Encerta i n'està segur (0,6 o més) | 135 de 160 |
| Falla i n'està segur | 5 de 160 |
| **El detector hi troba alguna cosa** | **85 de 160** |

- **Afegir noms no fa mal als ocells:** 234 de 263 fotos encertades abans, i 234 després.
- **Els errors són sobretot fotos difícils:** ous de serp, un ull de granota, animals diminuts. L'error que sí que
  importa és entre tortugues: dues de rierol, que és autòctona, es diuen de Florida, que és invasora, amb un
  85 % i un 98 % de seguretat.
- **El detector és el que falta.** No té cap tipus per a aquests animals: a 58 fotos en diu «ocell». El programa
  d'avui els posa llavors un nom d'ocell: de 88 caixes, 78 van a la cua, 9 surten com a ocell habitual i 1 avisa.
  Amb tots els noms, 84 de les 88 caixes reben el grup correcte i 78 l'espècie correcta.

### Límits

- Són fotos triades per persones, de prop i amb l'animal al mig. En una càmera fixa anirà pitjor.
- Només 10 fotos de cada espècie, i BioCLIP 2 pot haver vist fotos d'iNaturalist quan es va entrenar.
- No mesura res sota l'aigua tèrbola. L'única foto així, una carpa, falla.

## 18. Un detector que busca el que li escrius (2026-12-24)

Grounding DINO tiny (IDEA-Research, Apache 2.0, 690 MB), sense entrenar-lo, amb les mateixes 160 fotos. Se li
demana «animal.» i cada caixa es retalla i s'identifica amb els 1158 noms. Caixes amb seguretat de 0,3 o més.

| | RF-DETR, el d'ara | Grounding DINO |
|---|---|---|
| Fotos on troba alguna cosa | 85 de 160 | **159 de 160** |
| Fotos amb alguna caixa que rep l'espècie correcta | 79 de 160 | **146 de 160** |
| Temps per imatge | uns 0,07 s (1080p) | 0,14 s |

- **S'inventa animals:** en 40 trossos buits dels vídeos reals (aigua, sorra, cel), posa alguna caixa en 33.
- **L'identificador els frena:** només 1 dels 40 trossos rep un nom amb 0,6 o més de seguretat. Els altres
  serien dubtosos, i omplirien la cua si no es filtren.
- **Demanar-li una llista** («bird. frog. toad...») en lloc d'«animal» s'inventa menys, 7 de 40, però troba
  menys: 144 fotos, i 131 amb l'espècie correcta.
- En 13 fotos, alguna de les caixes rep un nom equivocat amb seguretat.
- Fa unes 7 imatges per segon: serveix per a fotos cada cert temps, no per seguir animals en vídeo.

### Límits

- Els mateixos de la secció 17: fotos de prop i triades. Els llindars s'han mirat amb aquestes mateixes fotos.
- Els 40 trossos buits són fàcils i s'assemblen entre ells. No n'hi ha cap de canyís, fang o de nit.
- És una prova a part. Com queda dins del programa és a la secció 19.

## 19. Una càmera que mira tots els animals (2026-12-24)

L'opció de RF-23 tal com la fa el programa: els dos detectors junts, sense caixes repetides, i cada caixa
comparada amb els noms d'ocells i d'altres animals. Ho repeteix `scripts/mesura_altres.py` amb les 160 fotos.

| 160 fotos d'altres animals | Només ocells | Tots els animals |
|---|---|---|
| Hi troba alguna cosa | 85 | **158** |
| Alguna caixa rep l'espècie correcta | cap: només sap noms d'ocells | **144** |

- **Els ocells no hi perden:** 235 de 263 fotos senceres encertades, amb els noms d'ocells o amb tots.
- **Temps:** uns 0,9 s per foto amb la targeta gràfica ocupada per un altre programa.
- **Trossos buits:** el detector posa caixes en 29 de 40. Es descarten les que no s'assemblen a cap animal (cap nom
  arriba al 15 %): en queden 24, en 10 trossos. A les fotos amb animals, això només en perd 8 de 302.
- **A la cua:** 6 fotos amb animals i els 40 trossos buits, analitzats junts, donen 3 casos per repassar: un avís,
  una espècie poc vista (falsa, un tros buit amb nom de mostela) i un grup de 27 dubtosos.
- **Avisos equivocats en espècies d'aquí:** 2 fotos de 90. Un gripau corredor surt com a gripau asiàtic i una tortuga
  de rierol, com a tortuga de Florida.
- **Caragol poma:** de les espècies vigilades del gènere, només es fa servir *Pomacea maculata*, la que consta al
  Delta. Amb *P. canaliculata* a la llista, 8 de les 10 fotos rebien el nom equivocat.
- **Cranc blau:** no és al catàleg oficial d'invasores i sortia com a habitual. El propietari ha decidit que avisi
  sempre, i ara és a la llista de vigilades: avisa en 8 de les 10 fotos. De les altres dues, una queda dubtosa i
  l'altra rep el nom d'un cranc d'aquí amb un 85 % de seguretat. Carpa, gambúsia, cranc de riu americà i tortuga de Florida sí que hi són.

### Límits

- Els de les seccions 17 i 18. El 15 % s'ha triat amb aquestes mateixes fotos.
- La llista d'espècies invasores s'ha ajustat després de veure els errors del caragol poma.
- No s'ha provat amb cap càmera fixa, ni de nit.

## 20. Reconèixer-los pel so (2026-12-24)

BirdNET+ 3.0.1, sense entrenar-lo, amb 67 gravacions lliures d'iNaturalist (`dades/cants.csv`) de 6 amfibis i 4
ocells que se senten sobretot de nit. Totes són de l'abril de 2026 o posteriors: el model es va entrenar amb
gravacions de fins al 17 de març de 2026. De cada una es miren tots els trossos de 3 segons i val la seguretat més
alta. Ho repeteix `scripts/mesura_cants.py`.

| Espècie | És la primera, amb els noms del Delta | Seguretat de 0,5 o més |
|---|---|---|
| Granota verda | 7 de 8 | 7 |
| Gripau corredor | 5 de 5 | 5 |
| Reineta meridional | 4 de 5 | 4 |
| Tòtil | 4 de 4 | 4 |
| Granoteta de punts | 1 d'1 | 1 |
| Granota toro (invasora) | 9 de 9 | 8 |
| Bitó | 4 de 7 | 5 |
| Mussol comú | 10 de 10 | 10 |
| Torlit | 9 de 9 | 7 |
| Rascló | 6 de 9 | 7 |
| **Totes** | **59 de 67** | **58 de 67** |

- **La llista del Delta ajuda:** amb els 11.725 noms del model, la primera només és bona en 54 de 67.
- **Cap amfibi de més:** cap gravació no rep, ni amb 0,1, el nom d'un amfibi que no hi toqui. Tampoc els tres vídeos reals
  que tenen so.
- **Cap avís de més:** cap espècie vigilada no surt amb 0,5 o més on no toca.
- **Altres ocells:** a 0,5 o més surten 25 noms que la fitxa no diu, com el siboc, la boscarla de canyar o
  l'oreneta. Poden ser-hi de debò, cantant al fons: la fitxa només en diu un. No s'ha comprovat escoltant-les.
- **Sense targeta gràfica:** 16 minuts de so en 16 segons.

### Límits

- Són gravacions curtes, fetes a prop i triades per persones. Un micròfon fix, amb vent i de lluny, anirà pitjor.
- D'algunes espècies n'hi ha molt poques: de granoteta de punts, una.
- El gripau d'esperons no és al model. Dels tritons i l'ofegabous tampoc, i gairebé no canten.
- És una prova a part. Dins del programa, a la secció 21.

## 21. El cant ajuda la imatge (2026-12-24)

El programa ja escolta gravacions i vídeos (RF-24). Quan un ocell d'un vídeo és dubtós, cada espècie que proposa la
imatge pesa pel que es veu i pel que se sent: `imatge × (so + 0,2)`. El 0,2 és el que val no sentir-la, perquè un ocell
pot callar i el que canta pot no sortir al pla.

**Simulació, no vídeos reals** (`scripts/mesura_ajuda.py`): 54 de les 401 fotos d'ocells queden dubtoses, i en 44 la
imatge proposa la bona entre les cinc primeres. D'aquests ocells no hi ha gravacions: la seguretat del cant és una de les
que ha tret el model quan sentia l'espècie bona a les gravacions de la secció 20.

| Què se sent | Ben resoltes | Mal resoltes |
|---|---|---|
| L'ocell que es veu | 31 de 54 | 0 |
| Qualsevol altre animal | 0 | 0 |

- **El cas dolent:** si canta fort una altra de les espècies que proposa la imatge, s'equivoca en 43 de 226 proves (19 %).
  Pot passar amb ocells semblants que van junts, com gavines o xatracs.
- **Per què 0,2:** amb 0,1 en resol 37, però s'equivoca en 80. Amb 0,3 en resol 27, i s'equivoca en 27.
- **Granotes:** no s'ha pogut mesurar, només n'hi ha 5 fotos de dubtoses. I al programa el so només ajuda ocells.

**De punta a punta**, amb els models de debò: 7 gravacions en 16 segons, i 43 segons de vídeo amb so en menys de dos
minuts. Dues gravacions de granota toro avisen. En una tercera només arriba al 12 % i no s'apunta. Als dos vídeos reals
amb so se senten pardals i caderneres, però cap de les espècies que la imatge proposava: el cant no hi ha canviat res. Una hora de so
es llegeix amb poc més d'1 MB de memòria.

**Veus de persones.** El model té una classe per a la veu humana. No es desa cap tros on arriba al 2 %.

- Una veu sola la sent sempre, entre el 62 i el 87 %. Totes les proves són amb una sola veu, i sintètica.
- Barrejada amb un cant igual de fort, només la troba en 8 de 17 proves. Deu decibels més fluixa, en 5.
- De les 67 gravacions reals, una té una veu clara. Cap es queda sense tros per desar.

### Límits

- Falta el més important: vídeos reals d'ocells dubtosos que cantin.
- El 25 % i el 0,2 s'han triat amb aquestes mateixes dades.
- A les 67 gravacions, amb un 25 % o més surten 46 noms a més del que diu la fitxa. Poden ser animals del fons o errors:
  no s'ha comprovat escoltant-les.

## 22. El cant amb gravacions dels mateixos ocells (2026-12-24)

57 gravacions lliures més d'iNaturalist (`dades/cants_ocells.csv`, 57 MB), totes de l'abril de 2026 o posteriors: gavines,
xatracs i gambes, que la imatge confon sovint. De la gavina capblanca, la capnegra i la corsa no n'hi havia cap.

**Reconèixer-los pel so** (`scripts/mesura_cants.py cants_ocells`):

| Grup | És la primera, amb els noms del Delta | Seguretat de 0,5 o més |
|---|---|---|
| Gavines (3 espècies) | 8 d'11 | 8 |
| Xatracs i fumarells (6 espècies) | 16 de 18 | 16 |
| Gambes i xivitones (6 espècies) | 23 de 28 | 27 |
| **Totes** | **47 de 57** | **51 de 57** |

**Ajudar la imatge** (`scripts/mesura_ajuda_real.py`): 52 fotos de 6 d'aquestes espècies, senceres i encongides perquè
l'ocell quedi com si fos lluny. Cada foto dubtosa s'ajunta amb totes les gravacions de la seva espècie, i amb totes les de
les altres 14, com si cantés un veí semblant.

| Costat llarg de la foto | Dubtoses | La imatge proposa la bona | Canta ella: ben resoltes | Canta un veí: mal resoltes |
|---|---|---|---|---|
| Sencera | 13 | 13 | 49 % | 1,7 % |
| 64 píxels | 28 | 17 | 25 % | 1,6 % |
| 40 píxels | 36 | 11 | 18 % | 0,5 % |
| 28 píxels | 43 | 10 | 4 % | 0,7 % |

- **Quan canta l'ocell que es veu**, amb el pes d'ara (0,2) les mal resoltes són el 0,0 %.
- **El cas dolent de la secció 21 és rar:** el 19 % era si el veí que canta és just una de les altres espècies que proposa la
  imatge. Amb qualsevol d'aquests veïns s'equivoca en el 0,9 %.
- **El límit és la imatge:** com més petit l'ocell, menys vegades l'espècie bona és entre les cinc que proposa, i el so
  només tria entre aquestes. Llavors el cant surt igualment, però a part, com a «només s'ha sentit».
- **El pes es queda a 0,2:** amb 0,1 en resol el 20 % en lloc del 18 %, i els errors pugen del 0,9 a l'1,5 %.

### Límits

- La foto i el so són de l'espècie bona, però no del mateix moment ni del mateix ocell.
- Són 52 fotos i 57 gravacions. D'alguna espècie només n'hi ha una o dues.
- Encongir una foto no és el mateix que gravar de lluny: hi falta la calitja, el moviment i el vent al micròfon.
- Encara no s'ha provat amb cap vídeo real en què un ocell dubtós canti.

## 23. Càmeres en directe, simulades (2026-12-24)

No hi ha cap càmera connectada encara. `scripts/camera_simulada.py` fa veure que un vídeo ho és: l'envia per RTSP, a la seva
velocitat i sense parar. Prova amb els models de veritat i dues càmeres alhora: `cigonyes.webm` (25 fotogrames per segon,
amb contrasenya) i `fumarell.mp4` (10 per segon, amb so).

- **Funciona sol:** en connectar-la surt la foto del lloc, amb quatre cigonyes ben dites, i cada tros passa a la cua.
- **Es mira una part:** amb les dues alhora, entre el 33 i el 42 % del que enviava cada una, en els dos primers minuts. Un tros de 20
  segons de les cigonyes triga uns 30 segons.
- **Avaria:** en parar les càmeres, la pantalla diu «Sense connexió». En tornar a engegar la de les cigonyes, s'hi connecta
  sola en menys d'un minut.
- **El repàs s'omple:** cada tros de les cigonyes dona unes 20 deteccions per confirmar, en 3 casos, i el vídeo sempre és el
  mateix. Amb una càmera de veritat, un ocell que es queda al davant faria igual.
- **Arreglat el mateix dia (RF-26):** un cas obert no es repeteix. Dels tres trossos de cigonyes desats abans d'arreglar-ho, el
  primer té 60 resultats. Aplicant-hi la regla, el segon passa de 59 a 0 i el tercer de 53 a 1. En directe, els trossos
  repetits de les cigonyes i de l'arpella ja no surten.

### Límits

- Una càmera simulada no té talls de xarxa, imatges trencades ni marques amb manies. Falta provar-ho amb una de veritat.
- La prova ha durat uns minuts, no dies. I els vídeos es repeteixen: és el cas més fàcil per a la regla de no repetir.
- Moltes càmeres envien el so en G.711, que es queda en 4 kHz i perd els cants més aguts. Si la càmera deixa triar, millor AAC.

## 24. Avisos al telèfon (2026-12-24)

- **El xifratge** dona exactament el mateix resultat que l'exemple oficial de l'RFC 8291.
- **De punta a punta:** Chrome i Edge, a l'ordinador i amb un perfil buit, s'han apuntat als avisos i n'han rebut un de prova
  pels serveis de Google i de Microsoft.
- **Amb una foto d'ibis sagrat** i els models de veritat, a Chrome ha arribat «Ibis sagrat i 1 més. Espècie vigilada», amb
  l'adreça del seu repàs.
- **Si la cua és plena, l'avís s'espera:** amb una càmera en directe al davant, aquella mateixa foto ha trigat uns 30 segons.

Falta provar-ho amb un telèfon, i sobretot amb un iPhone: el servei d'Apple no s'ha provat.

## 25. Una càmera que ha deixat de veure-hi (2026-12-24)

150 fotos, cada una fent de «foto del lloc», i la mateixa foto canviada expressament. Què en diu d'una sola imatge:

| Canvi | Què en diu |
|---|---|
| Cap, o vent (1 %) | bé 300 de 300 |
| Més fosca, més clara, amb ombres, amb boira mitjana | bé 737 de 750 |
| Molt fosca | bé 139, «no s'hi veu res» 11 |
| Moguda un 5 %, un 15 % o girada 5 graus | «s'ha mogut» 448 de 450 |
| Un altre lloc | «no es reconeix» 144, «borrós» 6 |
| Desenfocada, poc | nota 115 de 150 |
| Desenfocada, força | nota 134 de 150 |
| Tapada | 150 de 150 |
| Boira espessa | nota 137 de 150 |
| Gotes que en tapen prop de la meitat | nota 3 de 150: **no serveix** |

Per avisar cal, a més, que duri 10 o 30 minuts. Les fotos són de prop i la llum està imitada: falta provar-ho amb dies sencers
d'una càmera fixa, amb aigua i canyís que es mouen.

## 26. Amb poca llum (2026-12-24)

142 fotos on de dia es troba l'ocell, enfosquides i amb soroll. «Segur» vol dir prou per avisar (70 %).

| Imatge | Troba l'ocell | Encerta l'espècie | N'està segur | Segur i equivocat |
|---|---|---|---|---|
| De dia | 100 % | 84 % | 82 % | 7 |
| En gris, com amb infrarojos | 96 % | 70 % | 59 % | 4 |
| Capvespre | 96 % | 84 % | 79 % | 3 |
| Molt fosc | 89 % | 80 % | 68 % | 2 |
| Quasi negre | 51 % | 74 % | 66 % | 4 |
| Molt fosc i en gris | 72 % | 53 % | 36 % | 0 |

Els percentatges d'espècie són sobre els ocells trobats. **Aclarir la imatge abans no ajuda:** de «molt fosc», en troba el 77 %
i no el 89 %; i netejant-ne el soroll, el 62 %. Per això no es fa.

## 27. La prova en viu (2026-12-24)

Amb Chrome a l'ordinador i un vídeo fent de càmera: unes 13 a 17 imatges per segon, i 5 si busca qualsevol animal. La primera
resposta triga uns 14 segons, perquè es carreguen els models. Amb el telèfon hi haurà també el temps de la xarxa. Buscant
qualsevol animal, d'algun corb marí en diu tortuga amb poca seguretat.

## 28. Buscar més objectes a la prova en viu (2026-12-24)

RF-DETR només coneix 80 noms, i cap és roba, una eina o un moble petit. Grounding DINO tiny, que ja hi era per als animals,
busca les paraules que se li donen. Ara són les de `dades/objectes.csv`, un grup cada vegada.

No hi havia fotos de roba ni d'objectes per mesurar **quants en troba**. Només s'ha mesurat la velocitat i què diu en 40 fotos
d'animals, on gairebé tot el que digui és inventat o és el fons:

| Grup | Imatges per segon | Noms en 40 fotos |
|---|---|---|
| Casa | 5,5 | 4 |
| Cuina | 5,3 | 8 |
| Roba | 4,8 | 8 |
| Eines | 4,2 | 6 |
| Escriptori i aparells | 3,9 | 5 |
| Carrer i natura | 3,8 | 29, sobretot arbres i tanques que hi són |
| Tot | 0,7 | 14 en 12 fotos |

- Ha de triar un nom de la llista, encara que no hi sigui: d'una bombona de butà en diu «paperera». Sense les paraules «animal» i
  «persona» entre les opcions, d'un ocell en deia «clau anglesa».
- Els materials sols **no van bé**: d'un ocell en diu «plàstic», i d'una anguila, «metall». No es busquen. El CSV diu de què
  sol ser cada cosa, que no és el mateix que reconèixer-ho.

## 29. Ocells que no ho són (2026-12-24)

Un vídeo del propietari, gravat amb el telèfon en una terrassa (4K, 10 segons), va deixar 15 casos per repassar. Les dues
tórtores turques les va dir bé (98 i 97 %), però dels 15 casos només un sembla un ocell. Els altres eren un cistell, una
garrafa, plantes, el cursor d'una pantalla i retalls tapats del tot.

Causes: a 4K es miren molts trossos, i amb un llindar del 30 % el detector hi veu ocells que no hi són. Després, l'espècie
sempre es tria entre ocells: no hi havia manera de dir «cap».

Ara, abans d'enviar un ocell **dubtós** a Repàs:

- Si el retall fa 250 píxels o més, es torna a mirar ampliat. Si de prop no s'hi veu cap ocell (30 %), es descarta.
- Si més de la meitat ha de quedar tapada per persones, també: ningú no en podria dir res.

| Prova | Resultat |
|---|---|
| Els 15 casos del vídeo | En queden 5: l'ocell llunyà, el cursor, el cistell, la garrafa i una taca |
| 78 ocells clars, en retalls de 300 píxels | Es confirmen tots |
| Vídeo de les gavines, 19 seguiments | Només se'n descarta un més, i és un esquitx d'aigua |

- El límit de 250 surt de mesurar-ho: dels corbs marins llunyans, en retalls de fins a 215 píxels, la segona mirada només en
  confirmava 5 de 107, i això acceptant un 15 %. Per això els petits continuen anant a Repàs, també els que no són ocells.
- El que el sistema té clar, i el que avisa, no canvia. El que es descarta queda apuntat a l'anàlisi.
- El vídeo original ja s'havia esborrat (RF-16): s'ha provat amb els retalls i amb la còpia tapada. Es va triar el límit
  mirant aquests mateixos casos: cal comprovar-lo amb vídeos nous.

## 30. Convidats i revisió de seguretat (2026-12-24)

**Convidats.** Quatre navegadors nets alhora, cadascun amb la seva invitació i una càmera simulada, tots en aquest ordinador:
5 o 6 imatges per segon cadascun. Les adreces de càmeres, repàs i invitacions els responen 403, i en treure la invitació queden
fora. Falta provar-ho amb telèfons d'altres persones i des d'altres xarxes.

**Revisió.** L'ha feta Claude llegint el codi del servidor i provant els atacs contra una còpia. No substitueix la d'un expert.

| Què hi havia | Què podia passar | Ara |
|---|---|---|
| Una adreça com `/\\ordinador\carpeta` es buscava al disc abans de mirar si era d'aquí | A Windows, aquest ordinador s'hauria connectat a un altre i li hauria enviat la identificació de l'usuari, sense que ningú hagués entrat | Es mira el text abans de tocar el disc |
| El cos d'una petició es llegia sencer abans de mirar qui l'enviava | Qualsevol que arribés a l'ordinador podia omplir-ne la memòria | Màxim 1 MB. Les que reben fitxers miren abans qui és |
| Cinc errors amb un nom el tancaven per a tothom | Un convidat podia deixar fora el propietari | Es compten per aparell, amb un màxim de 50 per nom |
| Moltes entrades alhora s'esperaven unes a altres | L'aplicació s'aturava | N'esperen quatre; les altres han de tornar-ho a provar |
| Una imatge es podia enviar tan a poc a poc com es volgués | Un convidat podia ocupar el lloc dels altres | 15 segons |
| El navegador no tenia cap límit | Si mai s'hi colés codi d'altri, podria enviar dades a fora | Només pot carregar i enviar coses d'aquí mateix |

- Les pantalles s'han recorregut amb els límits nous i no se'n bloqueja res.
- **Paquets:** cap avís als de la web. Als de Python, n'hi ha de `pip` i `setuptools`, que només es fan servir per instal·lar
  coses, i un de `pillow` en una part que no fem servir i que encara no té arranjament.
- **Repositori públic:** s'hi han buscat contrasenyes, claus i adreces privades, a tot l'historial, i no n'hi ha.
- **Queda igual:** qui entra amb usuari i contrasenya ho pot fer tot, no hi ha graus. I la base de dades guarda sense xifrar la contrasenya
  de les càmeres connectades: qui pugui obrir els fitxers d'aquest ordinador la pot llegir.

## 31. La llista del delta del Llobregat (2026-12-24)

Treta de GBIF amb el mateix programa que la de l'Ebre: `scripts/llista_especies.py --zona llobregat`. La zona va de Castelldefels
al port de Barcelona i deixa fora el Garraf, Collserola i Montjuïc. És una proposta, per confirmar. Des de
l'apartat 32, cada càmera pot triar aquesta llista.

| | Ebre | Llobregat |
|---|---|---|
| Ocells | 454 | 408, dels quals 366 també són a l'Ebre |
| Ocells habituals (10 observacions o més des del 2016) | 300 | 278 |
| Altres animals | 583 | 397 |

- **La primera llista era dolenta.** Sortien 603 ocells: un atles europeu en posa 494 en un sol punt de la zona, sense data. Ara
  cal que cada ocell tingui alguna observació amb data, i en cauen 195. A la de l'Ebre n'hi ha 33 que tampoc no la passarien;
  no s'ha tocat, perquè totes les mesures estan fetes amb ella.
- **Habituals al Llobregat i no a l'Ebre (22):** cornella emmantellada, mallerenga petita, picots garsers gros i petit o corb marí
  pigmeu, entre altres. Amb la llista de l'Ebre, una càmera d'allà avisaria per ocells normals.
- **Al revés:** la terrerola rogenca té 1076 observacions recents a l'Ebre i cap al Llobregat. Allà seria notícia.
- **Tres invasores ja hi són comunes:** bec de corall senegalès (4050 observacions recents), cotorreta de pit gris (2840) i
  cotorra de Kramer (1248). Les invasores avisen sempre: allà avisarien cada dia. Cal decidir què se'n fa.
- Tenen nom en català tots els ocells menys 5, i 187 dels altres 397 animals. Els noms són de Wikidata, per revisar.

## 32. Cada càmera, al seu delta (2026-12-24)

Ara els noms que es poden proposar són els dels dos llocs: 611 ocells en comptes de 575, i 1.419 animals en comptes de 1.261. Calia
comprovar que tenir més noms no empitjorés l'Ebre. Amb les mateixes fotos, senceres:

| Fotos | Només noms de l'Ebre | Dels dos llocs |
|---|---|---|
| Ocells del Delta (263) | 234 encerts | 234 |
| Ocells invasors (138) | 127 | 127 |
| Altres animals (160) | 134 | 134 |

- De les fotos d'ocells del Delta només en canvia una, que ja s'equivocava. Els errors amb un 60 % o més de seguretat passen de 8 a 9.
- El so tampoc no canvia: 59 de 67 gravacions i 47 de 57, com als apartats 20 i 22.
- **Comprovat a l'aplicació,** amb una càmera simulada: la cotorreta de pit gris surt com a vigilada si no es tria cap càmera, que
  vol dir l'Ebre, i com a «Habitual, no avisa» amb una del Llobregat.
- **Falta** provar-ho amb imatges fetes allà: les fotos són les que ja teníem.

## 33. D'on és cada espècie i com viu (2026-12-24)

`dades/classificacio.csv` la fa `scripts/classifica_fauna.py`, que llegeix les taules d'aquests documents:

| Què diu | D'on surt | Quantes |
|---|---|---|
| Autòctona o introduïda | Catàleg de la biodiversitat de Catalunya, Institució Catalana d'Història Natural, 2019 a 2026 | 1.019 |
| Invasora | El catàleg espanyol d'exòtiques invasores, que ja teníem, i les que el català en diu | 267 |
| Quan hi és | D. Bigas i A. Curcó, Llista Patró dels ocells del delta de l'Ebre, 2015, Parc Natural | 353 ocells |
| Gregària, en parella o solitària, i com cria | L. Storchová i D. Hořák, 2018 (CC0) | 318 i 359 ocells |

De les 1.417 espècies, 111 no surten a cap document i queden «sense classificar». Comprovacions amb altres fonts:

- **Quan hi són, contra les observacions de GBIF.** Les que diu estivals tenen l'1 % de la seva presència entre desembre i febrer; les
  hivernants, el 49 %. Cap estival no té gaires observacions a l'hivern.
- **Peixos, contra l'Atles dels peixos del delta de l'Ebre (2012).** Coincideixen els 15 introduïts que tenim i tots els autòctons
  menys dos (*Solea senegalensis* i *Gobio lozanoi*), que el catàleg més nou dona per vinguts de fora.
- **Contra la llista de vertebrats de Doñana (2025).** De les espècies comunes, en discrepen set: allà donen per autòctons la
  rata negra, el ratolí, la geneta, el cérvol, el dragó rosat i dos peixos.

Què cal saber:

- «Autòctona» vol dir que és de Catalunya, no només del Delta. I «introduïda» inclou les que hi van arribar fa segles, com el colom de
  ciutat o el ratolí.
- Un ocell té un sol grup, el principal: el flamenc hi és tot l'any encara que també n'hi vinguin a passar l'hivern.
- La cigonya hi surt com a hivernant perquè la llista és de 2015. Pot haver canviat.
- Els animals que no són ocells no tenen dades de quan hi són ni de si van en grup.
- Ho ha extret un programa: abans d'ensenyar-ho a ningú de fora, ho hauria de repassar una persona que hi entengui.

## 34. Les fitxes i el que s'afegeix des de l'aplicació (2026-12-25)

`dades/fitxes.csv` la fa `scripts/fa_fitxes.py`. De les 1.417 espècies, 1.284 tenen alguna cosa a la fitxa:

| Què diu | D'on surt | Quantes |
|---|---|---|
| Resum | Viquipèdia en català (CC BY-SA 4.0), escurçat | 946 |
| Com és, on viu, què menja, com cria | El mateix article, quan té aquests apartats | 584, 571, 277 i 279 |
| Llargada, pes i menjar | L. Storchová i D. Hořák, 2018 (CC0) | 363 ocells |
| Si està amenaçada al món | Wikidata (CC0) | 958 |
| Foto lliure, amb l'autor i la llicència | Wikimedia Commons, gairebé totes triades per Wikidata | 1.208 |

- **Les fotos.** Se'n van baixar les 1.213 (70 MB) i Claude les va mirar totes en petit, i les dubtoses en gran. Se n'han tret 18: un ou de
  camallarga, un crani de visó, caixes de museu amb etiquetes i les d'una altra espècie. Són a `dades/fotos_tretes.csv`, amb el motiu.
  Algunes de les que queden són dibuixos antics.
- De les 18, 14 ja en tenen una altra de Commons, triada mirant-les una per una; és a la columna `nova` del mateix fitxer. BioCLIP 2 hi posa
  la bona en primer lloc en 10, i en les altres quatre, totes de cargols, entre les sis primeres. De les altres
  quatre (tres cargols i un cranc) a Commons només hi ha caixes amb etiquetes, làmines o mapes, i la fitxa es queda sense foto.
- A Commons, el nom del fitxer no n'hi ha prou: una de les fotos de *Raphitoma cordieri* és d'un exemplar que ara es considera
  *Raphitoma bicolor* (WoRMS). S'ha triat l'altra.
- BioCLIP 2 hi veu l'espècie que toca en 909 de 1.213 (75 %), i entre les cinc primeres en 1.131 (93 %), de tots els animals alhora
  (`scripts/comprova_fitxes.py`). No és una mesura neta: n'hi ha de dibuixades, i el model en pot haver vist en entrenar-se.
- Una foto d'una espècie molt semblant a la bona hi pot haver quedat: això ho hauria de mirar una persona que hi entengui.
- De la llista del Delta s'han tret dues espècies extingides, la foca *Pliophoca etrusca* i el liró *Muscardinus vireti*. Totes dues venen
  d'un jaciment del Pliocè a prop de Campredó. GBIF no les marca com a fòssils: es reconeixen perquè són de The Paleobiology Database, i
  ara `scripts/llista_especies.py` no compta aquells registres. La llista feta de nou surt igual que la d'abans sense aquestes dues, i a la
  del Llobregat no n'hi ha cap.
- El text és d'una enciclopèdia que pot editar tothom, i l'ha retallat un programa. No l'ha repassat ningú.

El que s'afegeix des de l'aplicació (RF-36), provat amb els models de veritat i una imatge feta de quatre fotos:

- Un objecte nou, una mata d'herba buscada com a «tall grass», es va trobar al cap de pocs segons, amb un 46 %.
- Un ocell nou, *Himantopus mexicanus*, entra de seguida entre els que es poden proposar. El camallarga de la foto va continuar sortint
  bé, amb una mica menys de seguretat: del 97 % al 93 %. **Afegir espècies molt semblants fa dubtar més.**
- El que proposa un convidat no es busca ni avisa fins que s'accepta.
- **Falta** mesurar quants dels objectes i animals afegits es reconeixen: això només és un exemple de cada.

La col·lecció (RF-37), provada al navegador de l'ordinador amb els models de veritat i la mateixa imatge de quatre fotos: es toca el
camallarga, es desa amb la foto del seu tros i surt a la col·lecció. També es pot treure, i la foto s'esborra. També s'ha provat com a
convidat: desar, sortir, tornar a entrar amb l'enllaç, retrobar-la i esborrar-la tota. **Falta** provar-la amb un telèfon, al camp.

## 35. Espècies aquàtiques de fora, plantes i més objectes (2026-12-25)

**El recull** (RF-38) és a [invasores_aquatiques.md](invasores_aquatiques.md): 274 espècies, 89 amb observacions a GBIF al delta de
l'Ebre. Surt del catàleg espanyol, de la llista de la Unió Europea i del catàleg català (ICHN). L'únic que s'ha triat a mà és
quines són aquàtiques. 52 són d'un sol gènere de peixos, *Channa*, que el catàleg espanyol inclou sencer.

Ara es poden proposar 3.376 noms: 611 ocells, 1.115 altres animals i 1.650 plantes i algues.

**Afegir noms no ha empitjorat els d'abans**, amb les mateixes fotos (l'espècie que surt primera):

| Fotos | Abans | Ara |
|---|---|---|
| Ocells, 263 | 234 | 234 |
| Altres animals, 160 | 134 | 134 |

En els altres animals n'hi ha 121 que l'encerten amb prou seguretat, i eren 123. Amb set espècies de la llista europea quasi iguals a
d'altres de vigilades (*Gambusia affinis*, *Procambarus virginalis*...) baixaven de 134 a 128. Per això aquestes set no es
proposen: en sortiria la semblant, que també avisa.

**Fotos noves**: 259 d'iNaturalist, de 53 espècies aquàtiques, unes 5 de cada una. Pel camí de la prova en viu:

| | L'espècie que toca |
|---|---|
| Animals aquàtics, 125 fotos | 87 (70 %) |
| Plantes i algues, 134 fotos | 105 (78 %) |
| Mostra d'ocells, 88 | 85 |
| Mostra d'altres animals, 80 | 68 |

- **Fallen més**: silur (2 de 5), cloïssa japonesa (2 de 5), l'alga *Rugulopteryx okamurae* (2 de 5, la confon amb *Dictyota*) i
  *Ludwigia grandiflora* (1 de 5, la confon amb *L. hexapetala*, que també avisa). Amb 5 fotos per espècie, són només una pista.
- **Avisos falsos en aquestes fotos**: una *Cymodocea nodosa*, que és d'aquí, surt com a *Zostera japonica* amb un 95 %. La tortuga
  de rierol pot sortir com una altra *Mauremys*, amb un 70 %.
- Són fotos de prop, i moltes fora de l'aigua. No diuen res de com aniria amb un animal submergit en aigua tèrbola. Les plantes de terra
  no s'han mesurat.
- En una foto d'un sol animal o planta no es veu si n'hi ha més: la d'un jacint d'aigua que es va comptar com a error té també *Myriophyllum
  aquaticum*, una altra invasora, i és la que ocupa més lloc.

**Més objectes** (RF-39). El mode ràpid només coneix 80 noms, i era el que sortia si no es triava res. Ara cada imatge en busca una
part, en 13 torns, i la natura surt en 3. En quatre moments del vídeo de la terrassa del propietari, el mode ràpid no hi veia cap
objecte bo: deia televisor i teclat d'uns terrats. Amb els torns hi surten l'antena, l'arbre, la tanca, el test, la xemeneia i la bombona.

- A canvi, inventa noms. Amb el llindar del 35 % que hi havia, 59 en 40 fotos de natura, on gairebé no hi ha objectes. Amb el
  40 %, 29. Al 50 % en quedarien 5, però també es perdrien el test, l'arbre i la tanca. S'ha deixat el 40 %.
- Tornar a preguntar-ho tot junt una segona vegada només en treia un de cada deu: no s'ha fet.
- «Trencaclosques» i «piscina» eren els que més s'inventava. S'han tret. Se n'han afegit 76, de menjar, bany i neteja, i oci.
- Al navegador de l'ordinador, com a convidat, unes 4 imatges per segon. Una volta sencera són de 3 a 4 segons, més el que trigui la
  xarxa. **Falta** provar-ho amb un telèfon.

**Les fotos de les fitxes noves.** Se n'han baixat 1.457 més i Claude les ha mirat totes en petit, i les dubtoses en gran. Se n'han tret
16: set d'una altra espècie, com ara un card que deia ser *Echinops ritro*, i la resta paisatges, esquemes, fulls d'herbari on no
es veu l'alga i coses així. Són a `dades/fotos_tretes.csv`, amb el motiu. BioCLIP 2 hi posa l'espècie que
toca en primer lloc en 1.115 (77 %), i entre les cinc primeres en 1.346 (92 %). Bastants són làmines antigues. Una planta molt semblant a
la bona hi pot haver quedat: això ho hauria de mirar una persona que hi entengui.

Després se n'han baixat les 239 que faltaven, mirades igual: BioCLIP 2 posa l'espècie en primer lloc en 176 (74 %) i entre les cinc
primeres en 223 (93 %). De les 16 tretes, 14 ja tenen una altra foto. Les de *Polysiphonia setigera* i *Dasya rigidula* no s'han
trobat. A Commons també hi ha errors: unes fotos etiquetades *Echinops ritro* són d'un panical (*Eryngium*).

De la revisió n'han sortit 11 fotos més per treure, 7 de les noves i 4 d'abans: una *Stachys maritima* que és una altra *Stachys*, i 10
làmines antigues que ensenyen dues espècies o més. Totes menys *Acetabularia caliculus* ja tenen una altra foto. Ara hi ha 2.901
fotos en 3.000 fitxes.

## 36. Desar sols els animals descoberts (2026-12-27)

A la prova en viu, un nom s'ensenya com a segur a partir del 70 %. Per desar-lo sense preguntar cal més cura. Amb les fotos ja
mesurades (651 retalls d'ocells i 160 fotos d'altres animals que tenen nom):

| Seguretat | Noms que es desarien | Equivocats |
|---|---|---|
| 70 % | 599 | 36 |
| 80 % | 575 | 26 |
| 90 % | 534 | 18 |

S'ha triat el 80 %, i en dues imatges. Una part dels equivocats no ho són: en un estol barrejat, el retall pot ser d'un altre ocell que també hi
era, i la foto només diu una espècie. Que calguin dues imatges treu els errors d'un instant, però no els d'un ocell que sempre s'assembla a un
altre. Quant hi ajuda no s'ha mesurat: per això es pot treure amb un toc.

Provat al navegador de l'ordinador amb una càmera simulada, dues fotos i els models de veritat, com a usuari i com a convidat alhora: el bernat
pescaire i el flamenc es desen sols en menys de 4 segons amb la seva foto, el que es treu no torna, cadascú té la seva col·lecció i, desactivat, no es desa
res. **Falta** provar-ho amb un telèfon i animals de veritat.

## 37. El zoom, i com de petit pot ser un animal (2026-12-27)

En provar el zoom amb un ocell molt lluny, de 23 píxels, l'aplicació va dir «agró roig» amb un 89 % i el va desar sol. Era un bernat pescaire.
S'ha mesurat amb 385 fotos d'ocells: el més gran de cada una es retalla, es redueix i es torna a identificar entre tots els noms.

| Llarg de l'ocell | Fotos | Noms amb un 80 % o més | Equivocats |
|---|---|---|---|
| 16 píxels | 385 | 10 | 1 |
| 24 píxels | 384 | 83 | 8 (10 %) |
| 32 píxels | 382 | 151 | 7 (5 %) |
| 48 píxels | 379 | 242 | 9 (4 %) |
| 64 píxels | 369 | 270 | 7 (3 %) |
| 128 píxels | 306 | 253 | 5 (2 %) |
| 300 píxels | 149 | 132 | 1 (1 %) |

Amb més píxels s'encerta més i, sobretot, se sap el nom de molts més ocells. Per desar-lo sol en calen 48. No compta tampoc una caixa que
en té a dins una altra de la mateixa espècie: era tot el camp, amb el nom de l'ocell que hi havia al mig.

Provat al navegador de l'ordinador, amb una càmera simulada de 1.920 x 1.080 i els models de veritat:

- Un bernat pescaire que fa 35 píxels a la imatge normal surt com a dubtós. Amb zoom de 4, retallant, surt amb un 87 % i es desa.
- Amb un objectiu simulat, primer es mou l'objectiu i després es retalla. El llum no s'apaga. Amb dos dits s'amplia la càmera i no la pàgina.
- L'ocell de 23 píxels ja no es desa, i s'avisa que es veu massa petit.

**Falta** provar-ho amb un telèfon. Fins on arriba l'objectiu, i si el navegador el deixa moure, depèn de cada aparell.

De passada s'ha trobat un error: si dos aparells engegaven la prova en viu alhora just després d'obrir l'aplicació, el detector d'animals es
carregava dos cops i fallava fins que es reiniciava. Ara només es carrega un cop.

## 38. Trobar les aus d'entrada (2026-12-27)

La prova en viu busca aus si no es tria res més (RF-42). S'ha mirat si n'hi ha prou amb el detector ràpid, RF-DETR, amb 87 fotos reduïdes
perquè l'ocell més gran faci 60 o 120 píxels de llarg, dins d'una imatge de 1.280 x 720:

| Llarg | Detector | Surt algun ocell | Espècie bona | Alguna de dolenta | Temps |
|---|---|---|---|---|---|
| 60 | RF-DETR | 60 | 45 | 5 | 38 ms |
| 60 | RF-DETR i Grounding DINO | 82 | 70 | 8 | 199 ms |
| 120 | RF-DETR | 82 | 72 | 7 | 42 ms |
| 120 | RF-DETR i Grounding DINO | 86 | 76 | 8 | 207 ms |

Compta com a espècie la que surt amb un 70 % o més. Per a les aus es fan servir els dos a cada imatge: troba moltes més aus llunyanes, a
canvi d'algun nom equivocat més i de mirar unes 4 imatges per segon. Abans, buscant-ho tot, la natura només es buscava en 3 de cada 13.
Les fotos són de les que RF-DETR ja hi trobava un ocell a mida normal: amb d'altres, la diferència podria ser més gran.

Grounding DINO de vegades marca tot un camp amb el nom de l'ocell que hi ha a dins. Si a dins ja es veu millor, el camp no s'ensenya.
Provat al navegador de l'ordinador amb una càmera simulada i els models de veritat. **Falta** provar-ho amb un telèfon.

## 39. La mida i els hàbits de les aus (2026-12-28)

El pes surt de Storchová i Hořák (2018, CC0) i, si no hi és, d'EltonTraits 1.0 (Wilman i altres, 2014, CC0). Els hàbits, d'EltonTraits.
De les 377 aus vistes al Delta des del 2016, 369 tenen mida (abans, 327) i 368 se sap on mengen; de les 611 de totes les llistes, 563 i 580.
El medi de Storchová i Hořák no s'ha fet servir: és on crien, i del territ de tres dits només diu «tundra».

- **Els noms han canviat des del 2014.** Els que només han canviat de gènere s'han relacionat; una espècie que llavors era part d'una altra
  queda en blanc, com la tallareta *Curruca iberiae*. També queda en blanc el que la taula dedueix d'espècies semblants.
- **De nit.** La taula només hi posa òlibes, mussols i enganyapastors, i dona per diürns el martinet de nit i el torlit. S'han llegit els
  articles de la Viquipèdia que parlen de la nit i s'han corregit sis espècies. «Diürna» vol dir que no menja sobretot de nit: molts ànecs
  i limícoles també ho fan de nit.
- **Volant.** La taula mira l'alçada, i posava les orenetes i l'abellerol «entre la vegetació». Les famílies que cacen insectes al vol, el
  falcó pelegrí i la perdiu de mar s'han corregit (`CACEN_AL_VOL` a `scripts/classifica_fauna.py`).
- **La gallina no té mida**: el pes de la taula és el del gall salvatge de l'Àsia.
- Hi pot haver més errors d'aquesta mena: ho hauria de repassar una persona que hi entengui.

## 40. Zoom, qualitat i requadres fluids (2026-12-28)

**El zoom.** L'especificació diu que, si la pàgina no demana permís per moure l'objectiu quan obre la càmera, el navegador ha de fer veure que no
es pot moure. No es demanava, i això explicaria que en un telèfon només s'arribés a 4x, que és el que es fa retallant. Ara es demana.

**Els requadres.** A cada imatge de la càmera es busca, en una de 320 píxels, cap on ha anat cada tros marcat i cap on s'ha mogut tota la
imatge (`web/src/rastre.ts`). Quan arriba una resposta, que és d'una imatge d'abans, primer es porta fins a on és ara. Mesurat al Chrome de
l'ordinador amb els models de veritat i una càmera simulada de 1.920 x 1.080 que es mou, amb un ocell que també es mou. L'error és quant se
separa el requadre del seu lloc, la meitat de les vegades com a molt:

| Aparell | Imatges per segon | Reconegudes per segon | Error seguint-lo | Error com abans |
|---|---|---|---|---|
| Ordinador | 30 | 5,0 | 5 píxels | 97 píxels |
| Processador 4 cops més lent | 26 | 2,5 | 7 píxels | 166 píxels |

A la imatge simulada hi havia dos requadres, i quan canviaven d'ordre l'error mesurat puja a uns 60 píxels: és de la mesura. Moure deu
requadres costa entre 1 i 2 ms per imatge a l'ordinador.

**Per què no es reconeix a 24 per segon.** Amb els dos detectors i l'identificador, l'ordinador triga uns 200 ms per imatge, i amb dues alhora en
treu unes 5 per segon. A més, cada imatge ha de viatjar.

El propietari ho va provar el 2026-12-28 amb el seu Android: els requadres van fluids i, a certs zooms, el telèfon canvia d'objectiu, com fa la
seva aplicació de càmera. **Falta** mesurar-hi fins on arriba el zoom, si dona 4K i si s'escalfa, i provar-ho amb un iPhone.

## 41. Sexe, edat, plomatge i raça: la prova, abans de fer-la (2026-12-29)

Escrit abans de baixar cap foto i de tenir cap resultat (són a la secció 42). La llista és a `dades/fotos_plomatges.csv`, feta per
`scripts/llista_plomatges.py`: 1496 fotos lliures, amb l'autor i la llicència de cada una.

| Què | De quines aus | Fotos |
|---|---|---|
| Mascle o femella | ànec collverd, xibec, arpella, xoriguer comú, pardal comú, merla, bitxac comú, gall i gallina | 625 |
| Adult o jove | flamenc, gavià argentat, martinet de nit, polla d'aigua, fotja, cigne mut, estornell | 536 |
| Plomatge d'estiu o d'hivern | gavina vulgar, cabussó emplomallat, territ variant | 177 |
| Raça de gallina | Leghorn, Brahma, Sedosa, Marans, Orpington, Polonesa, Andalusa | 158 |

**Com es mesurarà.** El detector retalla l'au i BioCLIP 2 la converteix en números, com ara. Amb una part de les fotos, ja etiquetades, s'aprèn a
separar les dues opcions, i amb la resta es mira si encerta. Es repeteix cinc cops canviant quines són les de prova, i les fotos d'un mateix
autor sempre van juntes: si no, podria reconèixer l'animal o el lloc i no el plomatge.

**Quan es donarà per bo** (proposta, decidida abans de veure cap resultat): per a cada espècie, si del que diu n'encerta el 90 % o més i en diu
alguna cosa en la meitat de les fotos o més. A la resta, «no se sap».

**Què no podrà dir aquesta prova:**

- L'edat només és adult o jove. Si un ocell és vell no hi ha cap foto lliure que ho digui, i a simple vista gairebé mai no es veu.
- El plomatge d'estiu i d'hivern es dedueix del mes: s'han de repassar les fotos a ull.
- Del flamenc jove, el territ variant i la gallina andalusa hi ha poques fotos o de pocs autors: el resultat serà menys segur.
- De les races catalanes i de la mallorquina no n'hi ha prou a Wikimedia Commons (de la penedesenca, cinc).
- Les etiquetes són de qui va penjar la foto o de la comunitat, i n'hi pot haver de dolentes.

## 42. Sexe, edat, plomatge i raça: els resultats (2026-12-29)

*Després s'ha posat a la prova en viu i s'ha provat amb dos vídeos: secció 43.*

**El sexe, l'edat i el plomatge es veuen bé en gairebé totes les espècies provades. El xoriguer no arriba al llistó, i les races de gallina
tampoc.** És una prova amb fotos fixes: encara no hi ha res a l'aplicació.

S'han baixat 1494 de les 1496 fotos. En 1331 hi ha una au prou gran. Claude les ha mirades totes retallades, abans de mesurar res, i n'ha tret 75:
una altra espècie, l'altre sexe o l'altra edat, aus mortes, làmines, o fotos on no es veu què és. El motiu és a la columna `treta`. En queden 1256.

«Encert» és de les vegades que diu alguna cosa (seguretat del 80 % o més). «Respon» és en quantes fotos ho diu. «Au tapada» és l'encert, dient sempre
alguna cosa, amb l'ocell tapat de gris: amb dues opcions, prop del 50 % vol dir que el paisatge no ajuda.

| Què | Espècie | Fotos | Encert | Respon | Au tapada | Llistó |
|---|---|---|---|---|---|---|
| Sexe | Ànec collverd | 61 | 100 % | 95 % | 61 % | sí |
| Sexe | Xibec | 53 | 98 % | 92 % | 65 % | sí |
| Sexe | Arpella | 62 | 98 % | 65 % | 49 % | sí |
| Sexe | Xoriguer comú | 68 | 88 % | 43 % | 50 % | **no** |
| Sexe | Pardal comú | 74 | 95 % | 82 % | 50 % | sí |
| Sexe | Merla | 76 | 100 % | 82 % | 55 % | sí |
| Sexe | Bitxac comú | 71 | 98 % | 89 % | 49 % | sí |
| Sexe | Gall i gallina | 73 | 99 % | 61 % | 61 % | sí |
| Edat | Flamenc | 44 | 94 % | 76 % | 75 % | sí, amb només 15 joves |
| Edat | Gavià argentat | 72 | 99 % | 86 % | 59 % | sí |
| Edat | Martinet de nit | 70 | 100 % | 84 % | 62 % | sí |
| Edat | Polla d'aigua | 61 | 98 % | 83 % | **86 %** | en dubte |
| Edat | Fotja | 62 | 100 % | 95 % | 67 % | sí |
| Edat | Cigne mut | 65 | 95 % | 66 % | 66 % | sí |
| Edat | Estornell | 60 | 97 % | 83 % | 60 % | sí |
| Plomatge | Gavina vulgar | 71 | 100 % | 77 % | 57 % | sí |
| Plomatge | Cabussó emplomallat | 50 | 100 % | 80 % | 60 % | sí |
| Plomatge | Territ variant | 28 | 100 % | 98 % | 57 % | sí, amb molt poques fotos |
| Raça | Gallines, set races | 135 | 98 % | 7 % | 20 % | **no** |

- **La polla d'aigua no es dona per bona.** Les fotos d'adults són de gener i febrer, i les de joves, de maig a juliol: només amb el fons ja s'encerta
  el 86 %. Pot ser que miri l'ocell, però aquesta prova no ho demostra. Calen fotos d'adults a l'estiu.
- **Les races:** si ha de dir-ne sempre una, n'encerta el 58 %. Quan calla si no n'està segur, calla gairebé sempre.
- **Les fotos tretes no canvien el resultat:** amb les 1331, passen i no passen les mateixes espècies.
- **El 80 % de seguretat** no estava escrit a la secció 41. Amb el 70 % passen les mateixes. Amb el 90 %, l'arpella, el flamenc, el cigne, el cabussó
  i el gall i gallina responen en menys de la meitat de les fotos.
- **Amb l'au reduïda a uns 60 píxels**, les que passaven encara passen (s'ha provat fora del guió, amb dues repeticions).

**Què no se sap encara:**

- Només val per a aquestes 18 espècies. Per a cada una de nova calen fotos i la mateixa prova.
- La regla ja sap quina espècie és. Si el nom és equivocat, el sexe o l'edat no voldran dir res.
- No s'ha provat amb vídeo ni amb el telèfon, ni amb fotos del Delta en concret.
- Els plomatges a mig canviar (primavera i tardor) no s'han provat, i un mascle jove es pot assemblar molt a una femella.
- «Jove» barreja pollets i ocells ja crescuts, i no s'ha mesurat per separat.
- Són entre 28 i 76 fotos per espècie: els percentatges poden ballar uns quants punts.

Per repetir-ho: `python scripts/mesura_plomatges.py`, i amb `--tapades` per a la columna de l'au tapada.

## 43. El sexe, l'edat i el plomatge a la prova en viu (2026-12-29)

**Funciona amb dos vídeos reals, i a la pantalla no hi ha sortit cap etiqueta equivocada (RF-47).** S'ha provat a l'ordinador, amb el Chrome i els
vídeos fent de càmera. Falta provar-ho amb un telèfon.

Les regles són a `dades/plomatges.json`, i les fa `python scripts/mesura_plomatges.py --desa` amb totes les fotos. Són una suma per espècie sobre el
vector que ja es calculava per dir el nom: no fan anar més a poc a poc.

| Material que no ha servit per aprendre | Què diu |
|---|---|
| 28 fotos de cinc espècies | En 23 diu alguna cosa i en 5 calla. A ull, 22 són correctes; la del flamenc a l'ombra no es pot assegurar |
| Vídeo d'una arpella mascle, 33 imatges | «mascle» en 19, no ho sap en 14, «femella» en cap |
| Vídeo d'un gavià adult, 61 imatges | «adult» en 14, no ho sap en 46, «jove» en una, amb l'au tallada per la vora |

- **Una imatge sola no n'hi ha prou.** Per això el telèfon recorda què s'ha dit de cada au i només ho ensenya si ho han dit dues imatges i hi està
  d'acord el 80 %. Amb això el gavià surt com a «adult» des del segon o dos i ja no se'n va.
- **Un error que ja hi era.** A la foto d'una merla, unes fulles del costat també es deien «merla, 99 %»: Grounding DINO marcava les fulles, i el quadrat
  que se'n mira agafava l'ocell. Ara, si RF-DETR ja té aquella espècie dins del mateix quadrat, el repetit es treu. No es perd cap espècie, però si hi ha
  dues aus iguals molt juntes i RF-DETR només en veu una, ara en pot sortir una de sola.
- **Límits:** els de la secció 42. A més, a l'estiu els ànecs mascle muden i s'assemblen a les femelles, i les fotos de femella de collverd eren
  totes de gener a març.

## 44. Escoltar amb el telèfon, amb vent i soroll (2026-12-29)

**El vent molesta poc, i netejar el so abans de reconèixer-lo ho empitjora (RF-48).** El que ajuda és escoltar cada segon i sumar el que se sent. Els
sorolls d'aquesta prova són inventats, i falta provar-ho a fora amb un telèfon.

**Netejar el so** (`python scripts/mesura_soroll.py --cada 1`). De les 124 gravacions de les seccions 20 i 22, 109 trossos de 3 segons on l'animal se sent
amb un 50 % o més. S'hi barreja soroll tan fort com la gravació (+0 dB) o més. Quants se'n senten encara:

| Soroll | Sense tocar | Sense greus (200 Hz) | Sense greus (600 Hz) | Traient el soroll de fons |
|---|---|---|---|---|
| Cap | 109 | 107 | 102 | 99 |
| Cap, molt fluix (−40 dB) | 107 | 106 | 101 | 98 |
| Vent +10 dB | 101 | 98 | 96 | 93 |
| Vent +20 dB | 86 | 84 | 80 | 75 |
| Vent +20 dB, retallat | 82 | 80 | 79 | 71 |
| Fulles i trànsit de lluny, +0 dB | 61 | 56 | 48 | 52 |
| Fulles i trànsit de lluny, +10 dB | 19 | 18 | 17 | 7 |
| Aigua, +0 dB | 52 | 51 | 48 | 50 |
| Aigua, +10 dB | 23 | 21 | 15 | 12 |

- El model ja ha après a sentir amb soroll. Un so netejat li és més estrany que un so brut.
- El vent és molt greu i deixa lliures els aguts, on canten gairebé tots. L'aigua i les fulles els tapen de debò, i cap neteja d'aquestes no ho arregla.
- Escoltar-ho dos cops, net i brut, i quedar-se el millor només en guanya 15 de 1.526, i costa el doble.

**La cancel·lació de soroll del navegador.** Vint cants reals, amb el Chrome i un fitxer fent de micròfon. Quants se'n senten amb un 50 % o més:

| Soroll | Apagada | Engegada |
|---|---|---|
| Cap | 20 | 18 |
| Vent +10 dB | 16 | 14 |
| Fulles i trànsit, −3 dB | 13 | 11 |

Per això s'apaga. Un telèfon en pot tenir una altra que el navegador no deixi apagar.

**Quan s'ha de dir un nom** (`python scripts/mesura_soroll.py --regla --cada 3`). 42 gravacions de 15 segons. Quantes en diu bé i, després del +, quants
noms surten que sense soroll no hi eren:

| Soroll | Un tros de 0,5, cada 3 s | Un de 0,5, cada segon | Un de 0,5 o dos de 0,25 | Un de 0,25 |
|---|---|---|---|---|
| Cap | 38 | 39 | **39** | 40 |
| Vent +15 dB | 34 | 35 +2 | **39 +2** | 40 +4 |
| Fulles i trànsit +0 dB | 27 | 28 +1 | **28 +1** | 29 +7 |
| Aigua +0 dB | 22 | 27 +1 | **27 +2** | 28 +9 |

Amb soroll sol, sense cap animal, no surt cap nom.

**De punta a punta**, amb el Chrome, els models de debò i vint cants seguits de 3 segons, de 16 espècies:

- Sense soroll, a la pantalla surten les 16. Amb vent +10 dB, 15, i a la vegada amb la càmera engegada: falta la gavina vulgar.
- També surten quatre noms que la fitxa de la gravació no diu: merla, oca, griva i tallarol de casquet. Poden ser al fons: no s'ha comprovat.
- Cada petició triga uns 0,4 segons i en porta 5 de so (320 kB). El nom surt entre 2 i 6 segons després de sentir-se.

### Límits

- El vent, les fulles i l'aigua són inventats, i sempre iguals. Els de veritat canvien.
- Són gravacions fetes a prop. D'un animal lluny n'arriba menys so, i més ecos.
- La regla s'ha triat amb aquestes mateixes gravacions.
- No s'ha provat amb gent parlant a prop ni amb cap telèfon. El vent que toca el micròfon també pot fer sorolls que aquí no hi són.

## 45. Animals inventats, segons la llum i el zoom (2026-12-30)

El propietari veu que la prova en viu «moltes vegades s'inventa animals depenent iluminacio i zoom». S'ha mesurat amb
`python scripts/mesura_condicions.py`: 45 fotos d'ocells i 26 de plantes, triades a l'atzar, amb 10 condicions fetes a l'ordinador i 3 imatges
seguides de cada una, com si el telèfon s'aguantés amb la mà. En «zoom», l'ocell fa pocs píxels de veritat i la imatge està estirada, com amb el zoom digital.

| Condició | Abans, noms per imatge: bons / dolents | Ara, per ocell: segur i bé / segur i malament | Ara dubta, i és entre els tres / no hi és | No en diu res |
|---|---|---|---|---|
| Bona llum | 130 / 5 | 41 / 1 | 3 / 0 | 0 |
| Poca llum | 107 / 17 | 32 / 1 | 7 / 3 | 2 |
| Molt fosc | 48 / 18 | 12 / 0 | 9 / 10 | 14 |
| Contrallum | 113 / 12 | 33 / 1 | 8 / 2 | 1 |
| Massa llum | 107 / 12 | 33 / 1 | 5 / 2 | 4 |
| Boira | 123 / 8 | 37 / 0 | 6 / 1 | 1 |
| Mogut | 118 / 7 | 36 / 1 | 6 / 0 | 2 |
| Zoom, 64 píxels de veritat | 124 / 8 | 39 / 2 | 4 / 0 | 0 |
| Zoom, 32 píxels de veritat | 113 / 11 | 35 / 1 | 4 / 3 | 2 |
| Zoom, 20 píxels de veritat | 78 / 23 | 20 / 2 | 14 / 3 | 6 |
| **Totes** | **1.061 / 121** | **318 / 10** | **66 / 24** | **32** |

- Abans, un 10 % dels noms que sortien eren dolents. La majoria no eren dels segurs (39 de 1.007), sinó dels que deien «potser»: 82 de 175.
- Per això ara, quan dubta, no diu cap espècie i deixa triar. De 90 ocells dubtosos, en 66 (73 %) el bo és un dels tres que ofereix.
- Dels noms que s'afirmen, un 3 % són dolents. **La mitjana gairebé no canvia aquesta xifra**: el que treu són els noms que ballen. D'una polla d'aigua jove
  amb poca llum, la primera imatge en deia «polla d'aigua» amb un 91 %, i la segona, «cabusset».
- Els errors segurs que queden són entre espècies molt semblants: bernat pescaire i agró roig, gamba roja i gamba verda, martinet blanc i agró blanc.
- A les plantes, el detector hi va marcar un «ocell» en 8 de 260 escenes, i només en 3 en més d'una imatge. Ara el que surt en una imatge solta no s'ensenya.

**Al navegador**, amb un Chrome de la mida d'un telèfon i les respostes que els models havien donat per a la polla d'aigua: diu «Ocell per confirmar», i en
tocar-lo surten la polla d'aigua i el cabusset amb foto, mida i pes. Un ocell inventat que sortia un cop de cada deu no es va veure cap vegada en 60 mirades.
Si les respostes tarden més de 5 segons, també acaba sortint: la primera versió no ho feia.

### Límits

- La llum i el zoom són inventats, i les tres imatges surten de la mateixa foto: s'assemblen més entre elles que les d'un vídeo.
- Es volien mesurar 120 fotos i es va aturar a 71, perquè l'ordinador feia una altra feina. L'ordre era a l'atzar.
- No s'ha mesurat amb cap telèfon. Amb objectes de casa, a la secció 49.
- El nom segur triga 0,4 segons més a sortir.

## 46. El mapa, i 22 espècies en perill que no ho deien (2026-12-30)

**El dibuix.** `scripts/fa_mapa.py` converteix 2,7 MB d'OpenStreetMap en 12 kB: la costa, el riu, les llacunes grans i deu pobles.

**L'error.** En preparar quines espècies no s'han de mostrar amb el dia, no n'hi havia cap «en perill». Wikidata ha canviat el codi d'aquest estat i
`scripts/fa_fitxes.py` només coneixia l'antic. Eren 22 espècies, com l'ànec capblanc i l'aufrany, amb l'estat en blanc a la fitxa. S'han corregit i hi ha un test.

**Al navegador**, amb un Chrome, dues càmeres i dades inventades: posar un punt tocant el mapa i amb les fletxes, desar-ne només la zona o el lloc exacte,
canviar el període, obrir una fitxa i treure'l. Un ibis sagrat sense confirmar no hi surt i una cotorreta confirmada sí. Del morell cap-roig, vulnerable, no
en diu el dia. No sobra amplada a 390 ni a 320 píxels.

### Límits

- L'estat de conservació és el de tot el món. Una espècie pot constar com a «no amenaçada» i estar malament a Catalunya: amb aquesta protecció no n'hi ha prou
  per obrir el mapa a tothom.
- El que no se sap de quin dia és no surt al mapa.
- Si d'un punt exacte es passa a «Només la zona», el lloc d'abans pot quedar en còpies antigues de la base de dades.
- No s'ha provat amb cap telèfon ni amb cap càmera de veritat.

## 47. Com ha de recórrer el paisatge una càmera amb zoom (2026-12-30)

**És un càlcul, no una prova amb una càmera.** `python scripts/mesura_recorregut.py --tot` posa ocells del Delta, amb la llargada de la seva fitxa, en un camp
pla de 180 graus entre 10 i 600 metres. Arriben, s'hi estan una estona i se'n van. Cada resultat és la mitjana de 24 tardes de 3 hores.
La càmera és a 10 metres d'alt i té un zoom òptic de 25, a 1080p. El detector mira la imatge a trossos de 640 píxels i marca una caixa falsa per imatge.

| Manera de mirar | Mirades per volta | Una volta | Trobats | Amb el nom bo | Amb un nom dolent |
|---|---|---|---|---|---|
| Quieta, sense zoom | 1 | – | 0 % | 0 % | 0 % |
| Tot amb el màxim zoom | 2.475 | 106 min | 4 % | 2 % | 0,1 % |
| Zoom mitjà | 390 | 18 min | 4 % | 2 % | 0,1 % |
| Zoom mitjà, i s'acosta | 390 | 40 min | 3 % | 2 % | 0,1 % |
| Per franges | 140 | 6 min | 20 % | 12 % | 0,4 % |
| **Per franges, i s'acosta** | 140 | 10 min | 18 % | **12 %** | 0,3 % |

**La primera versió d'aquesta taula deia 20 %, i era massa optimista.** Suposava que un ocell de 24 píxels es troba la meitat de les vegades. Mesurat, és un
7 % mirant a trossos petits i un 4 % com ara (secció 48). Amb el detector tal com és ara, en sortiria un 7 %. L'ordre de les maneres de mirar no canvia.

- Per distància, l'última en sap el nom del 25 % fins a 100 metres, del 21 % de 100 a 200, del 15 % de 200 a 400 i del 7 % més enllà.
- Acostar-se no en fa sortir més en total: en guanya fins a 200 metres i en perd més lluny, perquè la volta s'allarga.
- Buscar ocells de 32, 40, 60 o 90 píxels no va millor que de 24 (11, 10, 8 i 7 %): se'n troben més a cada mirada, però la volta passa de 10 minuts a 32.

Canviant una cosa cada cop, per franges surt sempre millor que amb zoom mitjà, acostant-se en tots dos casos:

| Què canvia | Zoom mitjà | Per franges |
|---|---|---|
| Els ocells s'hi estan 2 minuts | menys de l'1 % | 4 % |
| S'hi estan 30 minuts | 5 % | 16 % |
| Des de 4 metres d'alt | 4 % | 15 % |
| Des de 20 metres d'alt | 2 % | 8 % |
| Càmera lenta (20 graus per segon, 3 segons per enfocar) | 1 % | 8 % |
| Cinc caixes falses a cada imatge | 2 % | 9 % |
| 150 ocells alhora | 2 % | 11 % |

### Límits

- La part que se'n troba surt d'ocells enganxats sobre un fons (secció 48), i la que rep nom, de fotos reduïdes (secció 37). No són ocells llunyans de veritat.
- Els temps de girar, fer zoom i enfocar són suposats. No hi ha canyís que els tapi, boira, tremolor ni calitja, ni ocells volant.
- Compta igual un ocell comú que un de rar, i no compta els ocells repetits.

## 48. Com de petit pot ser un ocell per trobar-lo (2026-12-30)

`python scripts/mesura_petits.py` retalla la silueta de 70 ocells, els redueix i els posa sobre canyís, arròs, balca i nenúfars, en imatges de 1.920 x 1.080.
Part que se'n troba, amb un llindar de 0,3:

| Detector | 24 px | 32 px | 40 px | 60 px | 90 px | 130 px | Temps |
|---|---|---|---|---|---|---|---|
| RF-DETR, com ara (trossos de 1.280) | 4 % | 7 % | 20 % | 37 % | 57 % | 84 % | 64 ms |
| RF-DETR, trossos de 640 | 7 % | 21 % | 50 % | 63 % | 83 % | 94 % | 110 ms |
| RF-DETR, trossos de 480 | 13 % | 37 % | 63 % | 67 % | 86 % | 94 % | 187 ms |
| Grounding DINO | 1 % | 7 % | 17 % | 51 % | 63 % | 89 % | 270 ms |

- **A trossos més petits se'n troben molts més**, perquè el detector redueix cada tros a 576 píxels. Per a una càmera que es para a mirar, el temps no importa.
- El preu són caixes falses: en la meitat de les imatges no n'hi ha cap, però en algunes n'hi ha moltes, i la mitjana puja d'1,7 a 11. No s'ha mirat en quins
  fons. Per això, el que es trobi així s'ha de confirmar acostant-s'hi.
- En un tros de planta enganxat igual, sense cap ocell, hi marca un ocell entre el 5 i el 7 % de les vegades. El 7 % de 24 píxels podria ser només això.
- Enganxant també el fons que envoltava l'ocell (`--requadre`), els resultats s'assemblen. Es va mirar amb les mides de 16 a 60 píxels.

### Límits

- El fons és una foto repetida com en un mirall, sovint amb canyes per tot arreu: és més difícil que un camp o l'aigua. A la secció 38, amb fotos reduïdes senceres,
  a 60 píxels en trobava més, 60 de 87.
- Només hi ha ocells que RF-DETR ja trobava a mida normal, i de les 21 espècies de les fotos de prova.

## 49. Animals inventats amb coses de casa (2026-12-30)

`python scripts/mesura_inventats.py` passa per la prova en viu 142 fotos de Commons d'interiors, roba, eines i estris, repassades a ull perquè no hi hagi cap animal.
De cada una fa 3 imatges seguides, amb bona llum i amb poca: 284 escenes. Es buscava tot, també els animals que RF-DETR no coneix.

| Què surt a la pantalla | Abans de la secció 45 | Amb la mitjana | Ara |
|---|---|---|---|
| El nom d'un animal | 63 escenes (22 %) | 3 (1 %) | 3 (1 %) |
| «Per confirmar» | – | 47 (17 %) | 24 (8 %) |

- Gairebé tot venia de Grounding DINO: marca «animal» en una cinta mètrica, uns auriculars o el mànec d'una porta. **Ara, si només l'ha trobat ell i no s'assembla
  a cap espècie en un 30 %, no s'ensenya.**
- Amb 80 fotos d'animals de veritat (`--animals`), la meitat ocells i la meitat granotes, peixos, crancs, musclos i altres, la regla en fa perdre 1 de 160 escenes. Posant el
  límit al 40 % se'n perdrien 7, i al 50 %, 11.
- Els tres noms inventats que queden són un plomall (ploma de mar), uns guants (tortuga llaüt) i unes alicates (peix espasa).

### Límits

- Són fotos fetes per algú altre, no el que veu el telèfon del propietari. Tres imatges de la mateixa foto s'assemblen més que les d'un vídeo.
- 21 fotos de 163 es van treure a ull: hi havia animals, dibuixos d'animals, blanc i negre o coses que no són d'una casa.
- La primera part es va calcular amb el processador i la resta amb la targeta gràfica: hi pot haver diferències molt petites.

## 50. El recorregut sencer, amb els models de veritat (2026-12-30)

`python scripts/mesura_guaita.py` dibuixa quatre paisatges amb files de canyís, arròs i nenúfars, i 40 ocells a cada un, retallats de fotos, entre 10 i 400 metres.
Una càmera simulada els recorre un cop, 90 graus, amb les ordres ONVIF de debò. Cada imatge la miren RF-DETR i BioCLIP 2, i s'acosta on dubta.

| De 160 ocells | Trossos de 640 (nou) | Trossos de 1.280 (la resta de l'aplicació) |
|---|---|---|
| Se n'adona | 60 (38 %) | 21 (13 %) |
| En diu el nom bo | **26 (16 %)** | 7 (4 %) |
| En diu un de dolent | 4 | 0 |
| Noms on no hi ha res | 1 | 0 |
| Acostaments, i quants a res | 85, 40 | 51, 35 |

- **Saltar-se les plantes estalvia molt de temps.** De 635 caixes on no hi havia cap ocell, en 529 BioCLIP 2 diu que és una planta, i no s'hi acosta. No va deixar
  de mirar cap ocell per això.
- Els 4 noms dolents són tres bernats pescaires dits «agró roig» i un martinet de nit dit «bitó»: els mateixos parells que ja es confonien. El nom on no hi ha res és una mostela.
- La meitat dels que troba queden sense nom, també de prop: han d'anar a Repàs, i encara no es fa.

### Límits

- El paisatge és un dibuix a tires, i els ocells, retalls que no sempre són nets. Serveix per comparar i per provar el circuit, no per saber quants en trobarà una càmera.
- Els ocells no es mouen ni els tapa res. No hi ha vent, boira ni tremolor. Un mateix retall pot sortir més d'un cop, i un error amb ell també.
- 160 ocells són pocs: les xifres petites poden canviar força. Fins a 100 metres només n'hi havia 16.

## 51. Del vídeo de la càmera a l'observació desada (2026-12-30)

`python scripts/mesura_patrulla.py` fa tot el camí amb els models de veritat: la càmera simulada es mou, envia el vídeo per RTSP amb un segon de retard, i el que troba es
desa a una base de dades de prova. Un paisatge de la secció 50, més estret (24 graus), amb 25 ocells quiets, i dues voltes: 102 segons i 44 imatges.

| | |
|---|---|
| Imatges agafades del lloc bo | 44 de 44 |
| Imatges d'un altre lloc, si s'agafessin de seguida que la càmera diu que ja hi és | 43 de 44 |
| Observacions desades en dues voltes | 11: 4 amb nom, tots bons, i 7 a Repàs |
| Ocells que ha donat per acabats, comptant-hi les repeticions | 24 |
| Ocells desats dos cops | 1: primer com a dubte, i després amb el nom segur |
| Desat on no hi havia cap ocell | 1, a Repàs |

- **El retard del vídeo no es pot passar per alt.** La càmera diu que ja és quieta i el vídeo encara ensenya el lloc d'abans: l'ocell quedaria apuntat on no era. Per això es
  mira el vídeo mateix: ha d'haver canviat, i després ha d'estar 0,4 segons quiet.
- Dels 7 de Repàs, dos porten proposat el nom bo. Els altres proposen noms amb molt poca seguretat, algun d'un 4 %: són per mirar la foto, no per refiar-se del nom.

### Límits

- És una sola prova, amb 25 ocells i un sol retard. No s'hi ha comptat el segon que cal per enfocar, que taparia una part del retard.
- Els ocells no es mouen. Un de real que faci uns metres entre volta i volta es pot tornar a desar, i dos de la mateixa espècie junts compten com un.
- Un dubte que no es mou, com una pedra, tornava a Repàs cada hora. Arreglat el mateix dia, i provat amb models falsos: no hi torna mentre espera resposta, ni en 24 hores si una
  persona ha dit que no és cap animal. Un ocell dubtós que s'hi posi en aquelles 24 hores tampoc no hi sortirà; un de clar, sí.
- Si abans que el vídeo ensenyi el moviment hi passa una cosa grossa per davant, es podria agafar una imatge del lloc d'abans.

## 52. Quantes dades gasta la prova en viu (2026-12-30)

`scripts/mesura_dades.py` passa 63 fotos de 21 espècies d'ocells pels models de veritat, comprimides de sis maneres i en tres mides, per fer veure que
l'ocell és més lluny. Es compta quantes surten amb el nom bo i amb un 70 % de seguretat o més.

| Com s'envia | Foto de 1.024 píxels | De 500 | De 250 | En total, de 189 | Pes de la de 1.024 |
|---|---|---|---|---|---|
| JPEG al 80 %, com fins ara | 53 | 48 | 34 | 135 | 107 kB |
| JPEG al 60 % | 52 | 44 | 26 | 122 | 70 kB |
| JPEG al 40 % | 45 | 42 | 23 | 110 | 53 kB |
| **WebP al 80 %** | 53 | 48 | 35 | 136 | 73 kB |
| WebP al 60 % | 49 | 48 | 33 | 130 | 49 kB |
| WebP al 40 % | 51 | 43 | 25 | 119 | 38 kB |

- Comprimir més fa perdre sobretot els ocells petits, que són els de la reserva. El WebP al 80 % encerta igual i pesa un 30 % menys: és el que fa servir
  l'estalvi. L'iPhone no en sap fer, i continua amb JPEG.
- El que més estalvia és mirar una imatge per segon i no unes 5: d'uns 1,9 GB cada hora a uns 0,3. És un càlcul amb aquests pesos, no una mesura amb un telèfon.
- El so va sense comprimir: 320 kB cada 3 segons, uns 0,4 GB cada hora.

### Límits

- Són fotos de prop reduïdes, no ocells llunyans de veritat, i n'hi ha 3 de cada espècie: diferències de dos o tres noms no volen dir res.
- L'estalvi, els talls i les fotos que no s'envien s'han provat al navegador de l'ordinador, amb una càmera i models falsos. Amb un telèfon i dades mòbils, no.

## 53. La foto dins de la prova en viu (2026-12-30)

Provat amb un Chrome sense pantalla i models falsos. La càmera era un vídeo de 1.280 × 720 a uns 27 per segon, amb una figura que es mou i que només surt nítida en
una de cada cinc imatges.

- De 12 ràfegues, 11 tenien alguna imatge nítida, i a les 11 l'ha triada. A l'altra, totes cinc eren mogudes. S'ha comprovat amb una mesura a part. La foto surt a la pantalla entre 0,4 i 0,6 segons després de tocar el botó.
- Mentre la foto és oberta no s'envia cap imatge en viu, i en tancar-la torna a començar. Amb zoom, la foto és el tros que es veu.
- Sense xarxa, les fotos es queden a la pantalla i es poden tornar a enviar o desar.

### Límits

- No s'ha provat amb cap telèfon. Amb 4K pot trigar més, i amb poca llum totes cinc poden sortir mogudes.
- La figura és dibuixada. No s'ha mesurat si, amb aus de veritat, la més nítida encerta més el nom.

## 54. La càmera, com la d'un telèfon (2026-12-31)

Provat amb un Chrome sense pantalla, tocs simulats, models falsos i vídeos com a càmera, drets i de costat.

- Tot hi cap, sense desplaçar la pantalla, a 390 × 750, 320 × 560 i, girat, 780 × 340. Els botons fan 44 píxels o més.
- Funcionen els salts de zoom, arrossegar-lo, la foto, tornar a obrir l'última, tocar un nom, girar el telèfon, sortir de la pantalla completa sense que s'aturi la càmera, i aturar-la.
- El llum, els tres objectius i el zoom de fins a 20 s'han provat simulant que la càmera en té. Si falta el permís, la pantalla completa es tanca i es veu l'avís.

### Límits

- No s'ha provat amb cap telèfon. La tecla d'enrere de l'Android s'ha provat amb la tecla Esc de l'ordinador, que fa el mateix segons el navegador.

## 55. Les pantalles, provades soles (2026-12-31)

`npm run pantalles --prefix web` engega l'aplicació amb dades a part i models falsos, obre un Chrome sense finestra i en fa vuit recorreguts: entrar, 14
pantalles a tres mides, analitzar una foto i repassar-la, afegir i esborrar una càmera, la prova en viu, la prova en viu sense permís, i un convidat.
Toca els botons amb el ratolí i no accepta un botó tapat. Triga mig minut.

**Detecten errors.** En una còpia del projecte s'han posat vuit errors a posta, un per recorregut, i han fallat tots vuit. Per exemple: la càmera es
quedava encesa en aturar-la, o una resposta de Repàs que no s'havia desat no ho deia.

**El que han trobat de veritat:**

- A «La meva col·lecció», en un telèfon de 320 píxels d'ample, un desplegable feia sortir la pàgina de la pantalla. Arreglat.
- Si un telèfon tallava la connexió a mitja imatge, el servidor ho tractava com una avaria i n'escrivia l'error sencer. No es perdia res. Arreglat.
- En obrir l'aplicació es baixen 1,2 MB de noms d'espècies sense comprimir, i el servidor triga 0,3 segons a preparar-los. Arreglat: apartat 56.
- Un convidat amb la invitació caducada que torna a obrir l'aplicació troba l'entrada amb usuari i contrasenya, sense cap explicació. Arreglat: apartat 56.

### Límits

- És el Chrome d'ordinador fent de telèfon: ni un telèfon de veritat, ni un iPhone. La càmera és un dibuix.
- Els models són falsos: no diu res de si els noms són bons.
- No comprova si una pantalla és lletja, ni els recorreguts que no hi són: dibuixar zones, el mapa, el so, els avisos al telèfon i la càmera que es mou.

## 56. Obrir l'aplicació amb poques dades, i la invitació caducada (2026-12-31)

El que es baixa en obrir la prova en viu, sense les lletres ni les icones, en KB:

| | Abans | Ara |
|---|---|---|
| Noms de les espècies | 1.201 | 100 |
| Codi i estils | 601 | 186 |
| **El primer cop** | **1.802** | **286** |
| Noms de les espècies, els altres cops | 1.201 | 0, si no han canviat |

Els noms i el codi s'envien comprimits. El navegador pregunta cada cop si els noms han canviat, i el servidor només els torna a enviar si és que sí. Els
fitxers de codi porten una marca al nom i no es tornen a demanar. Preparar els noms triga 0,1 segons el primer cop i després ja estan fets; abans,
0,3 cada cop. Les proves de pantalles comproven que el segon cop es baixen menys de 20 KB en total.

**La invitació caducada.** El navegador recorda que l'últim que hi va entrar era un convidat. Si torna a obrir l'aplicació, se li diu que ha d'obrir
l'enllaç de la invitació o demanar-ne un de nou, i no se li demana una contrasenya. Hi ha un botó per a qui sí que en té.

**Proves que fallaven segons com anava l'ordinador.** En passar-ho tot alhora en van fallar dues que soles passaven. Una tocava un botó mentre la
finestra encara creixia; l'altra, de càmeres en directe, es quedava sense temps perquè el navegador ocupava l'ordinador. Ara la primera s'espera, i
les pantalles van després de les càmeres.

### Límits

- Són els KB que envia el servidor, mesurats a l'ordinador. No s'ha provat amb dades mòbils de veritat.
- Les imatges de la prova en viu són a part, i gasten molt més: apartat 52.
- Els convidats que hi van entrar abans d'avui no ho tenen apuntat fins que tornin a obrir l'aplicació amb la invitació encara bona.

## 57. Comptar quants n'hi ha alhora (2026-12-31)

**La pregunta:** es pot dir «n'hi ha quatre» i que sigui veritat? S'han comptat a ull els ocells de 84 fotos **abans** de passar-hi el sistema
(`dades/recompte_grups.csv`), i s'hi han afegit les 15 imatges de vídeo de l'apartat 12. Ho repeteix `scripts/mesura_grups.py`.

Ocells trobats, de qualsevol espècie, comptant només els que el detector veu amb un 40 % de seguretat o més:

| Ocells a la imatge | Imatges | N'hi ha | En troba | Exacte | Falla de més d'un | En diu de més |
|---|---|---|---|---|---|---|
| 1 | 8 | 8 | 9 | 7 | 0 | 1 |
| 2 o 3 | 48 | 116 | 117 | 47 | 0 | 1 |
| 4 a 6 | 18 | 88 | 83 | 10 | 1 | 2 |
| 7 a 11 | 13 | 109 | 105 | 9 | 0 | 0 |
| 12 a 20 | 5 | 82 | 58 | 0 | 5 | 0 |
| 21 o més | 7 | 274 | 80 | 0 | 7 | 0 |

- **Fins a una desena, el número és bo**: en 86 de les 87 imatges falla d'un com a molt. A partir de dotze es queda curt sempre.
- **Per comptar cal ser més exigent que per mirar.** Amb el 30 % de seguretat amb què l'aplicació mira els ocells, en diu de més en 13 imatges; amb el 40 %, en 4.
- **Trossos més petits no ho arreglen**: en els grups grans en troben una mica més, però continuen lluny. No val la pena, perquè triguen més.
- D'uns 80 periquitos molt junts no en troba cap.

**El número que surt a la pantalla** és el dels que són de la mateixa espècie, i només els que el model té prou clars. En les 69 fotos amb una sola espècie:

| Ocells a la foto | Fotos | N'hi ha | En diu | Exacte | En diu de més |
|---|---|---|---|---|---|
| 1 a 3 | 46 | 110 | 99 | 38 | 0 |
| 4 a 11 | 19 | 121 | 101 | 10 | 0 |
| 12 o més | 4 | 168 | 26 | 0 | 0 |

En cap no en diu de més. Per això l'aplicació diu **«com a mínim»**, i no un número exacte.

**En un vídeo** es compta a cada fotograma i es queda el màxim que s'aguanta un segon, perquè un sol fotograma pot tenir una caixa de més.
Seguint tots els ocells, sense mirar-ne l'espècie:

| Tros de vídeo | N'hi ha | En diu |
|---|---|---|
| Platja, 5 segons | 7 | 7 |
| Arpella, 4 segons | 1 | 1 |
| Gavià, 6 segons | 1, menjant-se un ocell mort | 2 |
| Cigonyes, 6 segons | 12 de senceres, al segon 3,8 | 12 |

### Límits

- El recompte l'ha fet Claude, no una persona, i en els grups grans és aproximat.
- Són fotos de prop, i de sobretot una espècie, l'ibis sagrat. Dels grups grans n'hi ha poques.
- Les 15 fotos amb espècies barrejades s'han marcat després de veure els resultats, i no són a la segona taula.
- Les cigonyes s'han tornat a comptar en aquell moment després de veure el resultat, perquè el recompte d'abans era d'un altre.
- Un ocell mort, un reflex o una figura compten com un ocell.
- Dels vídeos només se n'han mirat uns segons, i són els mateixos amb què s'havia ajustat el seguiment.
- Si el grup passa per davant de la càmera sense cabre-hi sencer, només es compta el que es veu alhora.

## 58. Les fotos amb tot el detall de la càmera del telèfon (2027-01-01)

**La pregunta:** el propietari va fer dues fotos del mateix lloc amb zoom ×5, una amb la nostra prova en viu i una amb l'aplicació de càmera del seu telèfon.
A la bona s'hi compten a ull set gavines: cinc a l'aigua, una a la vora i una dalt del tobogan. La segona es veu molt millor. Ho aprofita, l'aplicació?

**No ho feia.** Totes les fotos s'encongien a 1.920 píxels i es miraven senceres, i el detector les torna a encongir a 576. Una gavina de 50 píxels en feia
uns 15. Amb la funció de la prova en viu (`viu.mira`), abans i després de RF-56:

| Foto | Abans | Ara |
|---|---|---|
| Feta amb la prova en viu, 1.080 × 1.920 | 0 gavines | 0 gavines |
| Feta amb l'aplicació del telèfon, 1.659 × 2.212 | 1 de 7 | 6 de 7 |

- **Tan important és mirar-la a trossos com que la foto sigui bona.** La bona, mirada com abans, gairebé no servia.
- La que falta és la del tobogan, blanca sobre blau clar. De les sis, dues tenen un nom prou segur per dir-lo (més del 70 %): gavià argentat. Una tercera surt com a *Larus delawarensis*, una gavina americana, amb un
  87 %: segurament està malament. De les altres tres, cap nom segur. L'espècie no l'ha confirmat ningú.
- Una gavina surt dues vegades, perquè els dos detectors en fan caixes massa diferents.
- També surten com a ocells dues plantes amb test. Els noms no són segurs. Una ja hi sortia abans.

**Un navegador no pot donar la mateixa foto.** `takePhoto` demana a la càmera una foto de més píxels amb el zoom que hi ha, segons el codi del Chromium, però no
fa servir el processament de l'aplicació del fabricant. Per això el botó del visor obre l'aplicació del telèfon.

### Límits

- **Són dues fotos**, d'un sol lloc, i han arribat per un xat que potser les ha encongit. No es pot dir quant hi ajuda en general.
- Mesurat amb el processador i només amb noms d'ocells. Amb tots els noms, com a l'aplicació, no s'ha mirat.
- No s'ha mesurat quant triga amb una foto de 4.096 píxels, que són tretze mirades i no una.
- El botó s'ha provat en un navegador d'ordinador, posant-hi una foto com si vingués de la càmera. **Amb un telèfon de veritat, no.** Si al telèfon li falta memòria, l'Android
  pot tancar la pàgina mentre la càmera és oberta, i la foto es perdria.

## 59. El seguiment, amb vídeos que no ha vist mai (2027-01-01)

**La pregunta:** la secció 14 va arreglar el seguiment i el va mesurar amb els mateixos cinc vídeos. Amb vídeos nous, aguanta?

Tretze vídeos lliures de Wikimedia Commons (`dades/videos_reals.csv`), triats per espècie i situació: flamencs, becplaners, capons reials, cames llargues, ardeids,
gavines. Claude en va comptar els ocells a ull **abans** de passar-hi el sistema (`dades/recompte_seguiment.csv`): nou es poden comptar i quatre no. No s'ha ajustat res.

**Quants números dona** (`python scripts/mesura_seguiment.py`, sense mirar l'espècie):

| Vídeo | Quant es mou la imatge | Ocells | Números | De mig segon o més |
|---|---|---|---|---|
| Becplaners pescant | 2,4 % | 5 | 6 | **5** |
| Esplugabous | 0,3 % | 5 | 6 | 6 |
| Flamencs | 5,1 % | 3 | 5 | 4 |
| Gavines a la vora | 0,6 % | 7 o 8 | 12 | 11 |
| Becplaners que volen | 5,8 % | 7 o 8 | 21 | 11 |
| Martinet blanc | 3,8 % | 2 | 17 | 11 |
| Fredeluga | 6,8 % | 1 | 21 | 9 |
| Capons reials, tres plans tallats | 0,9 % | 12 a 14 | 43 | 29 |
| Cames llargues | 3,8 % | 2 | 122 | 49 |

«Quant es mou» és el desplaçament típic de la imatge en mig segon, en tant per cent de la seva amplada.

**Dels quatre primers en surt un número raonable. Dels altres, molts més que ocells.** Que la càmera es mogui no ho explica sol: els flamencs també es filmen en moviment i surten
bé. Mirant les caixes dibuixades de tres vídeos (cames llargues, fredeluga i becplaners que volen), es veuen tres causes:

- **Els reflexos.** Un ocell damunt d'aigua quieta surt dues vegades: ell i el seu reflex. De vegades s'intercanvien el número.
- **Taques de fang, brosses i insectes.** Cada un és una caixa fluixa, i quan la càmera es mou en rep un número nou cada vegada. Són la majoria dels 122 de les cames llargues.
- **La càmera que persegueix un ocell de pressa.** El seguidor espera que sigui a prop d'on era, i tot el paisatge s'ha mogut.

**Què en veu qui fa servir l'aplicació.** Els cinc més difícils, amb el sistema sencer (`scripts/revisa_video.py`, mes de maig):

| Vídeo | Espècie | Avisos falsos | Números que van a Repàs | «Com a mínim N alhora» | N'hi ha |
|---|---|---|---|---|---|
| Capons reials | bé | 0 | 21 | 7 | 7 |
| Gavines a la vora | gavina vulgar, sense confirmar | 0 | 2 | 7 | 7 |
| Cames llargues | bé | 0 | 116 | 2 | 2 |
| Fredeluga | bé | 0 | 16 | 1 | 1 |
| Martinet blanc | bé, i l'ànec també | 0 | 12 | **2** | **1** |

- **El nom i els avisos aguanten.** Als reflexos i a les taques gairebé mai els dona un nom segur: no avisen ni es compten.
- **El que falla és la feina que dona.** Un vídeo de 45 segons amb dos ocells deixa 116 números dubtosos, 73 dels quals s'han vist menys de mig segon. Repàs els agrupa (RF-22),
  però són soroll.
- **«Com a mínim» no és sempre cert.** El reflex del martinet va rebre un nom prou segur (63 %), i en diu dos quan n'hi ha un. La secció 57 no ho va trobar perquè eren fotos sense reflexos clars.

**El que se'n treu:**

- Els noms i els avisos no depenen del nombre de números, i han aguantat. El nombre de números no es pot fer servir per dir quants ocells han passat.
- Una càmera que gira s'ha de mirar quan s'atura, com ja fa el recorregut (RF-51).
- El primer arranjament hauria de ser treure els reflexos: una caixa just a sota d'una altra, igual d'ampla, més fluixa i que es mou a la vegada. En una llacuna n'hi haurà cada dia.
- El segon, no portar a Repàs el que s'ha vist un instant i no s'assembla a res. Cal comprovar que no es perd cap ocell de veritat.
- Com que aquests vídeos han servit per trobar els errors, per donar per bo l'arranjament en caldran uns altres.

### Límits

- Ha comptat a ull una sola persona, que és Claude. Falta que ho repassi algú.
- L'espècie es dona per bona pel nom del fitxer a Commons. El de les gavines no la diu.
- Són nou vídeos curts, de persones que filmen amb la càmera a la mà. Una càmera fixa del Delta no s'ha provat.
- Els altres quatre comptables no s'han passat amb el sistema sencer.

## 60. Molts telèfons alhora (2027-01-01)

**La pregunta:** quanta gent pot fer servir la prova en viu alhora, amb l'ordinador d'ara (una targeta de 12 GB), i què es trenca primer.

`scripts/prova_estres.py` engega un servidor a part, amb els models de veritat i dades d'usar i llençar, i telèfons simulats que demanen com la pantalla: dues imatges en
camí per usuari i una per convidat, buscant aus. Deu segons cada cas. L'aplicació del propietari era oberta, sense ningú mirant-hi.

**El sostre són unes 3 imatges per segon en total**, i es reparteixen. Amb un sol telèfon en surten gairebé 4.

| Telèfons | Cadascú rep una resposta cada | Quant triga |
|---|---|---|
| 1 | menys de mig segon | 0,5 s |
| 4 | 1 segon | 2 s |
| 8 | 2 o 3 segons | 4 s |
| 24 | 7 o 11 segons | 11 s |
| 8 convidats | 2 o 3 segons | 2 s |

- **Fins a uns 8 alhora es pot fer servir.** Els requadres continuen movent-se, perquè els mou el telèfon (RF-46), però el nom triga. Amb 24, no val la pena.
- **Ningú rep la resposta d'un altre:** de centenars d'imatges de 24 espècies, totes han tornat el mateix que d'una en una.

**Què fallava, i com ha quedat (RF-57).** La mateixa prova abans i després de fer-los esperar per torns:

| | Abans | Ara |
|---|---|---|
| 8 convidats: qui menys en rep | **cap resposta** en tota la prova, i 20 peticions rebutjades | una cada 3 segons, cap rebutjada |
| 24 telèfons: obrir una altra pantalla | 1,5 s, i fins a 3,4 | 0,01 s, i fins a 0,2 |
| 24 telèfons: memòria de la targeta | 11,9 GB de 12,2 | 9,7 GB |
| 24 telèfons: imatges per segon | 3,2 | 3,3 |

- Abans, cada imatge que s'esperava ocupava un fil del servidor. Amb 48 imatges esperant no en quedava cap per a la resta.
- **No va més de pressa:** reparteix millor.

**On se'n va el temps.** D'una imatge de 1.280 píxels que en triga 340 mil·lèsimes, 210 són de Grounding DINO, que troba els animals que el ràpid no veu. RF-DETR en gasta 40 i
BioCLIP, 50. Per aguantar més gent, el primer a mirar és si cal passar Grounding DINO a totes les imatges o n'hi ha prou amb una de cada dues. S'ha de mesurar què s'hi perd.

**Amb altres feines alhora, també després del canvi:** amb quatre telèfons mirant, si els mateixos quatre escolten, el so torna en 0,8 segons. Una foto sencera de 4.096 píxels (RF-56)
en triga uns 4 i no atura els altres: passen d'esperar 2 segons a esperar-ne 3.

### Límits

- Els telèfons simulats són al mateix ordinador: no hi ha Wi-Fi ni dades mòbils, i gasten una part del processador.
- Deu segons no diuen res de la calor ni de la memòria després d'hores. No s'ha provat amb una càmera connectada o una anàlisi en marxa alhora.
- Una altra targeta donaria uns altres números.

## 61. Ni els reflexos ni les taques a Repàs (2027-01-01)

**La pregunta:** si es poden treure els reflexos i les taques que omplen Repàs (59) sense perdre cap ocell de veritat.

**El que es demanava, escrit abans de provar cap regla:**

- Treure 8 de cada 10 reflexos als tres vídeos on n'hi ha, i que el del martinet digui «com a mínim 1».
- Treure per error com a molt un ocell de cada 200.
- Deixar Repàs amb la meitat o menys de casos que no són cap ocell, sense perdre'n cap que una persona pugui reconèixer.

### Els reflexos

Un reflex és la còpia cap per avall de l'ocell que té a sobre. El programa gira l'ocell i busca la còpia a la zona de sota. Una caixa que hi cau a sobre, i que s'assembla més a
l'ocell girat que a l'ocell dret, és el reflex. Es treu abans de seguir els ocells, perquè el número no salti de l'un a l'altre.

| Vídeo | Caixes de reflex | Tretes |
|---|---|---|
| Cames llargues | 720 | 687 (95 %) |
| Fredeluga | 654 | 615 (94 %) |
| Martinet blanc | 280 | 258 (92 %) |

- **Als nou vídeos sense reflexos no treu res:** cap de les 59.035 caixes.
- **Als becs d'alena en treu 1.795 de 9.551.** S'hi passeja una fredeluga de veritat, just a sobre del reflex d'un bec d'alena: hi surt 332 vegades i en perd 13, però continua sent un
  sol ocell. Exigir més semblança no li'n torna cap i deixa passar més reflexos.
- Comparar també amb l'ocell dret és el que evita els errors: dos ocells iguals, l'un darrere l'altre, s'assemblen més del dret que del revés.

**A les fotos no es fa servir.** En 3.623 fotos, amb 5.758 ocells trobats, la regla n'ha marcat sis: quatre reflexos i dos errors (dos ibis volant l'un sobre l'altre i dues gallines
en una gàbia). En una foto no hi ha un abans i un després per assegurar-se'n, i n'hi ha massa pocs per ajustar-ho.

### Les taques

S'han mirat a ull els 167 dubtes dels cinc vídeos difícils. Uns 146 no són res: illetes de fang, pals, una ploma. La confiança de l'espècie no els separa, perquè corbs marins de
veritat treuen la mateixa nota. Hi ha dues coses que sí:

- **La mida.** Per sota de 32 píxels no s'hi reconeix res. Entre 37 i 41 ja s'hi veuen corbs marins.
- **La simetria.** Una illeta amb el seu reflex és igual per dalt que per baix. Un ocell, gairebé mai: només 9 de 5.758 a les fotos, i en cinc
  d'aquests no s'hi reconeix res.

Dels 167, la mida en treu 75 i la simetria 29. Mirats un per un, cap d'aquests 29 no és un ocell.

### Els cinc vídeos difícils, amb el sistema sencer

`scripts/revisa_video.py`, mes de maig, abans i després:

| Vídeo | Casos a Repàs, abans | Ara | «Com a mínim», abans | Ara | N'hi ha |
|---|---|---|---|---|---|
| Cames llargues | 116 | 18 | 2 | 2 | 2 |
| Capons reials | 21 | 13 | 7 | 7 | 7 |
| Fredeluga | 16 | 13 | 1 | 1 | 1 |
| Martinet blanc | 12 | 6 | **2** | **1** | 1 |
| Gavines a la vora | 2 | 2 | 7 | 7 | 7 |
| **Total** | **167** | **52** | | | |

- Mirats un per un, els que ja no van a Repàs són taques, pals i reflexos. Cap no és un ocell. Hi continuen els cinc capons reials i la gavina que una persona podria reconèixer.
- Els noms i els avisos són els mateixos. Cap avís fals.
- El que queda són sobretot bonys de fang i una ploma: ni petits ni simètrics.

### La comprovació, amb nou vídeos que no havia vist mai

Nou vídeos lliures de Wikimedia Commons (`dades/videos_reals.csv`, carpeta `reflexos`), amb els ocells comptats a ull abans de passar-hi res (`dades/recompte_reflexos.csv`).
`scripts/mesura_reflexos.py` mira cada vídeo dues vegades amb el sistema sencer i les mateixes deteccions, amb la regla i sense. Les regles no s'han tocat.

| Vídeo | Casos a Repàs, sense | Amb la regla | Reflexos que troba el detector | Trets |
|---|---|---|---|---|
| Cames llargues | 55 | 10 | 0 | |
| Agró blanc | 0 | 0 | 16 | 16 |
| Becplaners | 13 | 12 | 0 | |
| Bec d'alena menjant | 3 | 3 | 0 | |
| Dos becs d'alena joves | 5 | 1 | 0 | |
| Bec d'alena | 14 | 4 | 0 | |
| Martinet blanc | 1 | 1 | 0 | |
| Collverd | 2 | 1 | 45 | 18 |
| Esplugabous | 101 | 100 | 0 | |
| **Total** | **194** | **132** | **61** | **34** |

| El que es demanava | Ha sortit | |
|---|---|---|
| Treure 8 de cada 10 reflexos | 34 de 61, el 56 % | **no** |
| Com a molt un ocell perdut de cada 200 caixes | cap de 27.800 | sí |
| «Com a mínim» no diu mai més ocells dels que hi ha, ni menys que sense la regla | igual amb la regla i sense | sí |
| Cap cas perdut on es pugui reconèixer un ocell | cap dels 62 | sí |

- **El que falla és el reflex del cap.** El collverd neda, i sovint l'aigua només en reflecteix el cap: 22 dels 27 que s'escapen fan menys de la meitat de l'amplada de
  l'ocell, i la regla demana que siguin gairebé igual d'amples. Els altres 5 són prou amples, però surten aixafats. En tot el vídeo, en queda un sol cas a Repàs.
- **A set dels nou vídeos el detector no veu cap reflex,** encara que una persona sí. Amb l'aigua moguda no cal cap regla.
- **Les taques sí que es generalitzen.** Sense els esplugabous, que són ocells de veritat, Repàs passa de 93 casos a 32.

**Un avís fals, que no ve d'aquesta regla.** Dos esplugabous borrosos que es toquen, amb l'ala de l'un que sembla un bec llarg, surten com un pelicà (*Pelecanus onocrotalus*,
72 %) i avisarien. Passa igual sense la regla. Al mateix vídeo, 35 dels 102 números proposen un pelicà, però només aquest arriba a avisar.
Als cinc vídeos de la secció 59 passats amb el sistema sencer no n'hi va haver cap.

### Límits

- Els reflexos dels vídeos nous són pocs, 61 de dos ocells: el 56 % pot canviar molt amb uns altres.
- Si només es reflecteix una part de l'ocell, el reflex es queda.
- Ha mirat i comptat una sola persona, que és Claude.
- Si l'ocell és fora de la imatge i només se'n veu el reflex, el reflex es queda.
- Amb ones, o amb un ocell de menys de 40 píxels, el reflex no es reconeix.
- Un ocell amb el seu reflex dins de la mateixa caixa pot semblar simètric. Si a més és un dubte, no anirà a Repàs.

## 62. Dos ocells que es toquen no són un pelicà (2027-01-02)

**La pregunta:** per què dos esplugabous han sortit com un pelicà amb un 72 % (61), i com s'evita sense fer callar els avisos bons.

**D'on surt.** Els dos ocells es toquen, i al retall hi surten tots dos: l'ala de l'un sembla un bec llarg. En 10 dels 14 vots el nom és pelicà amb més d'un 75 %. Mirar
només els moments en què les caixes no se solapen no ho arregla, perquè aleshores el detector de vegades fa una sola caixa de tots dos.

**El que es demanava, escrit abans de provar cap regla:**

- Que el pelicà no avisi, i que no surti cap avís fals nou.
- Que cap vídeo perdi l'avís bo, fent veure que la seva espècie no s'ha vist mai al Delta.
- Que com a molt 1 de cada 10 ocells que avisarien bé passi a Repàs, i que no se'n descarti cap.

**És la causa?** En 25 vídeos, sense el del pelicà, dels vots segurs són equivocats el 15 % quan un altre ocell toca, i el 10 % quan és sol. S'esperava el doble i no hi arriba:
tocar-se hi té a veure, però no ho explica tot. Una part d'aquests «equivocats» són ocells que hi eren de veritat i no s'havien apuntat.

**La primera regla** no comptava els vots de mig segon abans i després de tocar-ne un altre. Feia callar el pelicà, però als 12 primers vídeos enviava a Repàs 6 dels 36 avisos
bons. **La segona**, que és la que s'hi ha posat, es va deixar escrita abans de mirar els altres 14: una espècie inesperada només avisa si algun ocell del mateix vídeo, en un
moment en què no en toca cap altre, també té aquest nom prou segur. Si no, va a Repàs.

Amb el programa de veritat (`python scripts/mesura_junts.py`), fent veure que cap espècie no s'ha vist mai al Delta:

| | Vídeos | Avisos bons, sense la regla | Amb la regla | Dolents, sense | Amb la regla |
|---|---|---|---|---|---|
| Vistos abans de triar-la | 12 | 40 | 40 | 1 | **0** |
| No vistos | 14 | 123 | 120 | 0 | 0 |
| **Total** | **26** | **163** | **160** | **1** | **0** |

- **Cap vídeo perd l'avís bo:** en tenen 24, amb la regla i sense. Als altres dos cap ocell té un nom prou segur.
- **Passa a Repàs el 2 % dels que avisaven bé,** i se n'acceptava un 10 %. Cap no queda descartat.

- **Les vigilades avisen sempre**, es toquin o no: així ho va decidir el propietari.
- **El preu.** Els tres que passen a Repàs són esplugabous de veritat que no se separen mai d'una oca. Si fossin una espècie nova al Delta, aquell vídeo no n'avisaria: caldria
  que algú mirés Repàs.

### Límits

- **Un sol avís fals** ha servit per trobar la regla i per comprovar que el fa callar. Els vídeos nous diuen quant costa, no quants n'evitarà.
- Les espècies de cada vídeo són les que en diu l'autor. Una fotja, una gavina, un martinet, un cames llargues i els tres esplugabous els va afegir Claude mirant els retalls,
  després de mesurar (`dades/especies_videos.csv`).
- Si al mateix vídeo un ocell sol també rep el nom equivocat, avisa igualment.
- Si sempre surten junts en una sola caixa, des del principi, la regla no se n'adona.
- A les fotos no s'hi fa res, i el mateix error hi pot sortir.
- Falta el vídeo dels corbs marins, que és de 4K i molt llarg.

## 63. El soroll de debò: la prova, abans de fer-la (2027-01-02)

Escrit abans de baixar cap gravació i de tenir cap resultat. La prova de la secció 44 es va fer amb vent, fulles i aigua inventats per ordinador. Aquesta
la repeteix amb sorolls gravats. La llista és a `dades/sorolls.csv`, feta per `scripts/baixa_sorolls.py --llista`, amb l'autor i la llicència de cada un.

| Què s'hi sent | Gravat amb | Gravacions | Minuts | MB | D'on |
|---|---|---|---|---|---|
| De tot, sense cap ocell | telèfons | 60 | 10 | 37 | [Warblr](https://archive.org/details/warblrb10k_public), CC BY 4.0 |
| Vent i vent fort | telèfons | 60 | 3 | 11 | [Wind Noise Dataset](https://zenodo.org/records/6687982), CC BY 4.0 |
| Pluja | diversos | 25 | 2 | 11 | [ESC-10](https://github.com/karolpiczak/ESC-50), CC0 |
| Onades | diversos | 25 | 2 | 11 | ESC-10, CC0 i CC BY 3.0 |
| Riu, camp obert, trànsit i plaça amb gent | un micròfon bo | 4 | 20 | 76 | [DEMAND](https://zenodo.org/records/1227121), CC BY 4.0 |
| **Total** | | **174** | **37** | **146** | |

**Com es mesurarà.** Cada soroll es barreja amb els cants de les seccions 20 i 22, igual de fort que la gravació, 10 dB més i, el vent, també 20 dB més. Tres preguntes:

1. **Quants animals se senten encara**, i si els sorolls inventats enganyaven.
2. **Si netejar el so hi ajuda**: sense tocar, sense greus, traient el soroll de fons i, nou, aprenent com és el soroll dels segons d'abans.
3. **Si el soroll sol fa sortir noms**, amb la regla que ara té l'aplicació. Aquesta regla es va triar amb una de cada tres gravacions: aquí es mira amb les altres.

**Quan es donarà per bo** (proposta, decidida abans de veure cap resultat):

- **Una neteja** es posa a l'aplicació si, sumant tots els sorolls, se senten un 10 % més d'animals que sense tocar, no surten més noms equivocats, i sense soroll
  no se'n perden més de 2 de cada 100.
- **La regla** es queda com està si amb el soroll sol surten, com a molt, 3 noms en els 37 minuts. Cada nom es mirarà a l'espectrograma: podria ser un ocell que ningú no va sentir.

**Què no podrà dir aquesta prova:**

- Barrejar dos sons no és el mateix que gravar-los junts: falten la distància, els ecos i el soroll que el telèfon es treu tot sol.
- Les gravacions de vent només arriben als 8.000 Hz, i no diuen res del que hi ha més amunt.
- De canyissar, de barques i de vent al Delta no n'hi ha: això s'ha de gravar allà.
- No se sap si BirdNET+ es va entrenar amb alguna d'aquestes gravacions. Si és així, el resultat serà una mica massa bo.

## 64. El soroll de debò: què ha sortit (2027-01-02)

**Netejar el so tampoc no ajuda amb soroll gravat, ni aprenent abans com és el soroll.** El vent, la pluja i les onades no fan sortir cap nom. Les gravacions de telèfon
amb gent parlant i xiulant, sí: la regla de l'aplicació diu massa segurs alguns noms que no ho són.

**Quants animals se senten encara** (`python scripts/mesura_sorolls_reals.py`), dels 109 trossos de 3 segons de la secció 44:

| Soroll | Igual de fort | +10 dB | +20 dB | El que s'hi assemblava, inventat |
|---|---|---|---|---|
| Vent | 103 | 95 | 71 | +10 dB: 101. +20 dB: 86 |
| Vent fort | 102 | 98 | 85 | |
| Camp obert | 98 | 78 | | |
| Plaça amb gent | 87 | 54 | | |
| Trànsit | 82 | 49 | | fulles i trànsit: 61 i 19 |
| Riu | 77 | 41 | | aigua: 52 i 23 |
| Telèfons, de tot | 71 | 46 | | |
| Onades | 54 | 17 | | aigua: 52 i 23 |
| Pluja | 48 | 16 | | aigua: 52 i 23 |

Els sorolls inventats no enganyaven gaire: la pluja i les onades són les que tapen més, com l'aigua inventada, i el vent, poc. El trànsit de debò tapa menys que l'inventat.

**Netejar el so**, sumant-ho tot (20 barreges de 109 trossos):

| | Se senten | Respecte de no tocar-lo | Sense soroll, de 109 |
|---|---|---|---|
| Sense tocar | 1.372 | | 109 |
| Sense greus (200 Hz) | 1.339 | −2 % | 107 |
| Traient el soroll de fons | 1.192 | −13 % | 99 |
| Aprenent el soroll dels 2 segons d'abans (sense el vent, que és massa curt) | 739 de 818 | −10 % | |

Es demanava un 10 % més, i cap no hi arriba: **el so es queda sense tocar**. L'última és el millor cas possible, perquè als segons d'abans no hi havia l'animal.

**La regla de l'aplicació** (`--regla`), amb les 82 gravacions de 15 segons que no van servir per triar-la. En diu bé 73 sense soroll, 67 amb vent fort (+15 dB), 65 amb trànsit, 63
amb el riu i amb els telèfons, 51 amb onades i 41 amb pluja. Amb gravacions noves, doncs, aguanta com a la secció 44.

**El soroll sol** (`--sol`). Es demanaven 3 noms com a molt en els 37 minuts, i n'han sortit 109. **No passa**, però gairebé tots venen d'un error en triar:

- **Vent, pluja i onades: cap nom** en 110 gravacions (7 minuts).
- **Camp, plaça, trànsit i riu: 94 noms.** Ningú no deia que no hi hagués ocells, i n'hi ha: a l'espectrograma del camp s'hi veuen cants a gairebé tots els trossos, i els noms de
  la plaça i el trànsit són d'ocells de ciutat (pardal, falciot, oreneta cuablanca). No serveixen per comptar errors.
- **Telèfons «sense cap ocell»: 15 noms en 12 de les 60 gravacions.** Dotze es diuen com a segurs (50 % o més). Als dibuixos hi ha veus, xiulets i cops, i alguns ocells que
  potser ningú no va sentir:

| Seguretat | Noms |
|---|---|
| 70 % o més | tórtora turca 92 %, gaig 88 %, pit-roig 84 %, pica-soques blau 84 % |
| De 50 a 70 % | rascló 67 %, cotoliu 65 %, tudó 63 %, bruel 62 %, trencapinyes 60 %, calàbria grossa 60 %, gamarús 57 %, blauet 52 % |
| «Potser» | pardal 48 %, gralla 40 %, corb 40 % |

Els quatre de dalt són ocells de jardí corrents a la Gran Bretanya, on es van gravar. Entre els del mig n'hi ha d'estranys, com la calàbria grossa: el dibuix hi ensenya uns
bufs amb una nota llarga, potser algú imitant un mussol. Claude ho ha mirat en dibuix i no ho pot sentir: quins són de debò no se sap.

**Què se'n podria fer.** Que l'aplicació digui «Potser» també entre el 50 i el 70 %. No es perdria cap animal, només canviaria com es diu. Dels que ara diu bé com a segurs hi passaria
el 13 % sense soroll, l'11 % amb vent fort, el 14 % amb els telèfons, el 20 % amb trànsit, el 22 % amb onades i el 31 % amb pluja. El 70 % s'ha triat mirant aquestes gravacions: abans de canviar-ho
s'ha de comprovar amb unes altres de telèfon sense ocells, que n'hi ha 1.895 més.

**De passada: el model va més de pressa amb menys nuclis.** Una petició de la prova en viu (5 segons de so) triga 0,86 s amb tots els nuclis i 0,18 s amb vuit, amb un joc obert a
l'ordinador. Amb l'ordinador desocupat, a la secció 65.

### Límits

- Els de la secció 63: barrejar no és gravar junts, el vent només arriba als 8.000 Hz i del Delta no n'hi ha cap.
- «Sense cap ocell» ho van dir voluntaris, i es poden equivocar.
- Els noms «de més» quan es barregen cants i soroll no es poden jutjar: al soroll hi pot haver un ocell de debò.

## 65. Dir «Potser» entre el 50 i el 70 %: la comprovació (2027-01-02)

Escrit abans de baixar les gravacions noves: 120 més de telèfon marcades «sense cap ocell», de la mateixa font que les 60 de la secció 64 i triades a l'atzar entre les que quedaven
(`dades/sorolls.csv`, «telèfons, per comprovar»: 20 minuts, CC BY 4.0).

**Es posarà a l'aplicació si**, amb aquestes 120:

- els noms que es diuen com a segurs baixen a la meitat o menys, i
- en queden, com a molt, 4 en els 20 minuts (un cada cinc).

Els noms es miraran un per un a l'espectrograma. Els que semblin d'un ocell de debò s'apuntaran, però **compten igual**: Claude no els pot sentir.

### Què ha sortit

`python scripts/mesura_sorolls_reals.py --sol --tipus "telèfons, per comprovar"`: 28 noms en 23 de les 120 gravacions.

| | Ara (50 %) | Amb «Potser» fins al 70 % | Es demanava |
|---|---|---|---|
| Noms que es diuen com a segurs | 22 | 10 | 11 o menys |
| El mateix, en 20 minuts | 22 | 10 | 4 o menys |

**No passa**, i l'aplicació es queda com estava. Baixen a menys de la meitat, però en queden massa.

Els deu de 70 % o més: tudó 94 %, gaig 88 %, mallerenga blava 87 %, tudó 80 %, gavià argentat de potes roses 80 %, graula 77 %, gat 75 %, ànec collverd 74 %, pardal de bardissa 73 % i
òliba 70 %. Al dibuix, els dos tudons, la mallerenga, el gavià, la graula i el pardal de bardissa fan pinta de ser-hi de debò. Si és així, l'error no és del model sinó de l'etiqueta
«sense cap ocell», i **aquest material no serveix per comptar noms inventats**. Mirant dibuixos no es pot decidir: ho ha d'escoltar algú.

**El que falta.** Una pàgina amb els 30 trossos de telèfon que tenen algun nom dit com a segur (34 noms, de les dues tandes) per escoltar-los sense veure què en va dir el model. Decidit
abans de tenir cap resposta, el «Potser» es posarà si:

- dels noms de 70 % o més, com a mínim 8 de cada 10 són en un tros on se sent un animal de debò, i
- dels que queden entre 50 i 70 %, en són menys de 6 de cada 10.

Els «no ho sé» no compten. Qui escolta diu si hi ha un animal, no de quina espècie és.

**El model del so, amb vuit nuclis.** Amb l'ordinador desocupat, una petició de la prova en viu (3 trossos) baixa de 0,64 a 0,18 s, i 16 trossos d'una gravació llarga, d'1,17 a 0,59 s.
Les respostes són les mateixes (diferència màxima: 0,0000007). Ja és a `fauna/so.py`. Aquest ordinador té 24 nuclis, i amb un altre processador pot ser diferent.

### Límits

- El 70 % es va triar amb les 60 gravacions de la secció 64. Les 120 d'aquesta són noves, i les 30 de la pàgina barregen les dues tandes.
- Són jardins de la Gran Bretanya, no el Delta.
