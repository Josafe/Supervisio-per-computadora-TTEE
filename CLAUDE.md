# Com es treballa en aquest projecte

Identificar animals del delta de l'Ebre en fotos, vídeos, so i càmeres, i avisar quan n'apareix un que no és habitual.
És un projecte per aprendre, amb la porta oberta a proposar-lo a un organisme públic.

## On mirar abans de tocar res

Comença per `docs/context.md`: és curt. De la resta, obre només el que calgui: són documents llargs.

- `docs/context.md`: les paraules, on és cada cosa al codi, el que ja sabem i què no s'ha provat de veritat.
- `docs/especificacio.md`: què ha de fer. Cada funció té un número (RF-1, RF-2...). Mana sobre la resta.
- `docs/full_de_ruta.md`: què falta. «Ara mateix» diu què ve primer. El que porta **(tu)** ho escriu el propietari: no ho facis tu.
- `docs/resultats.md`: què s'ha mesurat i què ja s'ha provat i no funciona. Busca-hi abans de proposar una idea.
- `docs/telefon.md`, `docs/nit.md`, `docs/miradors.md`: un tema cadascun.

## Regles

- Aquí no s'endevina res. Si no se sap, es diu «no se sap». Cada dada diu d'on surt.
- No diguis que una cosa funciona si no s'ha provat. Digues amb què: models falsos, càmera simulada, ordinador o telèfon.
- Un límit o un valor que tries tu és una proposta. Escriu-ho així a la documentació, fins que el propietari ho confirmi.
- Cada canvi del model o dels filtres es torna a mesurar abans de donar-lo per bo.
- La ubicació de nius i d'espècies amenaçades no es publica. Cap actuació sobre un animal no la decideix només el model.
- Les persones es tapen sempre a tot el que es desa.
- Només eines, models i dades amb llicència permissiva (res d'AGPL). Comprova la llicència de cada foto o gravació.
- El repositori és públic: ni adreces de la xarxa privada, ni noms de convidats, ni contrasenyes, ni ubicacions de casa.
- L'aplicació no s'obre a internet: només aquest ordinador i la xarxa privada.

## Què s'ha de preguntar abans

- Fer un commit. El push el fa el propietari.
- Baixar qualsevol cosa: digues què és, d'on ve, quant ocupa i quina llicència té.
- Engegar, aturar o reiniciar l'aplicació.
- Escriure al Parc o a qualsevol altra persona: es prepara el text i el propietari decideix.
- Esborrar dades. `resultats/fauna.db` són les dades de veritat: no s'obre ni es toca. Les proves fan servir una carpeta a part.

## Com és el codi

- `fauna/`: el motor i l'API (Python, FastAPI, SQLite). `scripts/`: el que s'executa a mà. `tests/`: les proves.
- `web/`: les pantalles (React, TypeScript, Vite, Tailwind). El càlcul va a fitxers `.ts` petits, amb proves a `web/tests/`.
- `imatges/`, `models/`, `resultats/`, `entrades/`, `documents/` i `web/dist/` no van a git.
- Noms, comentaris, textos i documentació, en català.
- Si canvien les taules, apuja `VERSIO` a `fauna/basedades.py` i escriu el pas des de la versió anterior: ja hi ha dades desades.

## Ordres

```powershell
.venv/Scripts/python -X utf8 scripts/proves.py
```

Passa totes les proves, de Python, de la web i de les pantalles al navegador, en paral·lel. Una de sola: `.venv/Scripts/python -X utf8 -m unittest tests.test_filtres`.

```powershell
npm run pantalles --prefix web
```

Només les pantalles: les obre en un navegador sense finestra i les toca com una persona, amb models falsos i dades a part. Si una falla, en diu
on és la imatge. Els recorreguts són a `web/pantalles/pantalles.test.ts`.

```powershell
npm run build --prefix web
```

Prepara les pantalles. L'aplicació engegada les llegeix del disc: si només canvia `web/`, n'hi ha prou de recarregar la pàgina.
Si canvia el Python, cal reiniciar-la.

- No carreguis els models de veritat en dos processos alhora: comparteixen la targeta gràfica.
- `scripts/camera_simulada.py` i `scripts/camera_simulada_ptz.py` fan de càmera quan no n'hi ha cap.

## Skills

- `/tancar-funcio`: quan una funció ja està programada i s'ha de deixar llesta.
- `/mesurar`: abans de prometre que el sistema sap reconèixer alguna cosa nova.
