# Especificació: avisos d'espècies inesperades al delta de l'Ebre

Estat: **esborrany, pendent d'aprovar**. Data: 2026-12-23.

## Objectiu

A partir de fotos fetes al Delta, dir quins ocells hi surten i avisar quan una
espècie no és habitual en aquell lloc i època. Una persona revisa cada avís.

## Decisions

- **2026-12-23, propietari:** el projecte és per aprendre. Si més endavant la
  Generalitat o un altre organisme el vol aplicar al territori, s'ha de poder proposar.
- **2026-12-23, propietari:** només *inesperada* genera un avís immediat. *Dubtosa* va a
  una cua per revisar amb calma.
- **2026-12-23, propietari:** les espècies invasores vigilades avisen sempre, encara que
  ja siguin habituals al Delta.
- **2026-12-23, propietari:** s'hi afegeix el vídeo.
- **2026-12-23, propietari:** el projecte continua amb un front end professional, un motor per
  configurar els filtres d'objectes i, en el futur, càmeres fixes. L'ordre és al
  [full de ruta](full_de_ruta.md).
- **2026-12-23, propietari:** les persones es tapen sempre a tot el que es desa. Front end amb
  React, TypeScript, Vite i Tailwind; API amb FastAPI; SQLite; entrada des del telèfon per una
  xarxa privada. Si cal, més endavant es passa a eines més potents.
- **2026-12-23, propietari:** el disseny ha de ser modern i professional, sobretot on es defineixen
  els filtres, perquè cadascú pugui configurar les seves càmeres.
- **2026-12-24, propietari:** aprovat el disseny de les pantalles. Es programa.

## Fets (consultats a GBIF el 2026-12-23)

Zona: rectangle aproximat del Delta, amb una mica de mar i de terra endins.

| Dada | Valor |
|---|---|
| Espècies d'ocells amb observacions | 454 (377 des de 2016) |
| Observacions d'ocells amb imatge | 20.052, de 290 espècies |
| Espècies amb 100 observacions amb imatge o més | 56 |
| Observacions de mamífers amb imatge | 84 |
| Llicència d'aquestes observacions d'ocells | 92 % CC BY-NC, 7 % CC BY, 1 % CC0 |

- Hi ha poques fotos públiques de mamífers. No vol dir que n'hi hagi pocs al Delta.
- Les fotos CC BY-NC no permeten un ús comercial.
- La llicència de la foto pot ser més restrictiva que la de l'observació. Cal mirar
  sempre la de la foto: per això hi ha menys fotos lliures que observacions lliures.
- Algunes «imatges» són espectrogrames de cants, no fotos.

## Abast de la primera versió

**Hi entra:** ocells, fotos fixes, vídeos i gravacions de so ja fets, execució a l'ordinador.

**No hi entra, de moment:** càmeres en directe, web pública i insectes. Els animals que no són ocells
només es miren a les fotos (RF-23), però sí que s'escolten (RF-24).

## Requisits

- **RF-1** Trobar els ocells de cada foto i donar-ne la posició.
- **RF-2** Proposar una espècie per a cada ocell, amb la confiança del model.
- **RF-3** Comparar l'espècie amb `dades/ocells_delta.csv` i donar un resultat:
  - *habitual*: registrada sovint en aquella època;
  - *inesperada*: no registrada, o molt rara, al Delta;
  - *dubtosa*: el model no n'està prou segur;
  - *vigilada*: és a `dades/ocells_vigilats.csv` i no és dubtosa, sigui habitual o no.

  Una foto genera **avís** si algun ocell és *inesperada* o *vigilada*. Si no, va a la **cua de
  revisió** si algun ocell és *dubtosa*. Si la foto no té data i el resultat depèn del
  mes, també va a la cua.
- **RF-4** Desar els resultats en una taula, amb la foto i el retall de l'ocell.
- **RF-5** No descartar mai una espècie perquè no és a la llista del Delta.
- **RF-6** Guardar l'origen, l'autor i la llicència de cada foto pública.
- **RF-7** (proposat) Fer servir només codi i models amb llicència permissiva (MIT,
  Apache, BSD), sense components AGPL.
- **RF-8** (proposat) Poder repetir qualsevol mesurament o entrenament només amb fotos
  CC BY i CC0.
- **RF-9** En un vídeo, seguir cada ocell i decidir-ne l'espècie amb tots els fotogrames.
  Regla provisional: mitjana de la confiança que rep cada espècie. Un ocell que es veu menys de
  mig segon no avisa: va a la cua com a *dubtosa*, encara que l'espècie sigui vigilada.
- **RF-10** Ajustar els filtres en un panell gràfic, sense tocar el codi, i desar-los
  a cada càmera (RF-18). Els scripts fan servir els d'una càmera (`--camera`) o els d'un fitxer de `filtres/`. Filtres: una regla per tipus d'objecte (RF-12), zones amb nom,
  línia (només vídeo), seguretat de l'espècie, observacions per ser habitual, espècies
  que avisen sempre i espècies ignorades. Un objecte és a una zona si hi té el centre.
  Una espècie ignorada no avisa mai, ni que sigui del catàleg d'invasores.
- **RF-11** Una persona repassa els avisos i la cua: confirma l'espècie, la corregeix, diu
  que no és cap ocell o que no ho sap. En corregir-la es torna a decidir si avisa. Pot
  escriure una espècie que no és a cap llista. Es compta quants avisos calien de debò, i en quants casos el nom era bo:
  surt al Repàs i a cada anàlisi. Una resposta es pot canviar després, des de la seva anàlisi («Torna-ho a repassar»).
- **RF-12** Mirar altres objectes a més dels ocells: persona, bicicleta, cotxe, moto, camió,
  barca, gat, gos, cavall, ovella i vaca. Per defecte només es miren els ocells.
  - Cada tipus té una regla amb una acció: *avisa*, *registra* (surt a la taula i prou) o
    *ignora*. Els ocells s'*identifiquen* o s'*ignoren*.
  - La regla també diu la seguretat mínima, la mida mínima i màxima, en quines zones es mira i
    en quines no, els mesos, les hores i quants segons s'ha de veure en un vídeo.
  - Una zona exclosa guanya sempre. Les hores poden passar de mitjanit.
  - Si el mes o l'hora no se saben, aquell filtre no descarta res (com RF-5: davant del dubte,
    no es perd). D'un vídeo encara no se'n sap mai l'hora.
  - Si dues etiquetes cauen a la mateixa caixa, val la més segura. Un ocell no es perd mai per
    això: es manté encara que l'altra etiqueta sigui més segura.
- **RF-13** Tapar les persones als retalls i al vídeo que es desen, encara que cap regla no les
  miri. Una persona es pot registrar, però no avisa ni se'n desa cap retall. En un vídeo també
  es tapa on era un instant abans i després, per si el detector falla en algun fotograma. No és
  una garantia: una persona que el detector no vegi en cap moment no quedarà tapada.
- **RF-14** Desar totes les anàlisis en una base de dades comuna. Cada anàlisi guarda una còpia dels
  filtres, els models i les llistes d'espècies amb què s'ha fet: canviar un filtre després no
  modifica res del que ja hi ha. De cada foto se'n desa també la data, si la diu.
- **RF-15** Una API per pujar fotos i vídeos, seguir-ne el progrés, cancel·lar, consultar els
  resultats, repassar-los i editar filtres. Les anàlisis es fan d'una en una. Si una falla o es
  cancel·la, no en queda cap resultat a mitges. Un fitxer que no es pot obrir no atura la resta.
- **RF-16** Els fitxers pujats s'esborren quan l'anàlisi acaba, bé o malament: hi pot sortir gent
  sense tapar (RF-13). L'original el conserva qui l'ha pujat.
- **RF-17** El servidor només escolta dins d'aquest ordinador i rebutja les peticions que vinguin
  d'una altra web. Per obrir-lo des del telèfon, una xarxa privada (Tailscale) hi fa
  d'intermediària per HTTPS. Amb `--telefon`, el servidor li demana el nom d'aquest ordinador i
  rebutja qualsevol altre. Mai es publica a internet.
- **RF-18** Una càmera és un lloc que es vigila. Té un nom, els seus filtres i una foto del lloc.
  - La foto serveix per dibuixar-hi les zones i provar les regles. Es desa amb les persones tapades.
  - Abans de desar es veu què canviaria en aquella foto i per què. Ho diu el mateix motor que fa
    les anàlisis, no una còpia al navegador.
  - Canviar o esborrar una càmera no modifica les anàlisis que ja té fetes.
  - De moment les imatges es pugen a mà. El vídeo en directe és la fase 4.
- **RF-19** Les pantalles són Inici, Repàs, Càmeres, Anàlisis i Espècies. Han de servir a
  l'ordinador i al mòbil, amb teclat i sense dependre només del color. Els noms de les espècies
  surten en català, amb el nom científic al costat (`dades/noms_catalans.csv`).
- **RF-20** Per veure o canviar qualsevol dada cal entrar amb usuari i contrasenya, també des
  d'aquest ordinador.
  - Els usuaris es creen, es treuen i canvien de contrasenya des de la terminal
    (`scripts/usuaris.py`). No hi ha registre obert ni recuperació per correu.
  - Tots els usuaris poden fer el mateix.
  - Les contrasenyes tenen 12 caràcters o més i no es desen: se'n desa un resum (scrypt) del qual no
    es poden tornar a treure.
  - L'entrada dura 30 dies o fins que se surt. Canviar la contrasenya o treure l'usuari tanca
    totes les seves entrades.
  - Després de 5 errors amb un mateix nom, aquell nom ha d'esperar 15 minuts. El missatge no diu si
    l'usuari existeix.
- **RF-21** Una imatge de més de 1280 píxels es mira sencera i també per trossos, perquè no es perdin
  els ocells petits. Un ocell que surt en més d'un tros compta un sol cop, i una persona que queda
  tallada entre dos es tapa sencera.
- **RF-22** Repassar com un sol cas els ocells dubtosos que surten alhora: 5 o més a la mateixa foto o al
  mateix tram de 10 segons d'un vídeo, tinguin l'espècie proposada que tinguin. La resposta val per a tots
  els que no es treuen del grup, i sempre es poden repassar un per un. Un avís no entra mai en un grup, ni
  tampoc un ocell amb una espècie prou segura que és dubtós perquè s'ha vist poc (RF-9).
- **RF-23** Triar a cada càmera què mira: *ocells*, com fins ara, o *tots els animals* (ocells, amfibis,
  rèptils, mamífers, peixos, crustacis i cargols). Demanat pel propietari el 2026-12-24.
  - Tots els animals només es miren a les fotos: el detector que els troba és massa lent per al vídeo. Una
    càmera així no accepta vídeos.
  - Els ocells es decideixen igual que sempre (RF-3).
  - Els altres animals (proposat): avisen només si són al catàleg d'invasores, a les vigilades de la càmera
    o si són cranc blau, que no és al catàleg i el propietari vol que avisi (2026-12-24).
    Amb 10 observacions recents o més són *habituals*. Amb menys són *poc vistes* i van a la cua, no avisen:
    d'aquests animals se'n publiquen tan poques que no diuen si una espècie és rara. El mes no hi compta.
  - Tots els dubtosos d'una anàlisi es repassen com un sol cas si són 5 o més (RF-22), encara que siguin de
    fotos diferents: el detector veu animals a moltes fotos buides.
  - Una caixa que no s'assembla a cap animal conegut (cap nom arriba al 15 %) queda apuntada com a descartada.
  - Una caixa que ja és una persona, o un objecte amb la seva pròpia regla, no surt també com a animal.
- **RF-24** Reconèixer els animals pel so, a les gravacions i als vídeos. Demanat pel propietari el 2026-12-24:
  «si una au no sap segur si és aquell exemplar, que en fer el soroll l'ajudi a identificar-lo».
  Els detalls de sota són una proposta, per confirmar.
  - S'escolten ocells, amfibis i mamífers de la llista del Delta i les espècies vigilades, també a les càmeres
    que només miren ocells. Cada càmera ho pot apagar. Si la regla dels animals està apagada, no escolta.
  - De cada fitxer surt un resultat per espècie, amb el moment en què se sent més clar. Per sota del 25 % de
    seguretat no s'apunta. No diu quants animals hi ha ni on són.
  - Una espècie vigilada avisa encara que només se senti. Una d'inesperada que ningú no ha vist és *només
    sentida*: va a la cua, i no avisa fins que una persona ho confirma.
  - En un vídeo, el cant ajuda els ocells que amb la imatge sola serien dubtosos. Compta el que se sent des de 3
    segons abans de veure'l fins a 3 segons després. Només tria entre les espècies que la imatge ja proposa. El
    resultat diu sempre què deia la imatge sola.
  - Una espècie que el mateix vídeo ja ensenya prou bé no surt també com a sentida.
  - Per repassar-ho es desen 3 segons de so i el seu dibuix. No es desa cap tros on el model sent una persona, ni
    els del costat. **No és cap garantia:** una veu tapada per un cant fort li pot passar
    ([resultats.md](resultats.md), 21). Els vídeos amb les caixes dibuixades es desen sense so.
- **RF-25** Mirar una càmera connectada sense que ningú hi pugi res. És el que demana el propietari per a les càmeres
  fixes (2026-12-24). Els detalls de sota són una proposta, per confirmar.
  - Es posa l'adreça de la càmera (RTSP o HTTP) en afegir-la o a la seva pantalla. En afegir-la, no es connecta fins que
    s'ha triat què vigilar. Es fan servir les regles, zones i horari d'aquella càmera.
  - Es rep el vídeo tota l'estona, però se'n mira un tros de 20 segons cada cop: el següent es grava quan l'anterior ja
    està analitzat. La pantalla diu quina part s'ha mirat. **El que passa entremig no es veu.**
  - Si la càmera es talla, es diu i es torna a provar sol, com a molt cada minut.
  - Els trossos sense tapar s'esborren en acabar (RF-16). Si no hi surt res, no en queda res. El vídeo amb les caixes
    només es guarda si hi ha un avís o alguna cosa per confirmar, i 30 dies. Els retalls i els resultats no s'esborren sols.
  - La primera imatge fa de foto del lloc, i es pot renovar.
  - Només mira ocells i objectes, no tots els animals: és el límit del vídeo (RF-23).
  - L'adreça es desa sense xifrar a la base de dades d'aquest ordinador. L'aplicació no torna a ensenyar mai la contrasenya.
- **RF-26** No repetir el mateix animal a cada tros d'una càmera en directe. Demanat pel propietari el 2026-12-24. Els
  temps són una proposta, per confirmar.
  - Si surt la mateixa espècie amb el mateix resultat a la mateixa càmera, és el cas d'abans: no torna a sortir, i s'hi
    apunta en quants trossos més s'ha vist i l'últim cop.
  - El cas es tanca quan fa 10 minuts que no s'ha vist. També al cap d'una hora, encara que continuï al davant.
  - Si una espècie dubtosa passa a ser segura, o a avisar, surt com a cas nou.
  - Val encara que ja s'hagi repassat: si algú ha dit que no era cap ocell, no torna a preguntar-ho fins al cap de l'hora.
  - No distingeix un individu d'un altre. **Si mentrestant n'arriba un altre de la mateixa espècie, no surt**: només es veu
    que l'espècie continua allà.
  - Els fitxers pujats no canvien: hi surt tot.
- **RF-27** Rebre els avisos al telèfon, encara que l'aplicació hi estigui tancada. Demanat pel propietari el 2026-12-24.
  - Cadascú l'activa a cada aparell, a la pantalla del seu compte, i n'hi pot enviar un de prova.
  - Només avisa el que avisa a l'aplicació (RF-3, RF-12), i no el que va a la cua. Un sol avís per anàlisi, que porta al
    seu repàs. En directe, només el que és nou (RF-26).
  - Fa servir els avisos del navegador: passen per Google, Apple, Mozilla o Microsoft. El text hi va xifrat i només el pot
    llegir l'aparell. El servei sí que sap que aquell aparell rep avisos, i quan. No hi va cap imatge.
  - Si no hi ha internet, ho torna a provar tres cops en uns minuts, i després es perd: el cas queda igualment al Repàs.
  - En sortir del compte l'aparell deixa de rebre'n. En canviar la contrasenya, tots els de l'usuari.
- **RF-28** Avisar quan una càmera en directe deixa de veure-hi, i quan torna a anar bé. Demanat pel propietari el 2026-12-24.
  - Sense connexió durant 10 minuts; la imatge s'ha mogut, durant 10; no es reconeix el lloc, s'hi veu borrós o no s'hi veu
    res, durant 30. Un sol avís per problema, al telèfon (RF-27) i a la pantalla.
  - Es compara amb la foto del lloc i amb el que es veia a la mateixa hora. «Renova la foto del lloc» diu que ara és així.
  - Només jutja la imatge de dia. No nota gotes o teranyines que en tapen una part, i no serveix per a una càmera que gira.
  - Si l'ordinador està apagat o sense internet, no pot avisar.
- **RF-29** Una prova en viu amb la càmera del telèfon o de l'ordinador, que digui tot el que coneix: persones, animals i
  objectes. Demanat pel propietari el 2026-12-24.
  - Les imatges van a aquest ordinador, es miren i no es desen. No avisa ningú.
  - Es poden triar les regles d'una càmera: es veuen les seves zones i, de cada cosa, si avisaria, si aniria a la cua o per què
    no compta. Un canvi desat a les regles es nota a la imatge següent. Els segons mínims i la línia no s'hi comproven.
  - D'entrada busca aus, i es pot triar què més (RF-42). De cada objecte en diu què és. Surten de
    `dades/objectes.csv`: per ampliar-ho només cal afegir-hi files. Demanat pel propietari el 2026-12-24.
- **RF-31** Convidats per a la prova en viu, per provar-la amb més càmeres. Demanat pel propietari el 2026-12-24. Els detalls són
  una proposta, per confirmar.
  - S'hi entra amb un enllaç, sense contrasenya, que val 1, 7 o 30 dies i per a 10 aparells. Qui l'ha creat el pot treure, i
    llavors els que hi havien entrat queden fora.
  - Un convidat només pot fer la prova en viu, sense les regles de cap càmera, veure les fitxes, tenir la seva col·lecció (RF-37) i proposar coses noves (RF-36). Tota la resta li queda tancada, també el que
    s'hi afegeixi més endavant.
  - Abans d'entrar se li diu que les imatges van a l'ordinador de qui convida i que no es desen, menys la foto d'una cosa nova si
    la vol desar.
  - L'aplicació continua sense publicar-se a internet (RF-20).
- **RF-32** Protegir l'aplicació de qui hi pugui arribar sense haver entrat, o com a convidat. Demanat pel propietari el
  2026-12-24. El que s'ha revisat i arreglat és a docs/resultats.md, 30.
- **RF-33** Cada càmera diu si és al delta de l'Ebre o al del Llobregat, i es compara amb les espècies d'allà. Demanat pel
  propietari el 2026-12-24.
  - Una càmera que no ho diu és a l'Ebre. El canvi val per a les anàlisis noves.
  - Els noms que es poden proposar són els dels dos llocs. Així, un ocell propi de l'altre delta es reconeix i surt com a inesperat.
  - Les invasores avisen sempre. Al Llobregat n'hi ha tres que ja hi són comunes (bec de corall senegalès, cotorreta de pit
    gris i cotorra de Kramer): allà es registren sense avisar, si la càmera no les té a «Avisen sempre».
- **RF-34** Dir de cada animal d'on és (autòctona, introduïda o invasora), quan és al delta de l'Ebre (tot l'any, a l'estiu,
  a l'hivern, de pas o molt de tant en tant) i si és gregària. Demanat pel propietari el 2026-12-24.
  - Surt de documents publicats, que es diuen a docs/resultats.md, 33. El que cap document no diu queda en blanc.
  - A la prova en viu cada grup té un color i es pot amagar. Si no se n'està segur de l'espècie, no es diu cap grup.
  - Del delta del Llobregat no se sap quan hi són: només es diu d'on són i com viuen.
- **RF-35** Una fitxa per a cada espècie: com és, on viu, què menja, com cria, mida, quan s'observa i una foto. Demanat pel
  propietari el 2026-12-25.
  - S'obre tocant un animal a la prova en viu o a Espècies. També la veuen els convidats.
  - El text i les fotos són lliures i a cada fitxa hi diu de qui són. El que no se sap no s'hi posa.
  - Si no se n'està segur, s'ensenyen les tres espècies més probables i no una de sola.
- **RF-36** Afegir des de l'aplicació el que encara no coneix, i filtres des de la prova en viu. Demanat pel propietari el
  2026-12-25. Els detalls són una proposta, per confirmar.
  - Els animals, les plantes i els objectes van separats: en afegir-los, a les llistes, als filtres i a les regles de les càmeres.
  - Un animal amb el nom científic es pot reconèixer de seguida. Un objecte es busca a la prova en viu pel nom en anglès. Una
    planta amb el nom científic es reconeix a la prova en viu.
  - Un animal afegit no avisa si no es demana.
  - Es pot desar la foto del tros marcat, amb la gent tapada (RF-13). Encara no serveix perquè el model n'aprengui.
  - Un convidat pot proposar coses, fins a 20 esperant. No es busquen fins que un usuari les accepta.
  - Des de la prova en viu es pot dir a una càmera que avisi d'una cosa o que no li interessa.
- **RF-37** Una col·lecció amb els animals i les plantes que cadascú ha vist. Forma part de la idea del propietari d'una guia de butxaca, del
  2026-12-24. Els detalls són una proposta, per confirmar.
  - Els animals es desen sols (RF-40). També es pot fer a mà, tocant-los a la prova en viu, i les plantes només així. Si l'aplicació
    no n'està segura, primer cal triar quin és.
  - De cada animal se'n guarda el primer dia, l'últim, quants dies s'ha vist i, si es vol, la foto, amb la gent tapada (RF-13).
  - No es guarda on era, per no assenyalar on hi ha espècies amenaçades.
  - És de cada usuari: no la veuen els altres, no compta com a observació ni avisa ningú. Si s'esborra l'usuari, s'esborra.
  - Compara el que es té amb el que s'observa a cada delta i proposa què es pot buscar aquest mes. No proposa espècies invasores.
  - Els convidats també en tenen, demanat pel propietari el 2026-12-25. És de cada navegador, no de l'enllaç, que el fan servir
    uns quants. Si es torna a entrar amb una altra invitació, es retroba. S'esborra 90 dies després de l'últim cop, i el convidat la pot
    esborrar quan vulgui. Hi caben 100 col·leccions de convidats, de 300 animals cada una.
  - A la llista surt la foto de la fitxa (RF-35), demanat pel propietari el 2026-12-27: «Vull que els animals que registres tinguen la
    foto de Viquipèdia per defecte». La de qui l'ha vist es veu en obrir-lo, i a la llista només si la fitxa no en té.
- **RF-38** Les espècies aquàtiques de fora. Demanat pel propietari el 2026-12-25: «el pes és meneja molt més cap a espècies
  aquàtiques, fes un recull d'aquestes, afegeix-les i fem proves».
  - Un recull de peixos, crustacis, mol·luscs, meduses, amfibis, tortugues, mamífers, plantes i algues de fora, amb qui les hi té
    per introduïdes o invasores i si s'han observat al Delta: [invasores_aquatiques.md](invasores_aquatiques.md).
  - Avisen les del catàleg espanyol, les de la llista de la Unió Europea i el cranc blau. Les que només són al catàleg català es
    reconeixen i es marquen, però no avisen: és una proposta, per confirmar.
  - Les plantes i les algues es reconeixen a la prova en viu, comparades amb les de la zona. Les càmeres encara no en miren.
- **RF-39** Que a la prova en viu surtin més coses. Des del 2026-12-27 cal triar «Objectes» o «Tot» (RF-42). Demanat pel propietari el 2026-12-25. Els detalls són una
  proposta, per confirmar.
  - Cada imatge busca el més corrent i una part de la resta, per torns. El que troba un torn es recorda mentre la càmera mira el
    mateix. Els convidats també ho tenen.
- **RF-40** Que a cada usuari i a cada convidat se li vagin desant els ocells que descobreix. Demanat pel propietari el 2026-12-27.
  Els detalls són una proposta, per confirmar.
  - Passa sol a la prova en viu, i val per a tots els animals, no només els ocells. Va a la col·lecció de cadascú (RF-37), a la base de
    dades: la d'un usuari la troba a tots els seus aparells, i la d'un convidat, al mateix navegador.
  - Cal que l'espècie surti amb un 80 % o més en dues imatges en 20 segons. El que les regles de la càmera triada descarten no es desa.
  - L'animal ha de fer 48 píxels de llarg o més a la imatge: si és més petit, el nom falla massa (docs/resultats.md, 37). S'avisa que es
    veu massa petit.
  - Es guarda el dia i, el primer cop, una foto amb la gent tapada. Si aquell cop no es pot fer la foto, es torna a provar.
  - S'avisa del que és nou i es pot treure amb un toc. El que s'ha tret no torna fins que es torna a obrir la pantalla.
  - Es pot desactivar a cada aparell. Als convidats se'ls diu abans d'entrar.
- **RF-41** Zoom a la prova en viu. Demanat pel propietari el 2026-12-27: «que es pugue fer zoom a la càmera quan enfoco alguna au».
  Els detalls són una proposta, per confirmar.
  - Amb dos dits sobre la imatge, o amb els botons − i +. Tocar el número torna a la mida normal.
  - Primer es mou l'objectiu de l'aparell, si el navegador ho permet. La resta es fa retallant el mig de la imatge, fins a 4 cops més.
  - Es reconeix i es desa el que es veu a la pantalla, no la imatge sencera.
- **RF-42** A la prova en viu, d'entrada només aus. Demanat pel propietari el 2026-12-27: «Fica per defecte les aus i al seleccionador que
  deixi triar també les plantes, vehicles, objectes etc...». Els detalls són una proposta, per confirmar.
  - Es poden triar unes quantes alhora: aus, altres animals, plantes i algues, vehicles, objectes, persones, o tot. Sempre n'hi ha una
    de triada, i cada cop que s'obre la pantalla torna a ser aus.
  - Només s'ensenya i es desa a la col·lecció el que s'ha triat. Dels objectes es pot triar un sol grup, com la roba o les eines.
  - Amb les regles d'una càmera no es tria: ja diuen què miren.
- **RF-43** Eliminar el que no es vol del que ha trobat una anàlisi. Demanat pel propietari el 2026-12-27: «fes que es puguen eliminar els
  que no vulgue l'usuari». Els detalls són una proposta, per confirmar.
  - A la pantalla d'una anàlisi, i a la fitxa que s'obre des d'«Espècies», se'n trien uns quants o tots i s'eliminen de cop. També es pot
    eliminar una anàlisi sencera, si ja s'ha acabat.
  - Es demana abans i no es pot desfer: se n'esborren els resultats i els retalls, i de tota una anàlisi, també els vídeos. Si és una
    carpeta importada dels scripts, els seus fitxers no es toquen.
  - El que s'ha eliminat deixa de comptar per a tothom. Al vídeo de l'anàlisi, si no s'elimina sencera, encara s'hi veu el requadre.
  - Ho pot fer qualsevol usuari. Els convidats no.
  - A «Espècies» i a l'inici surt la foto de la fitxa (RF-35). A l'anàlisi i al repàs surt el retall, que és el que s'ha de jutjar.
- **RF-44** La mida de cada au, en quatre grups. Demanat pel propietari el 2026-12-28. Els límits són una proposta, per confirmar.
  - Pel pes: molt petita, fins a 30 g; petita, fins a 200 g; mitjana, fins a 1 kg; gran, d'1 kg en amunt. La llargada enganya, perquè
    compta la cua i el coll. És la mida de l'espècie, no la de l'animal que es veu.
  - Es llegeix a la descripció de cada au i s'hi pot filtrar a la prova en viu i a «Espècies». Si no se'n sap el pes, no se'n diu cap.
- **RF-45** Els hàbits de cada au. Demanat pel propietari el 2026-12-28.
  - Si va de dia, al capvespre o de nit, i on busca el menjar: a l'aigua, a terra, entre la vegetació o volant. Pot ser a més d'un lloc.
  - Es llegeix i s'hi pot filtrar als mateixos llocs que la mida. El que cap font no diu queda en blanc.
- **RF-46** Més zoom, més qualitat i requadres fluids a la prova en viu. Demanat pel propietari el 2026-12-28: «La cámara segueix sense
  agafar el zoom que té el meu dispositiu, es veu amb pitjor qualitat, i segueix detectant el filtre a 1-2 fps, es podria augmentar a 24?»
  Els detalls són una proposta, per confirmar.
  - Es demana la càmera en 4K i amb permís per moure l'objectiu. Si l'aparell no arriba a 20 imatges per segon, es baixa a 1.920 x 1.080.
  - Si el navegador deixa triar entre uns quants objectius de darrere, es poden triar.
  - Els requadres segueixen el que marquen a cada imatge de la càmera, al mateix telèfon. Reconèixer què és continua sent cosa de
    l'ordinador, unes quantes vegades per segon.
  - «Foto amb la càmera del telèfon» obre l'aplicació de càmera de l'aparell, amb tot el seu zoom, i diu què hi ha a la foto. No es desa sola.
  - «Dades de la càmera» diu la mida de la imatge, fins on arriba l'objectiu i quant triga cada resposta.
  - Per desar un animal sol, les dues imatges han d'estar separades 0,4 segons o més.
- **RF-47** Mascle o femella, adult o jove, i plomatge d'estiu o d'hivern, a la prova en viu i a la foto. Demanat pel propietari el 2026-12-28 i el
  2026-12-29. Els detalls són una proposta, per confirmar.
  - Només de les 16 espècies que van passar la prova amb fotos (docs/resultats.md, 42), i només una cosa de cada una. De la resta d'aus es diu que
    no se sap.
  - Surt darrere del nom: «Merla comuna · mascle». Cal que l'espècie sigui segura (70 %), que l'au faci 48 píxels o més i que la regla en sigui
    segura al 80 %. En viu, a més, ho han de dir dues imatges de la mateixa au i hi han d'estar d'acord vuit de cada deu.
  - Quan diu femella, avisa que un de jove o un mascle que muda la ploma s'hi pot assemblar molt.
  - No es desa enlloc, i les càmeres i les anàlisis encara no ho diuen.
- **RF-48** Escoltar els animals amb el micròfon del telèfon, a la prova en viu, encara que hi hagi vent o soroll de fons. Demanat pel propietari el
  2026-12-29. Els detalls són una proposta, per confirmar.
  - Es pot escoltar amb la càmera engegada o sense. Coneix els ocells, amfibis i mamífers de la llista de l'Ebre i els vigilats que coneix BirdNET+.
  - Escolta tota l'estona, a trossos de 3 segons que comencen cada segon. Diu un animal si un tros n'està segur al 50 %, o si dos trossos dels últims 15
    segons ho estan al 25 %. Si només és això segon, diu «Potser» i que el nom pot fallar. Es queda a la llista dos minuts des de l'últim cop que se sent.
  - El so no es neteja abans de mirar-lo, i es demana al navegador que apagui la seva cancel·lació de soroll: totes dues coses fan que se sentin menys
    animals (docs/resultats.md, 44).
  - Avisa si no arriba cap so, i si arriba retallat, com quan el vent bufa al micròfon.
  - Si un ocell que es veu també se sent, ho diu al costat. No en canvia el nom: el que canta pot ser un altre.
  - No es desa cap so ni cap resultat, i no s'avisa ningú. El so sí que s'envia a l'ordinador que el reconeix, amb el que es parli a prop, i la
    pantalla ho diu. A la col·lecció, el que se sent només s'hi afegeix a mà.
- **RF-49** Que la prova en viu no s'inventi animals i, quan dubti, deixi triar. Demanat pel propietari el 2026-12-29: «Poder triar entre les
  especies mes similars pot ajudar, encara que moltes vegades s'inventa animals depenent iluminacio i zoom». Els detalls són una proposta, per confirmar.
  - De cada animal o planta es fa la mitjana del que n'han dit les últimes 8 imatges. Un nom només es dona per segur (70 %) si en porta almenys dues,
    separades 0,4 segons. El que no surt almenys en dues de quatre imatges seguides no s'ensenya.
  - Si no n'està segur, el requadre no diu cap espècie: «Ocell per confirmar». A sota diu entre quines dubta, tres com a molt.
  - En tocar-lo, les espècies surten de costat amb foto, mida, pes i com són, i en tria una qui ho mira. Triar-la en deixa veure la fitxa i desar-la.
    No canvia el que reconeix el model.
  - No toca les regles d'una càmera, que jutgen cada imatge, ni les anàlisis. Una foto feta amb la càmera del telèfon és una imatge sola: també diu
    «per confirmar» i deixa triar, però no pot fer cap mitjana.
  - Un animal que només troba el detector lent, i que no s'assembla a cap espècie, no s'ensenya: gairebé sempre és un objecte.
- **RF-50** Un mapa del Delta amb els punts que tenen càmera i els animals que s'hi han trobat. Demanat pel propietari el 2026-12-29, i començat
  el 2026-12-30 amb un primer punt de prova, l'àtic, «sense dir on és». Els detalls són una proposta, per confirmar.
  - Un punt el posa qui ha entrat, tocant el mapa. Es pot desar el lloc exacte o **només la zona**, que és el que surt triat: un quadre de 3,3 per 3,4
    quilòmetres. D'una zona, l'ordinador no en desa el lloc exacte.
  - En tocar un punt surten les espècies trobades avui, en 7 dies o en 30, amb la foto de la fitxa. Els retalls de la càmera no hi surten.
  - No hi surten les dubtoses, ni les que avisen, com les invasores, si ningú no les ha confirmat.
  - De les amenaçades a tot el món, i de les que no se sap si ho són, no es diu el dia. Per això no surten a «Avui».
  - Els convidats no el veuen: falta la llista de Catalunya, o la del Parc, de les espècies que no s'han d'ensenyar.
  - Decidit el 2026-12-30, per fer: el que veu una càmera del mapa compta, des de casa, com a «vist per càmera». Només és «descobert» a prop del
    mirador; el telèfon demana la ubicació i no es desa.
  - El dibuix és d'OpenStreetMap i va dins de l'aplicació: obrir el mapa no envia res a ningú. No hi caben les càmeres del Llobregat.
- **RF-51** Que una càmera que gira i fa zoom recorri tot el paisatge i s'acosti per reconèixer els animals petits. Demanat pel propietari el
  2026-12-29. Els detalls són una proposta, per confirmar. **De moment tot el camí va amb una càmera
  simulada**: decidir cap on mirar (`fauna/recorregut.py`), moure-la per ONVIF (`fauna/ptz.py`), agafar-ne la imatge del vídeo (`fauna/video.py`), i mirar-la i
  desar el que hi ha (`fauna/guaita.py`). S'engega des de la pantalla de la càmera (`fauna/ronda.py`). No s'ha provat amb cap càmera de veritat.
  - El terra es recorre per franges. Cada una, amb el zoom que fa que un ocell de 30 cm hi faci almenys 24 píxels.
  - Si hi ha alguna cosa que podria ser un animal i no se sap quin, s'hi acosta fins que faci 160 píxels, si el zoom hi arriba, i després
    continua on era.
  - Un nom es dona per bo amb un 80 % o més i 48 píxels o més, com per desar sol el que es veu amb el telèfon. Si no, s'hi acosta. Si és una planta amb
    un 50 % o més, no s'hi acosta. De les persones no en diu res.
  - No torna a acostar-se al mateix lloc fins al cap de 10 minuts.
  - No agafa la imatge fins que el vídeo ha canviat des de l'ordre de moure's i després està quiet, perquè el vídeo arriba tard. Si al cap de 5 segons no
    ha canviat, la dona per bona, i si no s'atura, se la salta.
  - El que troba es desa com una observació més d'aquella càmera, amb els seus filtres, la gent tapada i els mateixos avisos. El que de prop continua
    sent dubtós, o no es pot veure millor, va a Repàs si fa 48 píxels o més; si en fa menys, no es desa.
  - Si no s'ha mogut de lloc, la mateixa espècie no es torna a desar fins al cap d'una hora. Un dubte, tampoc, on ja s'havia desat alguna cosa. Si un dubte
    passa a tenir nom segur, sí. Un dubte que encara espera a Repàs, com una pedra que no es mou, no s'hi torna a posar; i si una persona diu que no és cap animal, no es
    torna a preguntar per aquell lloc en 24 hores. En reiniciar l'aplicació això s'oblida. La mateixa espècie en un altre lloc abans de 10 minuts compta com una repetició (RF-26).
  - Fora de l'horari o dels mesos de la càmera no mira. Si la càmera no contesta, ho torna a provar al cap de 30 segons.
  - Hi pot haver zones vetades, com la casa d'un veí: cap mirada no en pot agafar ni un tros.
  - Per preparar-la, es mou a mà des de l'aplicació i, veient la imatge, es diu «Comença aquí», «Acaba aquí» o «No miris mai aquí». Es desa de seguida. Aquesta
    imatge no es desa ni es tapa, i els convidats no hi arriben. Mentre recorre el paisatge no es pot moure a mà.
  - Desar la configuració no la fa moure: s'ha d'engegar. Desconnectar-la l'atura. Si es tanca l'aplicació mentre recorre, continua sola en tornar-la a obrir.
  - Mentre recorre, no s'analitza el vídeo a trossos (RF-25) ni s'escolta el so, i les zones i la línia dibuixades a la foto no hi compten. Pot buscar tots els animals.
  - La pantalla diu per quin lloc va i quant ha durat l'última volta. Si no contesta, no arriba vídeo o no arriba on se li demana, ho diu.
  - La contrasenya de la càmera no viatja en clar, i només s'envia a l'adreça que s'ha escrit. No es torna a ensenyar, i si es canvia l'adreça o l'usuari s'ha
    de tornar a escriure.
- **RF-30** No enviar a Repàs el que no és un ocell. Demanat pel propietari el 2026-12-24, després de provar-ho amb un vídeo
  seu. Un ocell dubtós es torna a mirar de prop, si el retall és prou gros, i es descarta si no ho sembla o si queda tapat.
  Els límits són una proposta (docs/resultats.md, 29).

- **RF-52** Que la prova en viu serveixi al camp, amb dades mòbils i poca cobertura. Ve de la sortida a la reserva que prepara el propietari
  (2026-12-30). Els detalls són una proposta, per confirmar.
  - «Estalvia dades mòbils» envia una imatge per segon, en WebP si el telèfon en sap fer. D'entrada està desactivat, i cada aparell ho recorda. Si la xarxa
    va lenta, la pantalla ho proposa.
  - A «Dades de la càmera» es diu quants MB d'imatges s'han enviat des que s'ha obert la pantalla.
  - Una petició penjada es talla al cap de 20 segons i es torna a provar. El primer cop s'esperen 150, perquè es carreguen els models.
  - Si una foto feta amb la càmera del telèfon no es pot enviar, es pot tornar a provar o desar al telèfon.
  - Sense cobertura no es reconeix res: els models són a l'ordinador.
- **RF-53** Fer una foto sense sortir de la prova en viu i mirar-la quieta, per a les aus que es mouen. Demanat pel propietari el 2026-12-30. Els
  detalls són una proposta, per confirmar.
  - El botó rodó fa 5 fotos seguides, en uns 0,3 segons, i mira la més nítida. Es poden veure totes i tocar-ne una altra: es mira de nou.
  - La nitidesa es compara a l'animal més gran que es veu o, si no se'n veu cap, al mig de la imatge.
  - La foto és el que es veu a la pantalla, amb el zoom que hi hagi, i fa 1.920 píxels de llarg com a molt.
  - Mentre es mira la foto, la prova en viu s'atura. En tancar-la, continua.
  - Es pot fer sense cobertura, i tornar-ho a provar després. No es desa sola: hi ha «Desa la foto al telèfon», també a les de la càmera del telèfon. La
    miniatura torna a obrir l'última feta aquí; en sortir de la pantalla es perd.
  - No es demana la foto a la càmera (`takePhoto`), que dona més píxels però triga: l'au ja no hi seria. Per a això hi ha «Foto amb la càmera del telèfon».
- **RF-54** La càmera de la prova en viu, amb els botons com a l'aplicació de càmera d'un telèfon. Demanat pel propietari el 2026-12-31, perquè el botó de fer
  la foto era incòmode i no quedava bé amb els del zoom. Els detalls són una proposta, per confirmar.
  - A baix, a l'abast del dit gros: l'última foto, el botó de fer-ne una, al mig, i el canvi entre la càmera de davant i la de darrere. A dalt: atura, llum i objectiu, si n'hi ha.
  - El zoom va a sobre del botó, amb salts: 1, 2, 5, 10 i 20, fins on arribi la càmera. Arrossegant el dit de costat s'ajusta. Substitueix − i +.
  - Amb pantalla tàctil s'obre a pantalla completa. Els noms del que es veu surten a sobre de la imatge i es poden tocar. Amb la tecla d'enrere o el botó de reduir es torna a la pàgina, amb la càmera engegada.
  - Amb el telèfon girat, els botons van als costats i la imatge ocupa tota l'alçada.
  - No s'enganya amb l'enquadrament: es veu la imatge sencera, que és la que es reconeix, encara que quedin franges negres.
- **RF-55** Dir quants ocells de la mateixa espècie hi ha alhora. Els detalls són una proposta, per confirmar.
  - Sempre com a mínim: «Com a mínim 4 alhora». En un grup gran, o si són petits, se'n perden ([resultats.md](resultats.md), 57). Si n'hi ha un de sol no es diu res.
  - En una foto compten els de la mateixa espècie, si el model n'està prou segur i el detector els veu amb un 40 % de seguretat o més. En un vídeo, el màxim que s'aguanta un segon.
  - Surt a l'anàlisi, al repàs i a la llista d'espècies, on és el màxim que se n'ha vist mai o en aquell període.
  - En una càmera en directe, si n'arriben més mentre el cas és obert (RF-26), el número del cas puja. No torna a avisar.
  - Els animals que no són ocells no es compten: el seu detector no s'ha mesurat per a això.
  - El que ja s'havia analitzat abans no té número.
- **RF-56** Aprofitar tota la resolució de la càmera del telèfon. Demanat pel propietari l'1 de gener de 2027: la seva foto amb zoom ×5 es veia molt millor
  amb l'aplicació del telèfon que amb la nostra. Els detalls són una proposta, per confirmar.
  - Al visor, el botó del telèfon obre l'aplicació de càmera de l'aparell, amb els seus objectius i el seu processament. En tornar es diu què hi ha a la foto.
    Si no se'n fa cap, la càmera del visor es torna a engegar com estava.
  - La foto s'envia amb 4.096 píxels de llarg com a molt, i no 1.920. No s'envia on s'ha fet, encara que el telèfon ho hagi apuntat a la foto.
  - Les fotos es miren a trossos, com a les anàlisis, també les del botó rodó. Se'n diu l'espècie dels 30 animals més grans. Les imatges del vídeo es miren com fins ara.
  - Amb «Estalvia dades mòbils» la foto va en WebP, que pesa menys. Sencera només viatja un cop, encara que s'hi busquin objectes de tot.
  - Un navegador no pot fer servir el processament de la càmera dins de la nostra pantalla: per això s'obre l'aplicació del telèfon. El zoom s'hi ha de tornar a posar.
- **RF-57** Que la prova en viu aguanti molts telèfons alhora. Demanat pel propietari l'1 de gener de 2027 («proves d'estrès simulant diversos
  dispositius simultàniament»). Els detalls són una proposta, per confirmar.
  - Tres imatges fan servir els models alhora, i la resta s'espera per ordre d'arribada. Els usuaris i els convidats fan cues a part, i quan
    queda un lloc passen un de cada: ningú deixa l'altre sense resposta. Amb el so és igual, de dos en dos.
  - Cap convidat és rebutjat perquè n'hi hagi d'altres, com passava abans del cinquè. Només si ja n'hi ha 60 esperant a la seva cua.
  - Mentre es mira o s'espera, la resta de l'aplicació continua responent.
  - Si qui la demanava ja se n'ha anat, la imatge no es mira.

- **RF-58** Que ni els reflexos ni les taques omplin Repàs. Demanat pel propietari l'1 de gener de 2027. Els detalls són una proposta, per confirmar.
  - En un vídeo, el reflex d'un ocell a l'aigua no és un altre ocell: no rep número, no es compta i no va a Repàs. És a sota de l'ocell i n'és la còpia cap per avall.
  - Un ocell de veritat que passa per davant d'un reflex es queda.
  - En un vídeo, un dubte de menys de 32 píxels no va a Repàs: una persona tampoc en sabria dir res.
  - Un dubte que és igual per dalt que per baix, com una illeta de fang o una canya amb el seu reflex, tampoc hi va. Val per a les fotos, els vídeos i les càmeres.
  - El que té un nom segur no es perd per petit: avisa com sempre, o va a Repàs si només s'ha vist un moment.
  - Encara surten com un ocell més els reflexos de les fotos, i els dels vídeos on només es veu una part de l'ocell, com el cap d'un ànec que neda.
- **RF-59** Que dos ocells que es toquen no avisin d'una espècie que no hi és. Demanat pel propietari el 2 de gener de 2027. Els detalls són una proposta, per confirmar.
  - En un vídeo, una espècie inesperada només avisa si algun ocell que no en toqui cap altre, al mateix vídeo, també té aquest nom prou segur. Pot ser el mateix ocell en un altre moment.
  - Si no, va a Repàs. No es perd mai.
  - Les vigilades avisen sempre, es toquin o no.
  - Si el nom l'ha confirmat el cant, avisa igualment.
  - A les fotos no s'hi fa res: no hi ha cap altre moment per comparar.

## Com sabrem si funciona

Prova principal, **simular una arribada**: barrejar fotos d'espècies habituals amb
fotos d'ibis sagrat (*Threskiornis aethiopicus*) fetes en altres llocs. Al Delta té
9 observacions a GBIF i cap des de 2016, i al món n'hi ha unes 2.000 amb imatge i
llicència CC BY o CC0 (no totes les fotos ho són).

- **CA-1** Percentatge de fotos d'ibis sagrat que generen avís. S'hi compta a part quantes
  no generen avís ni van a la cua: són les que es perden del tot.
- **CA-2** Percentatge de fotos d'ocells habituals que generen un avís fals.
- **CA-3** Encert d'espècie, separat per espècie i no només la mitjana.
- **CA-4** Percentatge de fotos d'ocells habituals que van a la cua: és la feina de revisió.

Els llindars d'acceptació es fixen després del primer mesurament, no abans.

## Riscos

- Les fotos de GBIF són sovint primers plans fets per persones. Una càmera fixa veu
  ocells petits, lluny i amuntegats, i l'encert pot baixar molt.
- La llista reflecteix on i quan miren els observadors, no només on hi ha ocells.
- Un model pot haver vist aquestes mateixes fotos quan es va entrenar, i això
  inflaria els resultats.
- Una espècie pot tenir noms científics diferents segons la font (per exemple
  *Larus audouinii* i *Ichthyaetus audouinii*). Si no s'unifiquen, hi haurà avisos falsos.
- La ubicació de nius i d'espècies amenaçades no s'ha de publicar.

## Proposta tècnica (recomanacions, no decisions)

- Detector: RF-DETR Medium (Apache 2.0) amb la classe «ocell», ja provat. Alternativa: MegaDetector v6 en variant
  MIT o Apache. El paquet PytorchWildlife instal·la `ultralytics`, que és AGPL: si es
  tria MegaDetector, cal carregar-lo sense aquest paquet (RF-7).
- Espècie: BioCLIP 2 (MIT), ja provat, amb la llista del Delta més
  `dades/ocells_vigilats.csv`: els ocells del catàleg espanyol d'exòtiques invasores
  ([RD 630/2013](https://www.boe.es/buscar/act.php?id=BOE-A-2013-8565)).
- `supervision` per dibuixar i `trackers` (ByteTrack, Apache 2.0) per al seguiment.
- Sense entrenar res fins a tenir el primer mesurament.

## Preguntes obertes

1. A partir de quantes observacions una espècie és *habitual*? Amb més de 10 des de
   2016 en són 297; amb més de 100, 203.
   El codi fa servir un mínim de 10 com a valor provisional.
2. Més endavant, d'on sortiran les imatges reals: càmera pròpia, càmeres públiques o
   un acord amb el Parc Natural?
   Resposta del propietari (2026-12-29): primer una càmera al seu àtic i, a futur, càmeres als miradors del Parc ([miradors.md](miradors.md)).
