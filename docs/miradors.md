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
5. **Parlar amb el Parc** amb els resultats de l'àtic a la mà. Després, el primer mirador i el servidor.

## La càmera de l'àtic

**No pot anar per Bluetooth.** El Bluetooth no té prou velocitat per a un vídeo d'aquesta qualitat ni arriba prou lluny. Ha d'anar per
cable de xarxa o per la Wi-Fi de casa, amb una adreça RTSP. L'aplicació ja sap rebre aquest tipus de càmera (RF-25), però encara no
s'ha provat amb cap de veritat.

| Opció | Preu | Per a què |
|---|---|---|
| Un telèfon vell amb una aplicació de càmera IP | 0 € | Provar la connexió i l'estabilitat. No té prou zoom per a ocells llunyans |
| Una càmera que gira i fa zoom òptic de 25, amb ONVIF i RTSP | Una de les trobades val 700 € | La prova de veritat, i el recorregut |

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

Amb tot el zoom, una sola passada d'una franja de 180 graus, parant 3 segons a cada lloc, són més de 3 minuts. Un ocell que vola ja se n'ha anat. Per això:

- Recórrer punts fixats amb un zoom mitjà. On hi ha alguna cosa que podria ser un ocell, acostar-s'hi, identificar-lo i tornar.
- De tant en tant, una passada lenta amb tot el zoom pels llocs on hi sol haver ocells petits.
- El zoom ha de ser òptic. El digital només estira els píxels, i és justament quan el model s'inventa noms.
- Comptar un cop cada ocell, encara que es vegi des de dos punts del recorregut.

- [ ] Moure una càmera ONVIF des del programa: girar, zoom i punts fixats. Es pot començar amb una de simulada.
- [ ] El recorregut i l'acostament, i mesurar quants ocells es perden mentre mira cap a una altra banda.

## El mapa

- [x] Una pantalla amb els punts que tenen càmera. En tocar-ne un, què s'hi ha vist avui i aquesta setmana, amb foto i fitxa (RF-50).
- [ ] Posar-hi l'àtic, amb «Només la zona». Ho fa el propietari des de l'aplicació.
- [ ] Ensenyar-lo als convidats. Abans cal la llista d'espècies que no han de sortir: les fitxes només diuen l'estat a tot el món.
- [ ] Que cadascú pugui «descobrir» el que surt a la càmera quan és a prop del mirador. **Per decidir:** només a prop, o des de casa també.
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
