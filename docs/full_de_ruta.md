# Full de ruta

Estat: **aprovat pel propietari el 2026-12-23**. Al dia el 2027-01-01. Fases 1, 2 i 3 en ús, amb peces soltes per acabar. La 4 està
programada i provada només amb càmeres simulades. La 5 i la 6 funcionen i s'han d'anar provant al camp.

Si comences de nou, llegeix abans [context.md](context.md).

L'[especificació](especificacio.md) diu què ha de fer el sistema. Aquest document diu en quin
ordre es construeix. En començar cada fase, els seus requisits s'escriuen primer allà.

**(tu)** marca les peces petites i amb tests que són bones per escriure-les el propietari.

## On som

| Peça | Estat |
|---|---|
| Trobar ocells i dir-ne l'espècie en fotos | Fet i mesurat |
| Altres animals, plantes i so | Fet i mesurat, amb fotos i gravacions fetes a prop |
| Seguir ocells en vídeo | Fet, mesurat amb vint-i-set vídeos reals. Compta quants n'hi ha alhora, bé fins a una desena. Els reflexos sencers a l'aigua ja no hi compten; els que només són el cap, encara |
| Filtres amb nom, amb una regla per tipus d'objecte | Fet |
| Aplicació web, amb usuaris i convidats | Feta. S'hi entra des d'aquest ordinador i des del telèfon, per una xarxa privada |
| Prova en viu amb el telèfon, fitxes i col·lecció | Fet. El propietari la fa servir; falta provar-la al camp |
| Càmeres connectades, i les que giren i fan zoom | Fet, provat només amb càmeres simulades |
| El mapa | Fet, encara sense cap punt de veritat |

## Ara mateix

Què ve primer. És una proposta: el propietari en pot canviar l'ordre.

**Ho pot fer l'assistent sol**, amb permís per al commit:

1. La llista del propietari, començant pel so i per què fa l'animal. També calen permisos per baixar coses.

**Ho ha de fer el propietari:**

1. Provar la prova en viu a la reserva, amb dades mòbils ([telefon.md](telefon.md)).
2. Triar una càmera per a l'àtic, i posar-la al mapa amb «Només la zona» ([miradors.md](miradors.md)).
3. Les dues peces marcades amb **(tu)**.

## La llista del propietari (2027-01-01)

Sis millores demanades pel propietari. Aquí hi ha què se'n sap i per on es pot començar: l'ordre i els detalls són una proposta. **Res del que diu
«mesurar» no es promet a la pantalla fins que es mesuri.**

| # | Què | Estat | Què cal del propietari |
|---|---|---|---|
| 1 | Sentir els animals per sobre del soroll | Es pot continuar ara | Permís per baixar sorolls i, si convé, un model |
| 2 | Càmera de prova a l'àtic | Esperant el material | Triar càmera (hi ha pressupost a [miradors.md](miradors.md)) |
| 3 | Aguantar molts telèfons alhora | **Fet** (RF-57): bé fins a uns 8 alhora | Provar-ho amb uns quants amics |
| 4 | Dir què fa l'animal | Es pot començar ara | Permís per baixar vídeos |
| 5 | La mida i el pes de cada exemplar | La mida, després del 2 i el 6. El pes, només un marge | Res, de moment |
| 6 | El relleu davant del mirador | Es pot començar sense dron | Dir quin mirador |

**1. El so, «com Shazam».** Shazam busca una gravació idèntica a una que ja té. Un ocell no canta mai dos cops igual: el que fa aquesta feina és BirdNET, que
ja hi és. Netejar el so amb filtres **ja s'ha provat i ho empitjora** ([resultats.md](resultats.md), 44). Queda per provar:

- [ ] Separar en lloc de netejar: un model que reparteix la gravació en quatre o vuit pistes, una per cada cosa que sona. Candidat:
      [Bird MixIT](https://github.com/google-research/sound-separation/tree/master/models/bird_mixit), de Google (Apache 2.0). L'estudi que
      l'acompanya diu que hi guanya. El projecte ja no es manté i demana TensorFlow: cal veure si es pot fer anar.
- [x] Repetir la prova amb vent, onades i trànsit gravats de debò, no inventats ([resultats.md](resultats.md), 63 i 64): netejar el so tampoc no hi ajuda.
- [ ] Dir «Potser», i no un nom segur, entre el 50 i el 70 %: amb gent xiulant o parlant surten noms que no toquen.
      Amb 120 gravacions noves no ha passat ([resultats.md](resultats.md), 65): falta que algú n'escolti 30 i digui on hi ha un animal de debò.
- [x] Fer anar el model del so amb vuit nuclis i no tots: una petició de la prova en viu baixa de 0,64 a 0,18 s ([resultats.md](resultats.md), 65).
- [ ] Un botó «Què sona?»: gravar 15 segons, sumar tot el que s'hi ha sentit i donar una sola resposta. Serveix per a qui no vol deixar el micròfon obert.
- [ ] Un so més net **per a les persones**, en tornar a escoltar un cant a Repàs. El model continuaria sentint l'original.

**2. La càmera de l'àtic.** El pressupost és a [miradors.md](miradors.md). Un telèfon vell ja serveix per provar la connexió, sense gastar res.

**3. Estrès.** Fet amb telèfons simulats i els models de veritat ([resultats.md](resultats.md), 60). El sostre són unes 3 imatges per segon entre tots. Ja no es queda ningú
sense resposta ni s'encalla la resta de l'aplicació.

- [ ] Provar-ho amb telèfons de veritat i gent de veritat.
- [ ] La prova de pantalles «la prova en viu: càmera, foto, fitxa i aturar-la» va fallar una vegada el 2027-01-01: tocar un nom no va obrir la fitxa. No s'ha
  pogut repetir en més de vint intents. Potser la llista de noms es mou just quan es toca. Si torna a passar, començar per aquí.
- [ ] Per aguantar més gent: mesurar si n'hi ha prou de passar el detector lent a una imatge de cada dues. Gasta dos terços del temps.
- [ ] Una prova de diverses hores, amb una càmera connectada alhora.

**4. Què fa l'animal.** N'hi ha de dues menes, i no costen igual:

- [ ] Les que es veuen amb el moviment: vola, neda, camina, està quiet.
- [ ] Les que demanen entendre l'escena: menja, s'arregla les plomes, vigila. [Visual WetlandBirds](https://zenodo.org/records/15696105) (CC BY 4.0) té 178
      vídeos d'aiguamolls d'Alacant amb tretze espècies, gairebé totes del Delta, i set accions marcades: menjar, arreglar-se les plomes, nedar,
      caminar, vigilar, volar i reposar. Tot fa 9,4 GB, però se'n pot baixar una part.
- [ ] **Festeig i baralles:** aquell recull no en té. Cal buscar vídeos a part, i són accions de dos o més animals alhora. Van al final.

**5. Mida i pes.** La mida i el pes **habituals** de l'espècie ja surten a la fitxa. Els d'aquell exemplar demanen saber a quina distància és: un ocell petit a prop i un de gros
lluny fan els mateixos píxels. Amb una càmera fixa se sap el zoom, i la distància la pot donar el relleu (punt 6).

- [ ] Mida: amb el zoom i la distància. L'ocell, a més, ha d'estar de costat.
- [ ] Pes: **no surt de la imatge.** Es pot calcular de la mida, però un error del 10 % en la llargada ja és d'un 30 % en el pes. Com a molt, un marge.

**6. El relleu.** No cal esperar el dron: l'[Institut Cartogràfic](https://www.icgc.cat/en/Geoinformation-and-Maps/Data-and-products/Elevations/Territorial-elevations/Elevation-models)
té l'altura del terreny de tot Catalunya, metre a metre, amb llicència CC BY 4.0. El Delta és molt pla, i això ajuda: amb l'altura de la càmera i cap on
apunta ja surt la distància.

- [ ] Amb el lloc i l'altura d'un mirador, calcular a quina distància és cada punt de la imatge i quina part queda tapada.
- [ ] Dir-ho al recorregut (RF-51), que ara suposa que tot és pla.
- **El dron:** dins del Parc Natural cal autorització del Parc, segons la [premsa local](https://ebredigital.cat/2019/05/30/lus-dels-drons-als-espais-naturals-del-delta-de-lebre-a-debat)
  (2019). S'ha de confirmar amb el Parc abans de volar, i no fer-ho mai a prop d'ocells que crien. Afegiria el que l'altura del terreny no diu: el canyís i els arbres d'ara.

**Invitar amics a provar-la** (demanat el mateix dia, per fer després):

- [ ] Una imatge petita i bonica de l'aplicació per enviar als amics, amb l'enllaç per demanar accés.
- [ ] Una pantalla per demanar-lo: nom, correu, usuari i contrasenya, que cadascú pot canviar després. Textos propers, amb el nom de la persona.
- [ ] Un panell d'administrador per acceptar o rebutjar les peticions i treure qui calgui.
- Ara tots els usuaris ho poden fer tot, també esborrar anàlisis i convidar. Abans cal separar qui administra de qui només prova.
- El correu és una dada personal: s'ha de dir per a què es vol, deixar-lo esborrar i no ensenyar-lo a ningú més. L'aplicació no sap enviar correus: l'avís de
  «ja pots entrar» l'hauria d'enviar el propietari, o s'hauria de veure en tornar-hi.
- Mentre vagi per Tailscale, a cada amic també se li ha de compartir l'ordinador des d'allà: sense això no s'obre ni la pantalla de demanar accés.
- Per respondre: el nom que hi ha de sortir, el to, i si un amic ha de veure alguna cosa més que un convidat.

**El nom i cap on va** (el propietari, el mateix dia). El nom triat és **DeltaView**, perquè s'entengui arreu: al Delta hi ha molts turistes d'Europa, d'Amèrica i d'altres
llocs. La idea és adaptar-la al Parc Natural, de pagament o amb donatius, per mantenir la infraestructura i ajudar a mantenir el Delta.

- [ ] Comprovar que el nom és lliure, a l'oficina de marques i als dominis, abans de posar-lo a cap imatge o enviar-lo a ningú. L'aplicació encara es diu «Fauna del Delta».
      Mirat per sobre: «DeltaView» era un programa per comparar documents. Les marques dels Estats Units consten com a cancel·lades el 2021, i una del
      [Canadà](https://ised-isde.canada.ca/cipo/trademark-search/1041798), com a vigent. No s'ha trobat cap aplicació d'animals amb aquest nom. Falta mirar Espanya i la Unió Europea.
- [ ] Idiomes: ara tots els textos són en català. Primer castellà i anglès; després, els que digui el Parc segons qui hi va. De les espècies també calen els noms i les fitxes.
- [ ] Pagament o donatius: qui els rep, com s'expliquen els comptes i quins permisos calen s'ha d'acordar amb el Parc. No es programa res de diners abans.
- [ ] Repassar les llicències de tot el que es mostra abans de cobrar: el que sigui «no comercial» no hi pot ser (RF-7), i els textos de la Viquipèdia han de continuar dient d'on surten.

**Dues propostes més de l'assistent**, perquè les sis comparteixen el mateix forat, que és no tenir dades pròpies:

- [ ] Un mode «sortida de camp»: desar, amb permís, les fotos, els sons i el que la persona diu que eren. Serviria per mesurar-ho tot amb coses del Delta.
- [ ] Un resum setmanal de cada càmera: què ha passat, quan i quants alhora. És el que primer demanaria un responsable del Parc.

## Ordre

```text
1. Motor de filtres d'objectes ──> 2. Dades i API ──> 3. Front end ──┐
                                                                     ├──> 4. Càmeres fixes
V. Vídeos reals (quan hi hagi temps, no atura 1, 2 ni 3) ────────────┘
```

El motor va primer perquè decideix què es desa (fase 2) i què s'ha de poder configurar a la
pantalla (fase 3). Els vídeos reals han d'anar abans de les càmeres: si el detector no veu
els ocells petits i llunyans, cal saber-ho abans de comprar res.

## Fase V. Vídeos reals

- [x] Buscar vídeos amb llicència CC BY o CC0 i apuntar-ne l'origen, l'autor i la llicència: cinc,
      a `dades/videos_reals.csv`. El 2027-01-01, tretze més, també de flamencs i ardeids.
- [ ] Triar-ne de difícils: lluny, en grup, volant, amb vegetació que es mou, amb poca llum.
- [x] Comptar els ocells de 15 imatges **abans** de passar el sistema (`dades/recompte_videos.csv`).
      Tres per vídeo, a 1/6, 1/2 i 5/6 de la durada. Ho ha fet Claude: falta que ho repassi una persona.
- [x] Programar la comparació amb el recompte (`scripts/mesura_videos.py`). No comença si falta
      comptar alguna imatge.
- [x] Mesurar en imatges fixes els ocells que es perden i si l'espècie és correcta.
- [x] Mesurar en vídeos sencers els avisos falsos i quantes vegades un mateix ocell rep un número nou.
- [x] Provar de mirar la imatge per trossos: amb 1280 píxels, els corbs marins passen de 3 a 39.
- [x] Posar els trossos al detector i tornar-ho a mesurar, també amb les fotos d'abans.
- [x] Arreglar el seguiment: l'arpella passa de 10 números a 2 i la platja en té els 7 justos.
- [x] Un ocell vist menys de mig segon no avisa: va a la cua.
- [x] Que un grup gran no ompli la cua: els dubtosos que surten junts són un sol cas per repassar (RF-22).
- [x] Tornar a mesurar el seguiment amb vídeos que no s'hagin fet servir per ajustar-lo ([resultats.md](resultats.md), 59): els noms i els avisos aguanten, el recompte de números no.
- [x] Treure els reflexos dels vídeos: un ocell a l'aigua quieta sortia dues vegades (RF-58; [resultats.md](resultats.md), 61).
- [x] Que les taques no vagin a Repàs, sense perdre cap ocell que una persona pugui reconèixer (RF-58).
- [x] Comprovar totes dues coses amb nou vídeos que no s'havien fet servir per ajustar-les: no es perd cap ocell, però només treu el 56 % dels reflexos.
- [ ] Treure els reflexos on només es veu el cap de l'ocell, o que surten aixafats, com els d'un ànec que neda.
- [x] Evitar l'avís fals del pelicà: dos esplugabous borrosos que es toquen (RF-59, 62).
- [ ] Mirar si a les fotos també passa, quan dos ocells es toquen.
- [ ] Treure també els reflexos de les fotos. Se n'han trobat massa pocs per ajustar-ho.

**Feta quan:** els resultats són a [resultats.md](resultats.md), també el que falla.

## Fase 1. Motor de filtres d'objectes

El detector reconeix 80 tipus d'objecte. Se'n fan servir els útils al Delta: ocell, persona,
bicicleta, cotxe, moto, camió, barca, gat, gos, cavall, ovella i vaca.
**No té** cap tipus per a senglar, guineu, cranc blau ni caragol poma: caldria un altre model.

Cada tipus d'objecte té la seva regla (RF-12):

| Què es configura | Exemple |
|---|---|
| Acció | `identifica` (espècie, només ocells), `avisa`, `registra` o `ignora` |
| Seguretat mínima | ocell 0,3; barca 0,6 |
| Mida mínima i màxima | descartar el que és massa petit o massa gran per ser real |
| Zones | incloure la llacuna, excloure el camí |
| Horari i mesos | gossos: avisar només en època de cria |
| Durada mínima (vídeo) | descartar el que només es veu un instant |
| Descans entre avisos (vídeo), **pendent** | no avisar cada segon del mateix ocell |

Tasques:

- [x] Escriure els requisits i els casos dubtosos a l'especificació.
- [x] Fer que el detector retorni tots els tipus demanats, no només ocells.
- [x] Ampliar el format dels filtres amb una regla per tipus d'objecte i zones amb nom, per
      incloure o excloure. El format vell no s'obre: no n'hi havia cap de desat.
- [x] Funció que, amb un objecte i la seva regla, diu què se'n fa i per quin motiu. L'ha escrit
      Claude, perquè tota la resta de la fase en depenia.
- [ ] **(tu)** Funció que diu si ja ha passat prou temps per tornar a avisar. Una mateixa càmera ja no repeteix
      (RF-26). Faltaria quan dues càmeres veïnes veuen el mateix ocell: el lloc és `Missatger.analisi_feta`, a
      `fauna/telefon.py`.
- [x] Ajuntar a `fauna/analisi.py` el que repetien les fotos, el vídeo i el panell. Queda a part
      el bucle del vídeo, que es refà a la fase 4.
- [x] Tapar les persones a tot el que es desa: retalls i vídeo.
- [x] Afegir els tipus d'objecte al panell actual, per provar el motor abans del front end nou.

**Feta quan:** amb els filtres per defecte, els mesuraments d'ocells donen exactament els mateixos
números, i un filtre nou pot, per exemple, avisar de barques fora d'una zona. Comprovat el
2026-12-23: [resultats.md](resultats.md), apartat 7.

## Fase 2. Dades i API

- [x] Base de dades (`fauna/basedades.py`): anàlisis, fitxers i objectes, amb el seu repàs. Un avís
      és un objecte amb un resultat que avisa. Els filtres continuen en fitxers, perquè també els
      fan servir els scripts. Les càmeres hi han entrat a la fase 3.
- [x] Desar amb cada anàlisi quins filtres, models i llistes s'han fet servir. Un filtre
      canviat no modifica els resultats antics.
- [x] Importar el que fan els scripts, amb el seu repàs (`scripts/importa.py`).
- [x] API (`fauna/api.py`): llançar anàlisis, veure'n el progrés, consultar resultats, repassar i
      editar filtres.
- [x] Un sol procés que té els models carregats i fa les anàlisis d'una en una (`fauna/cua.py`).
- [x] Tests de l'API, també amb peticions incorrectes.

**Feta quan:** revisar, filtrar i repassar es pot fer tot per l'API, i els scripts continuen
funcionant. Comprovat el 2026-12-23: [resultats.md](resultats.md), apartat 8.

## Fase 3. Front end professional

Primer es dissenyen les pantalles i s'aproven; després es programen.

- [x] Disseny: colors, lletra, components i les pantalles principals, també al mòbil.
- [x] **Inici:** avisos nous, cua pendent i què s'ha vist últimament.
- [x] **Repàs:** la pàgina actual, amb teclat a l'ordinador i dit al mòbil.
- [x] **Càmeres** (abans «Filtres»): afegir-ne una en tres passos, dibuixar zones i línies sobre
      la imatge, una regla per tipus d'objecte, i veure què canviaria abans de desar.
- [x] **Anàlisis:** pujar fotos o vídeos i seguir-ne el progrés.
- [x] El vídeo amb les caixes es desa en H.264, que els navegadors reprodueixen. El fa el
      codificador de Windows, sense instal·lar res. En un altre sistema, o si el vídeo és molt
      petit, es desa en el format d'abans i el navegador potser no el reprodueix.
- [x] **Espècies:** quan i quantes vegades s'ha vist cadascuna, i exportar-ho a CSV.
- [ ] Les espècies que només han sortit com a habituals no tenen foto a la llista: d'aquestes no
      se'n desa cap retall. Decidir si se'n desa un.
- [ ] **(tu)** Triar la càmera a la pantalla de Repàs. La pantalla ja entén l'adreça
      `/repas?camera=1`: falta el desplegable que la canvia (`web/src/pantalles/Repas.tsx`).
- [x] Accessibilitat: contrast, teclat i no dependre només del color.
- [x] Estats buits, de càrrega i d'error a cada pantalla.
- [x] Entrada amb usuari i contrasenya (`scripts/usuaris.py`, `fauna/usuaris.py`).
- [x] Preparar el servidor per obrir-lo per una xarxa privada amb HTTPS (`--telefon`).
- [x] Instal·lar Tailscale a l'ordinador i al telèfon, i provar-ho: [telefon.md](telefon.md). Fet pel propietari.
- [x] Tests automàtics dels camins principals al navegador (`npm run pantalles --prefix web`; [resultats.md](resultats.md), 55).
- [ ] Repassar els noms en català: gairebé tots venen de Wikidata.
- [x] Retirar les dues pàgines antigues, la dels filtres i la del repàs (2026-12-31). Abans s'han passat a l'aplicació tres coses que només feien elles:
      quants avisos calien, canviar una resposta més tard i que els scripts facin servir els filtres d'una càmera. S'ha perdut, amb permís del
      propietari, provar uns filtres amb moltes fotos alhora. El codi d'abans és a l'historial, al commit 295eadd.

**Feta quan:** una persona que no conegui el projecte pot analitzar un vídeo, repassar els
avisos i canviar un filtre sense obrir la terminal.

## Fase 4. Càmeres fixes

El pla sencer, amb el mapa, els contactes i els permisos: [miradors.md](miradors.md) (idea del propietari, 2026-12-29).

- [x] Triar un lloc de prova: l'àtic del propietari (2026-12-29).
- [ ] Els permisos per als miradors, més endavant: propietari del terreny i, si és espai protegit, el Parc Natural.
- [ ] Si hi poden sortir persones, mirar què exigeix la protecció de dades **abans** d'instal·lar.
      Les matrícules i les cares dins d'un cotxe ara no es tapen.
- [ ] Triar càmera i objectiu amb el càlcul de [resultats.md](resultats.md), 15: uns 70 píxels per ocell.
      Un teleobjectiu fix només cobreix una franja estreta. Per a grans superfícies, valorar una càmera
      que gira i fa zoom per punts fixats, o una de panoràmica que li digui on mirar.
- [x] Rebre vídeo en directe i tornar a connectar sol si es talla (RF-25), a trossos de 20 segons. Provat amb càmeres
      simulades (`scripts/camera_simulada.py`), encara amb cap de veritat ([resultats.md](resultats.md), 23).
- [x] No repetir el mateix ocell a cada tros (RF-26): surt un cop, i s'hi apunta fins quan s'ha vist.
- [x] Dir quants n'hi ha alhora de la mateixa espècie, com a mínim (RF-55). Bé fins a una desena; en grups grans es queda curt ([resultats.md](resultats.md), 57).
- [ ] Avisar quan n'arriben molts més de cop, si es veu que fa falta.
- [ ] Mirar més part del vídeo: menys fotogrames per segon, o només quan hi ha moviment.
- [ ] Analitzar només quan hi ha moviment, si es comprova que no es perden ocells quiets.
- [x] Desar només els trossos amb algun avís o cas per confirmar, i esborrar-ne els vídeos sols al cap de 30 dies (RF-25).
- [x] Avisar si una càmera es talla, es mou, es desenfoca o queda tapada (RF-28), perquè no sembli un dia sense ocells.
- [ ] Provar RF-28 amb dies sencers d'una càmera fixa: la llum de veritat només s'ha imitat. I les gotes i teranyines.
- [x] Una prova en viu amb la càmera del telèfon (RF-29).
- [x] Que la prova en viu pugui fer servir els filtres d'una càmera i ensenyar què avisaria.
- [x] Convidats per a la prova en viu, amb un enllaç (RF-31).
- [x] Revisió de seguretat (RF-32). Cal repetir-la abans d'obrir-la a més gent o d'ensenyar-la a un organisme.
- [ ] Provar els convidats amb telèfons d'altres persones, des d'altres xarxes. Un convidat ja hi ha entrat amb el seu telèfon.
      **Falta** saber com li va, i un iPhone.
- [ ] Provar-ho amb un telèfon de nit. De dia, el propietari veu els requadres fluids (2026-12-28).
- [ ] De nit: [nit.md](nit.md).
- [ ] Decidir on es calcula: un aparell petit al costat de la càmera o un ordinador central.
- [x] Enviar els avisos al telèfon (RF-27). Provat amb Chrome i Edge a l'ordinador; falta provar-ho amb un telèfon.
- [ ] Deixar-la una setmana seguida i comparar una mostra amb el que hi veu una persona.

**Feta quan:** una càmera funciona una setmana sense tocar-la i sabem quants ocells s'ha perdut.

## Fase 5. Altres animals

Demanada pel propietari el 2026-12-24: amfibis, peixos i animals terrestres. L'aigua del Delta és tèrbola:
cada grup s'ha de mirar d'una manera diferent, i una càmera submergida no en serveix per a la majoria.

Què hi ha a GBIF dins la zona del projecte (consultat el 2026-12-24; només diu què s'ha apuntat, no quants n'hi ha):

| Grup | Espècies | Observacions | Amb foto | Més apuntades |
|---|---|---|---|---|
| Amfibis | 13 | 974 | 163 | granota verda, ofegabous, gripau corredor |
| Serps i llangardaixos | 18 | 1405 | 384 | serp d'aigua, dragó comú |
| Tortugues | 12 | 389 | 67 | tortuga babaua, tortuga de Florida, tortuga de rierol |
| Mamífers | 51 | 2383 | 83 | senglar, guineu |
| Peixos | 178 | 2064 | 169 | fartet, gambúsia, anguila |
| Crancs i altres crustacis | 84 | 908 | 372 | cranc blau, cranc de riu americà |
| Cargols marins i terrestres | 228 | 1696 | 920 | caragol poma |

Com es pot mirar cada grup:

| Animals | Manera | Per què |
|---|---|---|
| Granotes i gripaus | Pel so, de nit, i càmera molt a prop | Canten, i cada espècie té el seu cant |
| Ofegabous, serps, tortugues | Càmera a prop amb una foto cada cert temps | Són de sang freda: el sensor de calor no salta |
| Senglar, guineu, eriçó | Càmera de fototrampeig | Ja hi ha models fets |
| Cranc blau, cranc americà, caragol poma | Des de la vora, a prop, o en captures | Surten o es pesquen; són invasors |
| Anguila i altres peixos | Sonar d'imatge, o un pas estret amb llum | A l'aigua tèrbola una càmera no hi veu |

- [x] Primera prova amb 160 fotos de 16 espècies: l'identificador n'encerta el 88 % sense entrenar-lo, però el
      detector només hi troba alguna cosa a la meitat ([resultats.md](resultats.md), 17).
- [x] Provar un detector d'animals: Grounding DINO en troba 159 de 160, però també s'inventa caixes
      ([resultats.md](resultats.md), 18). Per a senglars i guineus es pot provar MegaDetector 6 en variant MIT o
      Apache; les altres són AGPL (RF-7).
- [x] Una manera de mirar per càmera: «ocells» com ara, o «tots els animals», només per a fotos (RF-23).
- [ ] Mesurar les caixes inventades amb fotos buides de debò: canyís, fang, nit.
- [x] Una llista d'espècies per grup: `dades/altres_delta.csv`, 582 espècies.
- [x] Les invasores vigilades que no són ocells (`dades/altres_vigilats.csv`) i els noms en català, que cal repassar.
- [x] El cranc blau avisa sempre, encara que no sigui al catàleg oficial (decidit pel propietari, 2026-12-24).
- [x] Que una caixa d'«ocell» pugui acabar sent un altre animal: a les càmeres que miren tots els animals. A les
      altres, i als vídeos, una tortuga encara rep un nom d'ocell.
- [x] Provar cants de granotes i gripaus amb BirdNET+ 3.0.1: encerta 59 de 67 gravacions, sense cap amfibi
      fals ([resultats.md](resultats.md), 20). Coneix les nostres espècies menys el gripau d'esperons.
      Només valen gravacions posteriors al 17 de març de 2026: fins llavors n'ha pogut aprendre. No s'ha trobat
      cap estudi que el mesuri amb aquestes espècies.
- [x] Poder pujar gravacions a l'aplicació i repassar-ne els cants, com ara les fotos (RF-24).
- [x] Que el cant ajudi a decidir un ocell dubtós d'un vídeo (RF-24). Provat amb una simulació
      ([resultats.md](resultats.md), 21).
- [x] Mesurar-ho amb gravacions dels ocells que la imatge confon ([resultats.md](resultats.md), 22).
- [x] Escoltar amb el micròfon del telèfon a la prova en viu, amb vent i soroll (RF-48; [resultats.md](resultats.md), 44). **Falta** provar-ho amb un
      telèfon, a fora.
- [x] Repetir la prova del soroll amb vent, onades i trànsit gravats de debò ([resultats.md](resultats.md), 64).
- [ ] Mesurar-ho amb vídeos reals d'ocells dubtosos que cantin.
- [ ] Una detecció de veus millor que la de BirdNET, que no en sent moltes sota un cant fort.
- [ ] Provar el so amb gravacions llargues de nit d'un micròfon fix, amb vent i sense ningú a prop.
- [ ] Peixos: començar amb gravacions de sonar públiques, sense comprar res.
- [ ] Abans d'instal·lar tanques, passos o aparells a l'aigua: permisos. I no publicar mai la posició exacta
      d'una espècie amenaçada.

## Fase 6. Guia d'animals al telèfon

Idea del propietari (2026-12-24): que qualsevol persona apunti un animal amb el telèfon i sàpiga de seguida quin és, com és i
què fa, com una pokèdex d'animals de veritat. Primer la fauna del Delta, després la flora i la resta de la biodiversitat.

- [x] Enciclopèdia d'objectes i materials en CSV (`dades/objectes.csv`), i buscar-los a la prova en viu.
- [ ] Repassar els noms i les descripcions de l'enciclopèdia: ho ha de fer una persona.
- [ ] Unes quantes fotos lliures de cada objecte, per mesurar quants en troba i comparar-los amb exemples.
- [ ] Materials: cal un model que compari imatges en general. Candidat: SigLIP 2 base (Apache 2.0, 1,5 GB).
- [x] D'on és cada espècie, quan és al Delta i si és gregària, amb colors i filtre a la prova en viu (RF-34).
- [ ] Que una persona que hi entengui repassi aquesta classificació.
- [x] Una fitxa per a cada espècie (RF-35), amb text de 1.860 de les 3.000.
- [ ] El text de les que no tenen article en català.
- [x] Baixar les fotos lliures i comprovar que a cada una hi surt l'espècie (2.901 de bones).
- [x] Buscar una altra foto per a les 45 tretes (`dades/fotos_tretes.csv`): se n'han trobat 38.
- [ ] Foto de *Hippeutis complanatus*, *Inachus communissimus*, *Jujubinus gravinae* i *Rissoa paradoxa*: a Commons no n'hi ha cap de lliure que serveixi.
- [x] Treure de la llista del Delta les espècies que GBIF només té com a fòssil: una foca i un liró del Pliocè.
- [x] La pantalla: tocar el que es veu i obrir la fitxa. Si no n'està segur, les tres més probables.
- [x] Afegir animals, plantes i objectes des de l'aplicació, i filtres des de la prova en viu (RF-36).
- [ ] Que les fotos afegides ajudin a reconèixer: comparar amb exemples. Cal mesurar-ho.
- [ ] Que les regles de les càmeres també mirin els objectes afegits. El detector que els troba és massa lent per al vídeo.
- [x] Una col·lecció amb els animals que cadascú ha vist, i què pot buscar aquest mes (RF-37).
- [x] Que els convidats també en puguin tenir una, que es retroba si se'ls torna a convidar.
- [x] Plantes i algues a la prova en viu: 1.650, de GBIF, del catàleg i de la llista europea (RF-38).
- [x] Recull de les espècies aquàtiques de fora ([invasores_aquatiques.md](invasores_aquatiques.md)), i mesurar-les amb 259 fotos.
- [x] Que la prova en viu busqui de tot, per torns (RF-39), i 76 objectes més.
- [x] Que els animals descoberts es desin sols a la col·lecció de cada usuari i convidat (RF-40).
- [x] Zoom a la prova en viu, amb dos dits o amb botons (RF-41). Falta provar-lo amb un telèfon.
- [x] Triar què es reconeix a la prova en viu, amb les aus d'entrada (RF-42).
- [x] A la col·lecció, la foto de la fitxa per defecte, i la pròpia a dins (RF-37).
- [x] Eliminar el que no es vol del que ha trobat una anàlisi, o l'anàlisi sencera (RF-43).
- [x] La mida de les aus en quatre grups (RF-44), i *Gallus gallus* es diu «Gall i gallina».

Demanat pel propietari el 2026-12-28, per fer:

- [x] Hàbits de cada au: de dia, al capvespre o de nit, i on busca el menjar (RF-45). I la mida de gairebé totes, de la mateixa taula.
- [x] El zoom de la càmera nativa (RF-46): es demana moure l'objectiu, i també es pot fer una foto amb l'aplicació de càmera. Provat pel
      propietari amb el seu Android el 2026-12-28: el zoom canvia d'objectiu. **Falta** un iPhone.
- [x] Que els requadres es moguin a 24-30 imatges per segon, seguint l'animal al telèfon entre una resposta i la següent (RF-46).
- [x] Races de gallina, mascle o femella, color del plomatge, i jove o adult: primer mesurar-ho amb fotos. Si no es veu clar, «no se sap».
      Mesurat el 2026-12-29 (docs/resultats.md, 42): bé en 16 de les 18 proves de sexe, edat i plomatge. El xoriguer i les races de gallina,
      no; la polla d'aigua, en dubte.
- [x] El sexe, l'edat i el plomatge de les 16 que han sortit bé, a la prova en viu (RF-47). **Falta** provar-ho amb un telèfon.
- [ ] Mesurar les plantes de terra: només s'ha fet amb les aquàtiques.
- [ ] Que les càmeres i els vídeos també mirin plantes, per vigilar si un canal s'omple de jacint d'aigua o d'azolla.
- [ ] Que una persona que hi entengui repassi quines espècies del catàleg català haurien d'avisar.
- [ ] Més fotos de les que fallen: silur, cloïssa japonesa, *Rugulopteryx okamurae* i *Ludwigia grandiflora*.
- [x] Que no s'inventi animals i, quan dubti, deixi triar entre els que s'hi assemblen (RF-49). **Falta** provar-ho amb un telèfon.
- [x] Un mapa del Delta amb els punts que tenen càmera i què s'hi ha trobat (RF-50). **Falta** posar-hi el primer punt de veritat.
- [ ] Una càmera que recorre el paisatge i s'acosta (RF-51). Fet, amb una càmera i un vídeo simulats: decidir cap on mirar, moure-la, llegir-ne el vídeo, desar el que troba, i preparar-la i engegar-la des de l'aplicació. **Falta** provar-ho amb una de veritat.
- [x] Dades mòbils i poca cobertura a la prova en viu (RF-52), i com preparar una sortida (docs/telefon.md). **Falta** provar-ho amb un telèfon, al camp.
- [x] Una foto sense sortir de la prova en viu, per a les aus que es mouen (RF-53). El propietari l'ha provada i li va bé. **Falta** mesurar quant hi ajuda.
- [x] La prova en viu, amb els botons com a l'aplicació de càmera d'un telèfon i a pantalla completa (RF-54). **Falta** provar-ho amb un telèfon.
- [x] Les fotos de la càmera del telèfon, amb tot el detall i mirades a trossos (RF-56). **Falta** provar-ho amb el telèfon i mesurar-ho amb més fotos.
- [ ] Que hi pugui entrar tothom. Decisió del propietari (2026-12-29): de moment, amb Tailscale i el seu ordinador. Ara només s'hi arriba per la xarxa privada i un sol ordinador. Cal un servidor públic, límits
      d'ús i dir què es fa amb les fotos. **No ensenyar mai on s'ha vist una espècie amenaçada.**

## Fita: proposar-ho al Parc Natural

Decisió del propietari (2026-12-31): quan l'aplicació sigui prou sòlida, parlar amb els responsables del Parc, per correu, per telèfon o en
persona. **L'assistent avisa quan ho vegi a punt i prepara el que calgui. Qui hi parla és el propietari**, i no s'envia res sense el seu sí.
Els contactes són a [miradors.md](miradors.md).

Què vol dir «prou sòlida» és una proposta, per confirmar:

- [ ] Una càmera de veritat, una setmana seguida, i una mostra comparada amb el que hi veu una persona (fase 4). Abans de començar
      s'escriu quin resultat es donarà per bo.
- [ ] La prova en viu feta servir a la reserva, apuntant què encerta, què s'inventa i què no veu.
- [ ] Els avisos falsos per dia, comptats amb aquella càmera: és la feina que donaria a qui l'atengui.
- [ ] Una persona que hi entengui ha repassat els noms i la classificació d'invasores i autòctones.
- [ ] Queda clar què es fa amb la gent que hi surt: també les matrícules i les cares dins dels cotxes, que ara no es tapen.
- [ ] Repetida la revisió de seguretat (RF-32).
- [ ] Un informe de dues pàgines amb resultats de camp, també els dolents, i un vídeo curt de com funciona.

Què se'ls ha de preguntar:

- Què els seria útil de debò: invasores, cens, visitants o una altra cosa.
- Quines espècies i llocs no s'han d'ensenyar mai.
- Quins permisos calen per posar una càmera en un mirador, i de qui és cada mirador.
- Si ja tenen càmeres, dades o algú que pugui revisar els resultats.

## Més endavant

- **Reconeixement pel so**, per als ocells que no surten al pla. Idea del propietari (2026-12-24).
  - Models: [BirdNET+ 3.0.1](https://zenodo.org/records/24362980) (novembre de 2026) és Apache 2.0, i coneix 9.788
    ocells i 649 amfibis. Les versions 2.4 i anteriors no serveixen: la llicència és no comercial (RF-7).
    Perch 2 consta com a Apache 2.0 en còpies, però no s'ha pogut confirmar a la font oficial.
  - Ja funciona amb gravacions i vídeos pujats (RF-24). Una càmera en directe amb micròfon ja s'escolta (RF-25). Falta un
    micròfon sense càmera.
  - Un cant sol d'una espècie inesperada va a la cua fins que se sàpiga quant s'equivoca. El so no diu quants
    ocells hi ha ni on són.
  - Un micròfon també grava converses. El filtre d'ara no és prou bo per deixar-ne un de fix en un lloc on passi gent.
- Entrenar amb els repassos: les correccions de les persones són bones dades per millorar el model.
- **Altres zones, començant pel delta del Llobregat.** Idea del propietari (2026-12-24). El programa no depèn del lloc, però la
  llista d'espècies sí.
  - [x] La llista, de GBIF, amb les observacions per mes (docs/resultats.md, 31).
  - [x] Triar la zona a cada càmera (RF-33).
  - [x] Les tres invasores que ja hi són comunes es registren sense avisar.
  - [ ] Quan hi és cada ocell, com a l'Ebre: hi ha una llista patró del delta del Llobregat, de 2014.
- Presentar-ho a la Generalitat, si amb el Parc va bé.

## Decisions preses (2026-12-23)

Si més endavant cal, es migra a eines més potents.

| # | Pregunta | Decisió |
|---|---|---|
| 1 | Amb què es fa el front end? | React, TypeScript, Vite i Tailwind: ja se'n té experiència |
| 2 | Amb què es fa l'API? | FastAPI, perquè els models ja són en Python |
| 3 | Quina base de dades? | SQLite: un sol fitxer, sense servidor. PostgreSQL si algun dia hi ha moltes càmeres |
| 4 | Què es fa amb les persones? | Tapar-les sempre i no desar-ne cap retall |
| 5 | S'ha de poder obrir des del telèfon? | Sí, a la fase 3 i per una xarxa privada, no publicat a internet |

Totes aquestes eines tenen llicència permissiva o són de domini públic (RF-7).

## Regles que no canvien

- Cap actuació sobre un animal no es decideix només amb el model: sempre hi ha una persona.
- La ubicació de nius i d'espècies amenaçades no es publica.
- Cada canvi del model o dels filtres es torna a mesurar abans de donar-lo per bo.
