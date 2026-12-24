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

## Si no va

| Què veus | Què passa |
|---|---|
| La pàgina no s'obre | Tailscale no està connectat al telèfon o a l'ordinador, o l'ordinador s'ha suspès |
| `502` | L'aplicació no està engegada |
| `Invalid host header` | L'aplicació està engegada sense `--telefon`: atura-la amb Ctrl+C i torna-la a engegar |
| «Origen no permès» | Has entrat per una adreça que no comença per `https://` |

## Si perds el telèfon

1. Treu-lo de la [llista d'aparells](https://login.tailscale.com/admin/machines).
2. Tanca les seves entrades canviant la contrasenya: `.venv/Scripts/python scripts/usuaris.py clau NOM`.

## Deixar de fer-ho

`tailscale serve reset` ho tanca. No facis servir mai `tailscale funnel`: ho publicaria a internet.
