// La pujada que hi ha en marxa. Viu fora de les pantalles: canviar de pantalla no la talla.
import { useSyncExternalStore } from 'react'
import { demana, ErrorApi, errorDe, missatge, type Analisi } from './api.ts'
import { nomLliure } from './text.ts'

export interface Pujada {
  nom: string
  fets: number
  quants: number
  part: number // del fitxer que es puja ara, de 0 a 1
  estat: 'pujant' | 'fallada'
  error?: string
}

let actual: Pujada | null = null
let talla: AbortController | null = null
const qui = new Set<() => void>()

function posa(nova: Pujada | null) {
  actual = nova
  qui.forEach((avisa) => avisa())
}

export function usePujada(): Pujada | null {
  return useSyncExternalStore((avisa) => { qui.add(avisa); return () => qui.delete(avisa) }, () => actual)
}

export const cancellaPujada = () => talla?.abort()
export const oblidaPujada = () => { if (actual?.estat === 'fallada') posa(null) }

addEventListener('beforeunload', (e) => { if (actual?.estat === 'pujant') e.preventDefault() })

/** fetch no diu quant s'ha enviat, i un vídeo pot trigar molt. */
function envia(cami: string, fitxer: File, senyal: AbortSignal, avanca: (part: number) => void): Promise<void> {
  return new Promise((be, malament) => {
    const peticio = new XMLHttpRequest()
    peticio.open('PUT', `/api${cami}`)
    peticio.upload.onprogress = (e) => { if (e.lengthComputable) avanca(e.loaded / e.total) }
    peticio.onload = () => (peticio.status < 300 ? be() : malament(errorDe(peticio.responseText, peticio.status)))
    peticio.onerror = () => malament(new ErrorApi('El servidor no respon', 0))
    peticio.onabort = () => malament(new DOMException('cancel·lada', 'AbortError'))
    senyal.addEventListener('abort', () => peticio.abort())
    if (senyal.aborted) return malament(new DOMException('cancel·lada', 'AbortError'))
    peticio.send(fitxer)
  })
}

/** Crea l'anàlisi, hi puja els fitxers d'un en un i la posa a la cua. Retorna si ha anat bé. */
export async function puja(dades: { nom: string; camera: number | null; data: string | null }, fitxers: File[]): Promise<boolean> {
  if (actual?.estat === 'pujant') return false
  const control = talla = new AbortController(), noms = new Set<string>()
  let id: number | null = null
  const quants = fitxers.length
  posa({ nom: dades.nom, fets: 0, quants, part: 0, estat: 'pujant' })
  try {
    id = (await demana<Analisi>('/analisis', { metode: 'POST', dades })).id
    for (const [i, fitxer] of fitxers.entries()) {
      const nom = nomLliure(fitxer.name, noms)
      noms.add(nom)
      try {
        await envia(`/analisis/${id}/fitxers/${encodeURIComponent(nom)}`, fitxer, control.signal,
          (part) => posa({ nom: dades.nom, fets: i, quants, part, estat: 'pujant' }))
      } catch (error) {
        throw control.signal.aborted ? error : new Error(`${nom}: ${missatge(error)}`)
      }
      posa({ nom: dades.nom, fets: i + 1, quants, part: 0, estat: 'pujant' })
    }
    await demana(`/analisis/${id}/comenca`, { metode: 'POST' })
    posa(null)
    return true
  } catch (error) {
    // El que ja s'havia pujat no ha de quedar allà: hi pot sortir gent sense tapar.
    if (id !== null) await demana(`/analisis/${id}/cancella`, { metode: 'POST' }).catch(() => {})
    posa(control.signal.aborted ? null : { nom: dades.nom, fets: 0, quants, part: 0, estat: 'fallada', error: missatge(error) })
    return false
  }
}
