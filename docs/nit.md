# Visió nocturna i ratpenats

Demanat pel propietari el 2026-12-24: que reconegui bé de nit i, més endavant, posar infrarojos o visió nocturna i receptors
per als ratpenats. Aquest document diu què se sap, què s'hauria de fer i en quin ordre. Encara no s'ha comprat res.

## Què se sap ja

Mesurat amb 142 fotos d'ocells enfosquides a l'ordinador ([resultats.md](resultats.md), 26):

- Amb poca llum, l'ocell es troba gairebé igual i l'espècie s'encerta quasi el mateix. Quan és quasi negre, se'n perd la meitat.
- Aclarir la imatge abans de mirar-la **ho empitjora**: no s'ha de fer.
- Amb imatge en gris, com la que dona una càmera amb infrarojos, l'ocell es troba igual, però l'espècie s'encerta el 70 % i
  no el 84 %: el color ajuda.
- Una foto enfosquida no és una nit de veritat: falten el moviment borrós, el reflex dels ulls i els insectes a la llum.

## Quin aparell per a cada animal

| Aparell | Per a què | Què no fa |
|---|---|---|
| Càmera amb llum infraroja | Senglar, guineu, eriçó, ocells a prop | El llum arriba a pocs metres. L'espècie d'un ocell costa més |
| Càmera tèrmica | Saber que hi ha un animal de sang calenta, de lluny | L'espècie. Les granotes, serps i tortugues gairebé no es veuen |
| Micròfon normal | Mussols, òlibes, bitó, granotes i gripaus: ja funciona (RF-24) | Els ratpenats |
| Micròfon d'ultrasons | Ratpenats | Res del que se sent a l'oïda no el necessita |

## Tasques

### A. Reconèixer amb infrarojos

- [ ] A1. Aconseguir fotos nocturnes de veritat, amb llicència lliure, d'animals del Delta. Cal preguntar abans de baixar-les.
  **Fet quan:** n'hi ha almenys 100, amb l'espècie confirmada.
- [ ] A2. Mesurar-hi els dos detectors i l'identificador, separant ocells i mamífers.
  **Fet quan:** és a resultats.md, al costat de les xifres de dia.
- [ ] A3. Si l'espècie falla: que de nit demani més seguretat per afirmar-la, i que la resta vagi a la cua.
- [ ] A4. Provar MegaDetector 6, que està fet per a fototrampeig, en variant MIT o Apache (RF-7).

### B. Una càmera de nit connectada

- [ ] B1. Una regla per a la nit i una altra per al dia. Els filtres ja tenen horari per tipus d'objecte: mirar si n'hi ha prou.
- [ ] B2. Que l'avís de càmera cega (RF-28) també jutgi de nit. Ara no ho fa: cal guardar com es veu el lloc amb infrarojos.
- [ ] B3. Mirar tots els animals en directe. Ara el directe només mira ocells, perquè l'altre detector és més lent.
- [ ] B4. Triar la càmera i provar-la una setmana.

### C. Ratpenats

- [ ] C1. Confirmar quines espècies hi ha al Delta i a quina freqüència criden. La majoria criden per sobre de 20 kHz, que és on
  s'acaba l'oïda i el que grava un micròfon normal.
- [ ] C2. Triar un micròfon que gravi almenys a 250 kHz, millor a 384 kHz.
- [ ] C3. Buscar un model que els reconegui i mirar-ne la llicència **abans** de provar-lo (RF-7). BirdNET no serveix.
- [ ] C4. Mesurar-lo amb gravacions europees amb l'espècie confirmada. Algunes espècies criden gairebé igual: el resultat ha de
  poder ser «un d'aquests dos».
- [ ] C5. Pujar-ne gravacions a l'aplicació com ara les de cants. L'ultrasò s'ha d'abaixar de to perquè una persona el pugui repassar.

## Què s'ha de decidir

- Si primer va la llum infraroja (A i B) o els ratpenats (C). Recomanació: infrarojos, perquè aprofita gairebé tot el que hi ha.
- El pressupost, quan se sàpiga què cal de les tasques A2 i C3.
- Els permisos: els ratpenats estan protegits, i no es pot molestar un refugi ni publicar on és.
