# Càmeres als miradors i el mapa

Idea del propietari (2026-12-29): una pokédex per a tothom i, més endavant, un servidor i unes quantes càmeres als miradors del
Parc Natural. Les càmeres han de recórrer tot el paisatge i acostar-se per trobar també les espècies petites. Qui fa servir
l'aplicació ha de veure en un mapa, a l'estil de «Pokémon GO», quins ocells detecta cada punt.

Encara no s'ha comprat res ni s'ha parlat amb ningú. **De moment tot continua a l'ordinador del propietari, amb Tailscale.**

## L'ordre

1. **La pokédex del telèfon**, que ja funciona: que s'equivoqui menys i que, quan dubti, deixi triar (RF-49).
2. **Una càmera fixa a l'àtic** del propietari, una setmana. És la prova de la fase 4 del [full de ruta](full_de_ruta.md).
3. **El mapa**, primer amb un sol punt: el de l'àtic, sense dir on és.
4. **Una càmera que es mou i fa zoom**, a l'àtic.
5. **Parlar amb el Parc** amb els resultats de l'àtic a la mà. Què ha d'estar a punt abans: [full de ruta](full_de_ruta.md), «Fita: proposar-ho al
   Parc Natural». Després, el primer mirador i el servidor.

## La càmera de l'àtic

**No pot anar per Bluetooth.** El Bluetooth no té prou velocitat per a un vídeo d'aquesta qualitat ni arriba prou lluny. Ha d'anar per
cable de xarxa o per la Wi-Fi de casa, amb una adreça RTSP. L'aplicació ja sap rebre aquest tipus de càmera (RF-25), però encara no
s'ha provat amb cap de veritat.

| Opció | Preu | Per a què |
|---|---|---|
| Un telèfon vell amb una aplicació de càmera IP | 0 € | Provar la connexió i l'estabilitat. No té prou zoom per a ocells llunyans |
| Una càmera que gira i fa zoom òptic de 25, amb ONVIF i RTSP | Una de les trobades val 700 € | La prova de veritat, i el recorregut |

**Pressupost (2027-01-01).** Els preus de les càmeres són els que deien les botigues aquell dia. Els dels accessoris són estimats.

| | A. Provar la connexió | B. Veure-hi lluny | C. El recorregut sencer |
|---|---|---|---|
| Càmera | Un telèfon vell | [Reolink RLC-823S2](https://reolink.com/es/product/rlc-823s2/), 4K, zoom de 16: 323 € | [Hikvision DS-2DE5425IW-AE](https://www.ldlc.com/es-es/ficha/PB00545011.html), zoom de 25: 800 € |
| Corrent pel cable de xarxa, cable d'exterior i suport | 0 € | uns 80 € | uns 80 € |
| **Total** | **0 €** | **uns 400 €** | **uns 880 €** |
| Fins on un ocell de 30 cm fa 70 píxels (calculat) | uns pocs metres | uns 260 m | uns 245 m, si l'objectiu és el de 4,8 a 120 mm |
| La pot moure el nostre recorregut (RF-51) | No | **Potser no** | Segurament, per confirmar |

- **Abans de comprar cal saber si accepta l'ordre `AbsoluteMove` d'ONVIF i diu on apunta (`GetStatus`).** El recorregut en depèn. Al
  [fòrum de Reolink](https://community.reolink.com/topic/17870/onvif-ptz-support-for-frigate-autotracking) es diu que les seves càmeres no fan el que necessita un programa semblant.
  La B, doncs, es pot moure a mà i deixar mirant un lloc, però potser no es pot recórrer sola.
- **Proposta:** començar amb la A, que no costa res i prova la connexió, i preguntar a la botiga per la C. Si es pot tornar, provar-la una setmana.

**Privacitat.** Segons l'Agència Espanyola de Protecció de Dades, una càmera a casa no pot captar el carrer, més enllà d'una franja mínima, ni
les cases dels veïns; i si gira o fa zoom, cal posar-hi màscares de privacitat. A l'àtic ha de mirar el cel, els camps o l'aigua. Cal llegir la
[guia](https://www.aepd.es/guias/guia-videovigilancia.pdf) abans d'instal·lar-la.

## Recórrer el paisatge amb zoom

Amb una càmera de zoom òptic de 25 (objectiu de 4,8 a 120 mm, sensor d'1/2,8" a 1080p), calculat i **no provat**:

| | Sense zoom | Amb tot el zoom |
|---|---|---|
| Amplada que es veu | uns 60 graus | uns 3 graus |
| Fins on un ocell de 30 cm fa 70 píxels | 7 metres | 180 metres |
| Imatges per recórrer 180 graus | 3 o 4 | unes 70 |

**Fer-ho tot amb el màxim zoom és del pitjor.** Des d'un lloc alt i amb terra pla, el que és lluny queda en una franja molt prima sota l'horitzó, i el que
és a prop no necessita zoom. Per això cada franja es mira amb el zoom que li cal, i on hi ha alguna cosa que podria ser un ocell s'hi acosta (RF-51).
Calculat amb ocells simulats, 10 metres d'alt, 180 graus i ocells que s'hi estan 10 minuts ([resultats.md](resultats.md), 47):

| Manera de mirar | Ocells amb el nom bo, de tots els que hi ha fins a 600 metres | Una volta |
|---|---|---|
| Quieta i sense zoom | menys de l'1 % | – |
| Tot amb el màxim zoom | 2 % | 106 minuts |
| Zoom mitjà, i s'acosta | 2 % | 40 minuts |
| **Per franges, i s'acosta** | **12 %** | **10 minuts** |

- Aquest 12 % és mirant cada imatge a trossos petits. Amb els trossos de la resta de l'aplicació en sortiria un 7 %.
- El zoom ha de ser òptic. El digital només estira els píxels, i és justament quan el model s'inventa noms.
- Un lloc més alt no és sempre millor: hi ha més terra per recórrer. Amb 4 metres surt un 15 %, i amb 20, un 8 %. Però el càlcul no compta el
  canyís, que des de baix tapa molt.
- La velocitat de la càmera importa: amb una de lenta, el 12 % baixa al 8 %.

- [x] Decidir cap on mirar: les franges i l'acostament.
- [x] Moure una càmera ONVIF des del programa: girar i fer zoom (`fauna/ptz.py`). Provat només amb una de simulada.
- [x] Zones vetades: la càmera no apunta mai cap a una casa o al carrer, ni en acostar-se. En girar hi pot passar per davant: cal posar-hi també
  les màscares de privacitat de la mateixa càmera.
- [x] Posar-ho a l'aplicació, a la pantalla de cada càmera: l'adreça ONVIF, els graus dels seus topalls, l'alçada, d'on a on mira i les zones vetades. Es marquen
  movent la càmera a mà i veient la imatge. Provat només amb la càmera simulada.
- [x] Que el detector miri les imatges del recorregut, a trossos de 640 píxels en lloc de 1.280, i decideixi on cal acostar-se (`fauna/guaita.py`). Provat
  sencer amb els models de veritat i un paisatge dibuixat ([resultats.md](resultats.md), 50).
- [x] Agafar la imatge del vídeo de la càmera quan ja està quieta (`fauna/video.py`), encara que el vídeo arribi tard.
- [x] Desar el que troba, i passar a Repàs el que continua dubtós després d'acostar-s'hi, sense repetir a cada volta els que no s'han mogut
  ([resultats.md](resultats.md), 51). Provat només amb la càmera i el vídeo simulats.
- [ ] Provar-ho amb una càmera de veritat, i canviar els temps suposats pels que faci.

## El mapa

- [x] Una pantalla amb els punts que tenen càmera. En tocar-ne un, què s'hi ha vist avui i aquesta setmana, amb foto i fitxa (RF-50).
- [ ] Posar-hi l'àtic, amb «Només la zona». Ho fa el propietari des de l'aplicació.
- [ ] Ensenyar-lo als convidats. Abans cal la llista d'espècies que no han de sortir: les fitxes només diuen l'estat a tot el món.
- [ ] Que cadascú pugui «descobrir» el que surt a la càmera quan és a prop del mirador. Decidit el 2026-12-30: des de casa compta
  com a «vist per càmera», i només a prop com a «descobert». La ubicació del telèfon es demana i no es desa.
- [x] Els avisos d'espècies invasores no han de sortir al mapa fins que una persona els hagi confirmat.

### Es poden ensenyar les espècies amenaçades?

La pregunta és del propietari: són miradors públics, plens de gent, i caçar-les ja està prohibit. El que s'ha trobat, que **no és assessorament legal**:

- No s'ha trobat cap article que prohibeixi a un particular publicar on hi ha una espècie amenaçada. La
  [Llei 27/2006](https://www.boe.es/buscar/act.php?id=BOE-A-2006-13010), article 13.2.h, deixa que **les administracions** es neguin a donar-ne la
  localització, sobretot la dels llocs de cria. Si el projecte es fa amb el Parc, aquest criteri pot tocar.
- La [Llei 42/2007](https://www.boe.es/buscar/act.php?id=BOE-A-2007-21490), articles 54.5 i 57, prohibeix molestar-les i fer malbé nius i llocs de cria.
  El risc principal no és la caça: és que hi vagi massa gent.
- La [guia de GBIF](https://docs.gbif.org/sensitive-species-best-practices/master/en/) no diu d'amagar totes les amenaçades, sinó les que corren
  perill si se sap on són, com els nius, i recomana arrodonir-ne la posició.
- No s'ha pogut llegir el Decret 172/2022, el catàleg català de fauna amenaçada.

**Proposta, per confirmar pel propietari i pel Parc:**

| Què | Al mapa |
|---|---|
| Espècie amenaçada vista des d'un mirador públic, de pas o menjant | Sí: el nom del mirador, mai el punt exacte on era l'ocell |
| Nius, colònies i dormidors, de qualsevol espècie sensible | No |
| La mateixa espècie en època de cria | Amb retard, o només «aquesta setmana al Delta». Ho ha de dir el Parc |
| El que veu un telèfon en un altre lloc | Continua sense guardar-se on era |

La llista d'espècies que no han de sortir mai l'ha de fer algú del Parc.

## Amb qui cal parlar

Dades llegides a les seves pàgines el 2026-12-29.

| Qui | Per a què | Contacte |
|---|---|---|
| **Parc Natural del Delta de l'Ebre** (Generalitat). El director és Francesc Vidal Esquerré | Permisos, miradors i quines espècies no s'han d'ensenyar | Av. Catalunya, 46, Deltebre. 977 48 21 81, pndeltaebre@gencat.cat ([font](https://parcsnaturals.gencat.cat/ca/contacte/adreces/)) |
| Casa de Fusta, equipament del Parc a l'Encanyissada | Informació del Parc | 977 26 10 22 |
| MónNatura Delta (Fundació Catalunya La Pedrera) | Un lloc de prova que no és del Parc | Carretera del Poblenou a les Salines, Amposta. 977 05 38 01, info@monnaturadelta.com ([font](https://www.monnaturadelta.com/contacte)) |
| SEO/BirdLife, reserva de Riet Vell | **Ja hi tenen càmeres en directe** ([seo.org/camaras](https://www.seo.org/camaras/)): poden dir què els ha funcionat | No s'ha trobat el contacte a la seva pàgina |
| Institut Català d'Ornitologia | Que algú que hi entengui repassi noms i classificació | La seva pàgina no s'ha pogut llegir |

### Permisos

- [Activitats en espais naturals protegits](https://web.gencat.cat/en/seu-electronica/tramitacio/21504-autoritzacio-d-activitats-en-espais-naturals-protegits):
  inclou la recerca. No diu si instal·lar-hi aparells hi entra: s'ha de preguntar al Parc.
- [Observar i enregistrar fauna protegida](https://web.gencat.cat/ca/seu-electronica/tramitacio/8744-autoritzacio-per-a-l-observacio-i-l-enregistrament-grafic-i-o-vi):
  cal per a les espècies sensibles als llocs crítics de cria i en època de cria. Es demana almenys un mes abans, poden trigar tres mesos a
  respondre, si no responen és que no, i no té cap taxa.
- Els miradors poden ser d'un ajuntament o d'un particular: cal també el seu permís. I amb gent al davant, la protecció de dades.
