---
name: tancar-funcio
description: Deixa llesta una funció ja programada d'aquest projecte - proves, prova a la pantalla, documentació, commit amb permís i posada a l'aplicació. Fes-la servir en acabar una funció (RF) o un arranjament, abans de dir que està fet.
---

# Tancar una funció

Segueix els passos en ordre. Si un falla, arregla'l abans de continuar. Si no es pot fer, digues-ho al resum final.

## 1. Proves

1. Escriu la prova del que és nou. Si era un error, la prova ha de fallar sense l'arranjament.
2. Passa-les totes: `.venv/Scripts/python -X utf8 scripts/proves.py`.

## 2. Prova-ho com ho faria una persona

Si canvia una pantalla, afegeix el recorregut nou a `web/pantalles/pantalles.test.ts`. Engega sol una aplicació de prova, amb dades a part i models
falsos (`tests/servidor_pantalles.py`). No facis servir l'aplicació del propietari ni les seves dades. Mira també una imatge de com queda: les proves
no diuen si és lleig.

- Mides de telèfon dret (390 × 750), petit (320 × 560) i girat (780 × 340), i d'ordinador.
- Botons de 44 píxels o més. Res tapat ni fora de la pantalla.
- Els casos dolents: sense permís de càmera, sense xarxa, llista buida.

En acabar, atura el que hagis engegat tu, i res més.

## 3. Documentació

- `docs/especificacio.md`: el requisit, amb el número RF següent, qui l'ha demanat i quins detalls són una proposta.
- `docs/resultats.md`: una secció nova amb què s'ha provat, amb què, i un apartat «Límits» amb el que **no** s'ha provat.
- `docs/full_de_ruta.md`: marca el que està fet, posa al dia «Ara mateix» i afegeix el que ha quedat pendent.
- `docs/context.md`: només si canvia on és una cosa, si s'ha après una lliçó o si s'ha provat de veritat el que no ho estava. Canvia la data de dalt.
- `README.md` o `docs/telefon.md`, només si canvia com s'engega o com es fa servir.

## 4. Repassa el que hi entrarà

- `git status` i `git diff`: només fitxers d'aquesta funció. `git diff --check`, net.
- El repositori és públic: ni adreces privades, ni noms de persones, ni contrasenyes.

## 5. Demana permís

Explica en poques línies què canvia per a qui ho fa servir, què s'ha provat i què no. Pregunta si es fa el commit i si es posa a
l'aplicació. Espera la resposta.

## 6. Amb el sí

1. Commit amb el títol en català i el número, com «Prova en viu amb dades mòbils i poca cobertura (RF-52)». Afegeix els fitxers pel nom.
2. `npm run build --prefix web`, si canvia la web.
3. Si canvia el Python, cal reiniciar l'aplicació, només si el propietari hi ha dit que sí.
4. Comprova que l'aplicació respon i serveix la versió nova.
5. Recorda que el push és del propietari i digues què ha de mirar al telèfon.
