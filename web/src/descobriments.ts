// Els animals que es desen sols a la col·lecció de qui mira en viu (RF-40).
import type { Vist } from './api.ts'

/** Quan un nom és prou bo per desar-lo sense preguntar (docs/resultats.md, 36). Per ensenyar-lo n'hi ha prou amb menys. */
export const SEGURETAT = 0.8, COPS = 2, ENTRE = 20_000, DESCANS = 10_000, SEPARADES = 400 // aquests tres, en mil·lisegons

/** Píxels que ha de fer de llarg. Com més petit, més falla el nom, encara que sembli segur: amb 24, un de cada deu (docs/resultats.md, 37). */
export const MINIM = 48
export type Mida = [ample: number, alt: number]

export const massaPetit = ({ caixa: [x1, y1, x2, y2] }: Vist, [ample, alt]: Mida) => Math.max((x2 - x1) * ample, (y2 - y1) * alt) < MINIM
const conte = ({ caixa: a }: Vist, { caixa: b }: Vist) => a[0] <= b[0] + 0.01 && a[1] <= b[1] + 0.01 && a[2] >= b[2] - 0.01 && a[3] >= b[3] - 0.01

/** Sense els que tenen a dins la mateixa espècie més ben vista: són el lloc on és l'animal, i no un altre animal. */
export const senseFons = <V extends Vist>(vistos: V[]) => vistos.filter((v) => !v.especie || !vistos.some((d) => d !== v && d.especie === v.especie && d.seguretat! > v.seguretat! && conte(v, d)))

/** Recorda què s'ha vist mentre la pantalla és oberta. Les hores són mil·lisegons de qualsevol rellotge que no vagi enrere. */
export class Descobriments {
  private vistes = new Map<string, number[]>()
  private fets = new Set<string>()
  private trets = new Set<string>()
  private descans = new Map<string, number>()

  /** D'una imatge nova, el que ara s'ha de desar: un de cada espècie, el que es veu millor. */
  mira(vistos: Vist[], ara: number, mida: Mida): Vist[] {
    const millors = new Map<string, Vist>()
    for (const v of vistos) {
      if (v.mena !== 'animal' || !v.especie || v.seguretat! < SEGURETAT || v.regla?.grup === 'descartat' || massaPetit(v, mida)) continue
      if (vistos.some((d) => d !== v && d.especie === v.especie && conte(v, d) && !conte(d, v))) continue // tot un camp, pel bernat que hi ha al mig
      if (v.seguretat! > (millors.get(v.especie)?.seguretat ?? 0)) millors.set(v.especie, v)
    }
    return [...millors].filter(([especie]) => {
      if (this.fets.has(especie) || this.trets.has(especie) || ara < (this.descans.get(especie) ?? 0)) return false
      const cops = [...(this.vistes.get(especie) ?? []).filter((quan) => ara - quan <= ENTRE)]
      if (ara - (cops.at(-1) ?? -Infinity) < SEPARADES) return false // és la mateixa imatge, gairebé
      cops.push(ara)
      this.vistes.set(especie, cops)
      if (cops.length < COPS) return false
      this.vistes.delete(especie)
      this.fets.add(especie)
      return true
    }).map(([, v]) => v)
  }

  /** No s'ha pogut desar, o li falta la foto: es torna a provar d'aquí a una estona. */
  torna(especie: string, ara: number) {
    this.fets.delete(especie)
    this.descans.set(especie, ara + DESCANS)
  }

  /** Qui mira ha dit que no ho és. */
  treu(especie: string) { this.trets.add(especie) }
}
