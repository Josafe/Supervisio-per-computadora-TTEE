// Quin animal és cada cosa de la prova en viu, sumant el que se n'ha dit en unes quantes imatges (RF-49).
import type { Vist } from './api.ts'
import { solapament } from './torns.ts'

export const RECORDA = 8, SEPARADES = 400, OBLIDA = 5000, SENSE_CONFIRMAR = 0.69 // imatges, mil·lisegons, mil·lisegons, i just per sota del que es dona per segur
const ENTRE = 4 // imatges: ha de sortir en dues d'aquestes
const ENSENYA = 3, POTSER = 0.05, SEMBLA = 0.3 // com al servidor (fauna/viu.py)
type Segons = Pick<Vist, 'nom' | 'mena' | 'vigilada' | 'plomatge'>
interface Seguit { caixa: Vist['caixa']; des: number; quan: number; vots: Vist['podria_ser'][]; /** En quines imatges ha sortit. */ on: number[]; /** Del que depèn de l'espècie, l'últim que se n'ha dit. */ dit: Map<string, Segons> }

/**
 * Amb poca llum o massa zoom, el mateix animal canvia de nom d'una imatge a l'altra, i cada nom pot semblar segur (docs/resultats.md, 45).
 * Aquí es fa la mitjana de les últimes imatges, i fins que no n'hi ha dues de separades no se'n dona cap per segur. El que només surt en una
 * imatge solta no s'ensenya: gairebé sempre és una fulla o un reflex.
 */
export class Noms {
  private seguits: Seguit[] = []
  private ultima = -Infinity
  private imatges = 0

  mira<V extends Vist>(vistos: V[], ara: number): V[] {
    // Si les respostes arriben molt a poc a poc, el que hi era a l'anterior encara compta.
    this.seguits = this.seguits.filter((s) => ara - s.quan <= OBLIDA || s.quan === this.ultima)
    this.ultima = ara
    this.imatges++
    const lliures = new Set(this.seguits), sol = this.seguits.length === 1 && vistos.filter((v) => v.podria_ser.length).length === 1 // és ell, encara que s'hagi mogut molt
    return vistos.flatMap((v) => {
      if (!v.podria_ser.length || v.regla) return [v] // les regles d'una càmera ja han jutjat aquesta imatge
      let s = [...lliures].sort((a, b) => solapament(b.caixa, v.caixa) - solapament(a.caixa, v.caixa))[0]
      if (s && (sol || solapament(s.caixa, v.caixa) > 0.1)) lliures.delete(s)
      else this.seguits.push(s = { caixa: v.caixa, des: ara, quan: ara, vots: [], on: [], dit: new Map() })
      s.caixa = v.caixa
      s.quan = ara
      s.vots = [...s.vots, v.podria_ser].slice(-RECORDA)
      if (v.especie) s.dit.set(v.especie, { nom: v.nom, mena: v.mena, vigilada: v.vigilada, plomatge: v.plomatge })
      s.on = [...s.on, this.imatges].slice(-2)
      if (s.on.length < 2 || (v.rapid && this.imatges - s.on[0]! >= ENTRE)) return [] // el que no és ràpid no es busca a cada imatge
      const suma = new Map<string, number>()
      for (const [especie, valor] of s.vots.flat()) suma.set(especie, (suma.get(especie) ?? 0) + valor / s.vots.length)
      const tots = [...suma].sort((a, b) => b[1] - a[1]), [especie, valor] = tots[0]!, podria_ser = tots.filter(([, p]) => p >= POTSER).slice(0, ENSENYA)
      // El detector lent veu «animals» en una cinta mètrica o uns auriculars. Si no s'assembla a cap espècie, gairebé mai no ho és (docs/resultats.md, 49).
      if (valor < SEMBLA && !v.rapid && v.mena === 'animal') return []
      if (valor < SEMBLA) return [{ ...v, especie: null, seguretat: null, podria_ser, vigilada: false, plomatge: undefined }]
      const segons = especie === v.especie ? {} : s.dit.get(especie) ?? { vigilada: false, plomatge: undefined }
      return [{ ...v, ...segons, especie, seguretat: ara - s.des >= SEPARADES ? valor : Math.min(valor, SENSE_CONFIRMAR), podria_ser }]
    })
  }
}
