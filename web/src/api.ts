// El que retorna l'API de fauna/api.py i com se li demana.
import { haCaducat } from './sessio.ts'

export type Tipus =
  | 'ocell' | 'animal' | 'persona' | 'bicicleta' | 'cotxe' | 'moto' | 'camió' | 'barca' | 'gat' | 'gos' | 'cavall' | 'ovella' | 'vaca'
/** El que es troba: un objecte que es veu o un animal que només se sent. */
export type TipusTrobat = Tipus | 'cant'
export type Accio = 'identifica' | 'avisa' | 'registra' | 'ignora'
/** Què mira una càmera: només ocells, o tots els animals (només a les fotos). */
export type Mira = 'ocells' | 'animals'
export type Punt = [number, number]
export type Veredicte = 'confirmada' | 'corregida' | 'no_ocell' | 'no_se'

export interface Regla {
  accio: Accio
  confianca: number
  mida_minima: number
  mida_maxima: number
  zones: string[]
  zones_fora: string[]
  mesos: number[]
  hores: number[]
  segons_minims: number
}

export interface Filtres {
  objectes: Partial<Record<Tipus, Regla>>
  zones: Record<string, Punt[]>
  linia: number[]
  confianca_minima: number
  minim_recents: number
  vigilades: string[]
  ignorades: string[]
  mira?: Mira // les càmeres d'abans no ho diuen: ocells
  so?: boolean // ni això: escolten
}

export interface Especie {
  especie: string
  nom: string
  grup: string
  vigilada: boolean
  recents: number
  mesos: number[]
}

export interface Cataleg {
  accions: Record<Tipus, Accio[]>
  regla: Regla
  especies: Especie[]
  extensions: string[]
}

export interface Camera {
  id: number
  nom: string
  filtres: Filtres
  foto: {
    estat: 'cap' | 'pendent' | 'feta' | 'fallada'
    error: string | null
    versio: string | null
    mida?: [number, number]
    mes?: number | null
    hora?: number | null
    tots?: boolean | null // si s'hi han buscat tots els animals, i no només ocells
  }
  avisos: number
  per_repassar: number
  ultima: { id: number; nom: string; data: string | null; acabada: string } | null
}

export type EstatAnalisi = 'preparant' | 'pendent' | 'en_marxa' | 'feta' | 'fallada' | 'cancellada'

export interface Analisi {
  id: number
  nom: string
  creada: string
  acabada: string | null
  estat: EstatAnalisi
  fet: number
  total: number
  error: string | null
  data: string | null
  mes: number | null
  filtres_nom: string
  camera: number | null
  camera_nom: string | null
  fitxers_total: number
  videos: number
  sons: number
  objectes: number
  avisos: number
  cua: number
  per_repassar: number
}

export interface AnalisiSencera extends Analisi {
  fitxers: { numero: number; nom: string; rebut: boolean; error: string | null }[]
}

export interface Objecte {
  id: number
  analisi: number
  analisi_nom: string
  camera: number | null
  camera_nom: string | null
  fitxer: string
  tipus: TipusTrobat
  data: string | null
  mes: number | null
  proposada: string
  confianca: number
  resultat: string
  altres: string[]
  primer_segon: number | null
  te_retall: boolean
  te_so: boolean
  /** En un ocell dubtós d'un vídeo: què deia la imatge sola i què s'hi sentia. */
  ajuda: { abans: [string, number]; sentides: [string, number][] } | null
  veredicte: Veredicte | null
  especie: string | null
  resultat_repas: string | null
}

/** El que falta per repassar. Un cas és un objecte sol o, si en surten molts de dubtosos alhora, un grup. */
export interface PerRepassar {
  total: number
  objectes: number
  casos: Objecte[][]
}

export interface EspecieVista {
  especie: string
  vegades: number
  sentides: number
  confirmades: number
  avisen: number
  primera: string | null
  ultima: string | null
  objecte: number | null
}

export interface Decisio {
  resultat: string
  grup: 'avis' | 'cua' | 'descartat' | string
  motiu: string | null
}

export interface ObjecteProvat {
  tipus: Tipus
  confianca: number
  especie: string | null
  caixa: [number, number, number, number]
  abans: Decisio
  ara: Decisio
}

export class ErrorApi extends Error {
  codi: number // 0: no hi ha hagut resposta
  constructor(missatge: string, codi: number) {
    super(missatge)
    this.codi = codi
  }
}

export function missatge(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

/** L'error d'una resposta. Si diu que no s'ha entrat, es torna a demanar l'entrada. */
export function errorDe(cos: string, codi: number): ErrorApi {
  if (codi === 401) haCaducat()
  return new ErrorApi(textError(cos, codi), codi)
}

/** El text d'una resposta d'error. Si és la llista de validació de FastAPI, no diu res a qui ho llegeix. */
export function textError(cos: string, codi: number): string {
  try {
    const { detail } = JSON.parse(cos) as { detail: unknown }
    if (typeof detail === 'string') return detail[0]?.toUpperCase() + detail.slice(1)
  } catch { /* no és JSON */ }
  return codi === 422 ? 'Hi ha alguna dada que no és vàlida' : `El servidor ha fallat (${codi})`
}

export async function demana<T>(
  cami: string,
  { metode = 'GET', dades, cos, senyal }: { metode?: string; dades?: unknown; cos?: Blob; senyal?: AbortSignal } = {},
): Promise<T> {
  let resposta: Response
  try {
    resposta = await fetch(`/api${cami}`, {
      method: metode,
      body: cos ?? (dades === undefined ? null : JSON.stringify(dades)),
      headers: dades === undefined ? {} : { 'Content-Type': 'application/json' },
      signal: senyal ?? null,
    })
  } catch (error) {
    if (senyal?.aborted) throw error
    throw new ErrorApi('El servidor no respon', 0)
  }
  if (!resposta.ok) throw errorDe(await resposta.text(), resposta.status)
  return (resposta.status === 204 ? undefined : await resposta.json()) as T
}

export const retall = (id: number) => `/api/objectes/${id}/retall`
export const so = (id: number) => `/api/objectes/${id}/so`
export const fotoCamera = (c: Camera) => (c.foto.versio ? `/api/cameres/${c.id}/foto?v=${c.foto.versio}` : null)
