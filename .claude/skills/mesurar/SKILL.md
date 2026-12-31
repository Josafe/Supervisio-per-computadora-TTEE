---
name: mesurar
description: Mesura si el sistema sap reconèixer una cosa nova (espècie, sexe, edat, so, objecte, condició de llum) abans de posar-la a l'aplicació. Fes-la servir quan es demana que reconegui alguna cosa més, quan es canvia un model o un llindar, o quan algú diu que s'equivoca.
---

# Mesurar abans de prometre

## 1. Mira si ja s'ha fet

Mira «El que ja sabem» a `docs/context.md`, i després la secció de `docs/resultats.md` que hi toqui, també entre el que no va funcionar.

## 2. Escriu la prova abans de fer-la

- Què es vol saber, amb quantes fotos o gravacions, i de quines espècies.
- Amb quin resultat es donarà per bo. S'escriu **abans** de veure cap número i no es mou després.
- Amb què es compara: el que hi ha ara, i una trampa que no hauria d'encertar, com el fons sense l'animal.

## 3. El material

- Fonts lliures: Wikimedia Commons, iNaturalist i GBIF. La llicència del fitxer pot no ser la de l'observació: mira la del fitxer.
- Fes una llista a `dades/` amb l'origen, l'autor i la llicència de cada un.
- **Demana permís abans de baixar**: quants fitxers, quant ocupen i d'on venen. Baixa'ls d'un en un, amb una pausa.
- Mira'ls tots abans de mesurar i treu els que no serveixen. Apunta quins i per què.
- No mesuris amb el mateix material que ha servit per ajustar.

## 4. Mesura

- Un guió `scripts/mesura_*.py` que es pugui repetir. Si és llarg, que es pugui aturar i continuar.
- Un sol procés amb els models de veritat alhora.
- Compta a part els encerts, els errors i els «no se sap». Un nom equivocat és pitjor que no dir-ne cap.
- Comprova que el que ja funcionava no ha empitjorat.

## 5. Escriu el resultat

A `docs/resultats.md`, encara que surti malament: els números, on falla i l'apartat «Límits». Fotos quietes no són vídeo, i una
càmera simulada no és una de veritat.

## 6. Decideix

- Si passa, proposa posar-ho a l'aplicació, i on no arriba que digui «no se sap».
- Si no passa, no s'hi posa. Digues què faria falta.
- Si surt just, digues que surt just.
