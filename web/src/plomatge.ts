// Si una au de la prova en viu és mascle o femella, adulta o jove, o amb quin plomatge (RF-47).
import type { Plomatge, Vist } from './api.ts'
import { segurQue } from './text.ts'
import { solapament } from './torns.ts'

export const COPS = 2, ACORD = 0.8, SEPARADES = 400, OBLIDA = 10_000 // aquests dos, en mil·lisegons
const RECORDA = 10 // vots de cada au
interface Au { especie: string; caixa: Vist['caixa']; quan: number; vots: string[]; votat: number }

/**
 * Una imatge sola s'equivoca massa: d'una au tallada per la vora en pot dir jove (docs/resultats.md, 43). Aquí es recorda què s'ha dit de cada au
 * mentre es veu, i només val si ho han dit dues imatges i gairebé totes hi estan d'acord.
 */
export class Plomatges {
  private aus: Au[] = []

  mira<V extends Vist>(vistos: V[], ara: number): V[] {
    this.aus = this.aus.filter((au) => ara - au.quan <= OBLIDA)
    const lliures = new Set(this.aus)
    return vistos.map((v) => {
      if (!v.plomatge) return v
      const iguals = [...lliures].filter((au) => au.especie === v.especie).sort((a, b) => solapament(b.caixa, v.caixa) - solapament(a.caixa, v.caixa))
      const sola = iguals.length === 1 && vistos.filter((o) => o.especie === v.especie).length === 1 // si no n'hi ha cap més, és ella encara que s'hagi mogut molt
      let au = iguals[0]
      if (au && (sola || solapament(au.caixa, v.caixa) > 0.1)) lliures.delete(au)
      else this.aus.push(au = { especie: v.especie!, caixa: v.caixa, quan: ara, vots: [], votat: -Infinity })
      Object.assign(au, { caixa: v.caixa, quan: ara })
      const { etiqueta } = v.plomatge
      if (etiqueta && ara - au.votat >= SEPARADES) {
        au.vots = [...au.vots, etiqueta].slice(-RECORDA)
        au.votat = ara
      }
      const guanya = [...new Set(au.vots)].find((e) => au.vots.filter((x) => x === e).length >= Math.max(COPS, ACORD * au.vots.length)) ?? null
      return { ...v, plomatge: { ...v.plomatge, etiqueta: guanya } }
    })
  }
}

const DIU: Record<string, [curt: string, llarg: string]> = {
  mascle: ['mascle', 'Sembla un mascle.'],
  femella: ['femella', "Sembla una femella. Un de jove, o un mascle que muda la ploma, s'hi pot assemblar molt."],
  gall: ['gall', 'Sembla un gall.'], gallina: ['gallina', "Sembla una gallina. Un de jove s'hi pot assemblar molt."],
  adult: ['adult', 'Sembla adult.'], jove: ['jove', 'Sembla jove.'],
  estiu: ["plomatge d'estiu", "Sembla que porta el plomatge d'estiu."], hivern: ["plomatge d'hivern", "Sembla que porta el plomatge d'hivern."],
}
const NO_CLAR: Record<Plomatge['prova'], string> = { sexe: 'Mascle o femella: encara no es veu prou clar.', edat: 'Adult o jove: encara no es veu prou clar.', plomatge: "Plomatge d'estiu o d'hivern: encara no es veu prou clar." }

/** « · mascle», per posar darrere del nom. Buit si no se sap. */
export function curt(o: Vist): string {
  const etiqueta = segurQue(o) && o.plomatge?.etiqueta
  return etiqueta && DIU[etiqueta] ? ` · ${DIU[etiqueta][0]}` : ''
}

/** El mateix, en una frase. De les espècies que no s'han provat amb fotos, que no se sap. Buit si no és cap au, o si el servidor és d'abans. */
export function frase(o: Vist): string {
  if (o.nom !== 'ocell' || !segurQue(o) || o.plomatge === undefined) return ''
  if (!o.plomatge) return 'Mascle o femella, edat i plomatge: no se sap.'
  const { etiqueta, prova } = o.plomatge
  return etiqueta ? DIU[etiqueta]?.[1] ?? '' : NO_CLAR[prova]
}
