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
