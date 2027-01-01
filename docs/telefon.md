# Obrir l'aplicació al telèfon

Amb [Tailscale](https://tailscale.com), una xarxa privada entre els teus aparells. L'aplicació continua
a l'ordinador i no es publica a internet: només hi arriben els aparells que hi afegeixis, i a més cal
entrar amb usuari i contrasenya.

El pla personal és gratuït, però només per a ús no comercial. Si algun dia ho fa servir un organisme,
caldrà un altre pla o una altra eina.

## Un sol cop

1. **A l'ordinador:** instal·la Tailscale des de https://tailscale.com/download i entra-hi amb un compte.
   Protegeix aquest compte amb la verificació en dos passos.
2. **Al telèfon:** instal·la l'aplicació Tailscale i entra-hi amb el mateix compte.
3. **Mira els noms abans de continuar.** El nom de l'ordinador i el de la xarxa queden escrits per
   sempre en un registre públic de certificats. Només els noms, no les dades. Si el de l'ordinador diu
   qui ets, canvia'l a la [llista d'aparells](https://login.tailscale.com/admin/machines), per exemple
   per `fauna`.
4. A la [pàgina de DNS](https://login.tailscale.com/admin/dns), activa **MagicDNS** i després
   **HTTPS Certificates**.
5. En una terminal nova de l'ordinador:

   ```powershell
   tailscale serve --bg http://127.0.0.1:8770
   ```

   Et diu l'adreça, semblant a `https://fauna.nom-de-la-xarxa.ts.net`. Es recorda encara que
   reiniciïs l'ordinador.

## Cada cop

Engega l'aplicació amb `--telefon`. Demana l'adreça a Tailscale i te l'escriu:

```powershell
.venv/Scripts/python scripts/serveix.py --telefon
```

Al telèfon, amb Tailscale connectat, obre l'adreça i entra amb el teu usuari. L'ordinador ha d'estar
engegat i sense suspendre's.

## Rebre avisos

Quan una espècie avisa, pot sortir un avís al telèfon encara que tinguis l'aplicació tancada:

1. **Només a l'iPhone:** obre l'adreça amb Safari, toca Compartir i «Afegeix a la pantalla d'inici». Obre l'aplicació des
   d'allà.
2. Ves al teu compte i toca **Activa els avisos**. El telèfon demana permís.
3. Toca **Envia'n un de prova**.

Els avisos arriben sense Tailscale, però per obrir-los sí que ha d'estar connectat. Passen pel servei d'avisos del navegador
(Google, Apple, Mozilla o Microsoft), amb el text xifrat. L'ordinador ha de tenir internet.

## Una sortida a la reserva

**Abans de sortir**

1. L'ordinador ha de quedar endollat, engegat i amb la tapa oberta, i l'aplicació, engegada des d'una terminal: `.venv/Scripts/python scripts/serveix.py --telefon`.
   Si es reinicia sol, per exemple per una actualització del Windows, l'aplicació no torna fins que algú l'engegui.
2. A casa, apaga el Wi-Fi del telèfon i obre la prova en viu: així saps que també va amb dades mòbils.
3. Marca **Estalvia dades mòbils**, a sota de la imatge. Mirant sense parar gasta uns 0,3 GB cada hora. Sense l'estalvi, prop de 2 GB. Escoltar en gasta uns
   0,4 més. És un càlcul: a «Dades de la càmera» hi ha els MB que s'han enviat de debò.
4. Porta una bateria externa: la càmera i la pantalla engegades en gasten molta.

**Allà**

- **Grava vídeos i fes fotos amb la càmera del telèfon**, encara que la prova en viu vagi bé. No cal cobertura, es queden al telèfon, i a casa es pugen a
  «Anàlisis» i es repassen. És el que més serveix per millorar el reconeixement.
- Cada vídeo, d'uns 10 a 30 segons, amb el telèfon recolzat i sense moure el zoom mentre graves. Amb 4K es veuen més lluny.
- Grava també moments **sense cap animal**: canyís amb vent, aigua que brilla. Serveixen per saber què s'inventa.
- Apunta quines espècies ha vist algú que en sàpiga, o el que diuen els plafons de l'observatori: sense això no se sap si encerta.
- Des dels camins i observatoris, sense acostar-te als nius ni als grups que descansen, i sense fer sonar cap cant.

## Provar-ho en viu

A «Càmeres», toca **Prova en viu** i **Engega la càmera**. Diu el que té al davant la càmera del telèfon. Els animals que descobreixes es desen sols a la teva col·lecció, amb una foto; es pot desactivar. A la llista surten amb la foto de la fitxa; la teva es veu en obrir-los.
Si l'animal és lluny, fes zoom amb dos dits sobre la imatge, toca un dels números (1, 2, 5…) o hi arrossegues el dit de costat per ajustar-lo.
Al telèfon, la càmera s'obre a pantalla completa, amb els botons com a l'aplicació de càmera: a baix, l'última foto, el botó de fer-ne una i el canvi de càmera; a dalt, atura, llum i objectiu, si en té.
El botó de dalt a la dreta, o la tecla d'enrere, torna a la pàgina amb la càmera engegada: allà hi ha la llista sencera, els filtres i «Què vols reconèixer?».
**Escolta els animals** diu quins ocells, granotes i altres animals sent el micròfon, amb la càmera o sense. El primer cop el telèfon demana permís per al micròfon. El so s'envia a l'ordinador, amb el que parleu a prop, i no es desa. Amb un iPhone, si al Centre de control hi ha «Mode del micròfon», tria «Espectre ampli» o «Estàndard»: «Aïllament de veu» esborra els cants.

Si l'animal es mou, toca el **botó gros** de sota la imatge. Fa 5 fotos seguides i diu què hi ha a la més nítida, sense que s'escapi. Si es veu millor en una
altra, toca-la. L'última es pot tornar a obrir tocant la miniatura mentre no surtis de la pantalla. No es desen soles: per quedar-te'n una, «Desa la foto al telèfon».

Si no n'hi ha prou, el botó del telèfon, al costat del de fer la foto, obre la càmera de l'aparell amb tot el seu zoom i la seva qualitat, i després diu què hi ha a la foto. Cada foto sencera pot gastar uns quants MB.
Per posar un animal a la teva col·lecció, toca'n el nom i després **Desa'l**. D'entrada
reconeix aus. A «Què vols reconèixer?» pots afegir-hi altres animals, plantes, vehicles, objectes o persones. A «Regles» pots triar una càmera i veure què en farien les seves zones
i filtres. Amb «Canvia les regles» els edites; quan els has desat, torna enrere i ja valen.

Cada animal surt amb el color del seu grup: invasora, introduïda, autòctona que hi és tot l'any, migratòria d'estiu, d'hivern o de
pas… Toca un grup per amagar-lo. Amb «Com viu» pots veure només les gregàries, per exemple.

## Convidar algú

Un convidat fa la prova en viu amb la seva càmera, veu les fitxes, té la seva col·lecció i pot proposar coses noves, que tu acceptes a «Afegits». Res més: no veu les teves càmeres, ni els avisos, ni el que hi ha desat.
Li calen dues coses.

**1. Poder arribar a aquest ordinador.** Es comparteix només aquest ordinador, no tota la xarxa:

1. Abans, limita què hi poden obrir. A les [regles d'accés](https://login.tailscale.com/admin/acls) de Tailscale, els
   convidats són `autogroup:shared`. Deixa'ls només el port 443, el de l'aplicació. Mira també que cap altra regla no els
   doni més: la que hi ha d'entrada, que ho permet tot a tothom, s'ha de canviar perquè digui `autogroup:member`.

   ```json
   "grants": [
     {"src": ["autogroup:member"], "dst": ["*"], "ip": ["*"]},
     {"src": ["autogroup:shared"], "dst": ["*"], "ip": ["tcp:443"]}
   ]
   ```
2. A la [llista d'aparells](https://login.tailscale.com/admin/machines), obre el menú d'aquest ordinador i toca **Share**. A
   «Copy invite link», activa «Reusable link» si l'has de passar a més d'una persona, i toca **Copy share link**. Si no el fa
   servir ningú, caduca al cap de 30 dies. És com una contrasenya: no el pengis enlloc.
3. El convidat instal·la Tailscale al telèfon, hi entra amb un compte seu (li val el de Google), obre l'enllaç i accepta. Per
   fer la prova ha de tenir Tailscale engegat.

**2. L'enllaç de l'aplicació.** Al teu compte, a «Convidats», posa-hi un nom, tria quants dies val i toca **Crea l'enllaç**.
Hi poden entrar fins a 10 aparells. Passa'l només a qui vulguis: qui el tingui i arribi a l'ordinador, hi entra.

Per fer-los fora, toca **Treu-la** al costat de la invitació. Per tallar-los també la xarxa: Tailscale, **Share** al menú de
l'ordinador, i **Revoke invite**.
Tots fan servir la mateixa targeta gràfica: com més gent alhora, més a poc a poc va per a cadascú.

## Si no va

| Què veus | Què passa |
|---|---|
| La pàgina no s'obre | Tailscale no està connectat al telèfon o a l'ordinador, o l'ordinador s'ha suspès |
| `502` | L'aplicació no està engegada |
| `Invalid host header` | L'aplicació està engegada sense `--telefon`: atura-la amb Ctrl+C i torna-la a engegar |
| «La resposta ha trigat massa» | Hi ha poca cobertura. Es torna a provar sol. Marca «Estalvia dades mòbils» o grava un vídeo i puja'l a casa |
| L'avís de prova no arriba | El telèfon té silenciats els avisos del navegador, o estalvia bateria. Mira-ho a la seva configuració |
| «Origen no permès» | Has entrat per una adreça que no comença per `https://` |

## Si perds el telèfon

1. Treu-lo de la [llista d'aparells](https://login.tailscale.com/admin/machines).
2. Tanca les seves entrades i atura els seus avisos canviant la contrasenya: `.venv/Scripts/python scripts/usuaris.py clau NOM`.

## Deixar de fer-ho

`tailscale serve reset` ho tanca. No facis servir mai `tailscale funnel`: ho publicaria a internet.
