// «De tot» a la prova en viu (RF-38). Buscar-ho tot en una imatge és massa lent: cada imatge busca una part, i el que s'ha
// trobat a les altres es recorda mentre es veu el mateix.
import type { Vist } from './api.ts'

/** Què es busca cada vegada. La natura surt tres cops: és el que més interessa. */
export const TORNS = [
  'animals=true', 'coses=roba', 'coses=taula', 'coses=casa', 'coses=cuina',
  'animals=true', 'coses=menjar', 'coses=bany', 'coses=eines',
  'animals=true', 'coses=oci', 'coses=exterior', 'coses=propis',
] as const

/** El que es va veure en un torn, i com era la imatge. */
export interface Passada<V extends Vist = Vist> { vistos: V[]; imatge: Uint8Array }

const MATEIX = 0.6, MATEIXA_ESPECIE = 0.3 // el primer, com al servidor. Si l'espècie també és la mateixa, no cal que les caixes s'assemblin tant
const CANVI = 14 // de 255. Amb el telefon a la mà la imatge sempre es mou una mica

export const AMPLE = 16, ALT = 12
/** La imatge en 16 x 12 grisos, a partir dels seus píxels RGBA ja reduïts. */
export function grisos(rgba: ArrayLike<number>): Uint8Array {
  return Uint8Array.from({ length: rgba.length / 4 }, (_, i) => (rgba[4 * i]! + rgba[4 * i + 1]! + rgba[4 * i + 2]!) / 3)
}

/** Si la càmera ja mira una altra cosa: llavors les caixes d'abans no hi toquen. */
export const haCanviat = (a: Uint8Array, b: Uint8Array) => a.reduce((suma, v, i) => suma + Math.abs(v - b[i]!), 0) / a.length > CANVI

export function solapament([ax1, ay1, ax2, ay2]: Vist['caixa'], [bx1, by1, bx2, by2]: Vist['caixa']): number {
  const comu = Math.max(0, Math.min(ax2, bx2) - Math.max(ax1, bx1)) * Math.max(0, Math.min(ay2, by2) - Math.max(ay1, by1))
  return comu && comu / ((ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - comu)
}

/** Quin val, de dos que són al mateix lloc: el que busca a cada imatge mana, menys si és un ésser viu i un altre en sap l'espècie. */
const val = (v: Vist) => (v.rapid && v.mena === 'objecte' ? 3 : v.especie ? 1 + v.seguretat! : v.rapid ? 1 : v.confianca)
const mida = ({ caixa: [x1, y1, x2, y2] }: Vist) => (x2 - x1) * (y2 - y1)

/** El que es veu ara i el que es recorda d'altres torns, sense repetits i de gran a petit. */
export function ajunta<V extends Vist>(ara: V[], abans: Iterable<V[]>): V[] {
  const tots = [...ara]
  for (const v of [...abans].flat().sort((a, b) => val(b) - val(a))) {
    // Un abric fa gairebé la mateixa caixa que qui el porta.
    const igual = tots.findIndex((t) => (t.mena === 'persona') === (v.mena === 'persona') && solapament(t.caixa, v.caixa) >= (v.especie && v.especie === t.especie ? MATEIXA_ESPECIE : MATEIX))
    if (igual < 0) { if (!v.rapid) tots.push(v) } // el que és ràpid i ja no hi surt és que se n'ha anat
    else if (val(v) > val(tots[igual]!)) tots[igual] = v
  }
  return tots.sort((a, b) => mida(b) - mida(a))
}
