// La col·lecció de cadascú (RF-37): quants en té de cada grup i què pot buscar ara.
import { fotoFitxa, type Especie, type Lloc } from './api.ts'

/** Quines fotos es proven a les llistes: primer la de la fitxa, que és bona segur, i si no n'hi ha, la que s'ha fet de l'animal. */
export const fotosDe = (especie: string, fitxa: Especie | undefined, feta: string | null): string[] => [...(fitxa?.fitxa ? [fotoFitxa(especie)] : []), ...(feta ? [feta] : [])]

/** El que la gent veu més en aquesta època i encara no es té. Les invasores no es proposen: no són cap premi. */
export const perBuscar = (especies: Especie[], tinc: ReadonlySet<string>, lloc: Lloc, mes: number, grup = ''): Especie[] => {
  const ara = (e: Especie) => e.llocs[lloc].mesos[mes - 1] ?? 0
  return especies.filter((e) => ara(e) > 0 && !tinc.has(e.especie) && !e.llocs[lloc].vigilada && e.origen !== 'invasora' && (!grup || e.grup === grup))
    .sort((a, b) => ara(b) - ara(a))
}

/** De cada grup d'animals, quants se n'hi han vist els últims anys i quants d'aquests es tenen. */
export const progres = (especies: Especie[], tinc: ReadonlySet<string>, lloc: Lloc): Map<string, { tinc: number; total: number }> => {
  const grups = new Map<string, { tinc: number; total: number }>()
  for (const e of especies) {
    if (!e.llocs[lloc].recents) continue
    const seu = grups.get(e.grup) ?? { tinc: 0, total: 0 }
    grups.set(e.grup, { tinc: seu.tinc + Number(tinc.has(e.especie)), total: seu.total + 1 })
  }
  return grups
}
