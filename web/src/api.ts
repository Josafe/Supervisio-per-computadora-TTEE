// El que retorna l'API de fauna/api.py i com se li demana.
import { haCaducat } from './sessio.ts'

export type Tipus =
  | 'ocell' | 'animal' | 'persona' | 'bicicleta' | 'cotxe' | 'moto' | 'camió' | 'barca' | 'gat' | 'gos' | 'cavall' | 'ovella' | 'vaca'
/** El que es troba: un objecte que es veu o un animal que només se sent. */
export type TipusTrobat = Tipus | 'cant'
export type Accio = 'identifica' | 'avisa' | 'registra' | 'ignora'
/** Què mira una càmera: només ocells, o tots els animals (només a les fotos). */
export type Mira = 'ocells' | 'animals'
/** On és una càmera. Diu quines espècies hi són normals (RF-33). */
export type Lloc = 'ebre' | 'llobregat'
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
  lloc?: Lloc // ni això: són a l'Ebre
}

export type Mida = 'molt petita' | 'petita' | 'mitjana' | 'gran'

export interface Especie {
  especie: string
  nom: string
  grup: string
  llocs: Record<Lloc, AlLloc>
  // El que no se sap és '' (RF-34).
  origen: 'autòctona' | 'introduïda' | 'invasora' | ''
  presencia: "tot l'any" | 'estival' | 'hivernant' | 'de pas' | 'accidental' | '' // al delta de l'Ebre
  social: 'gregària' | 'en parella' | 'solitària' | ''
  cria: 'en colònia' | 'en colònia laxa' | 'sola' | ''
  // Els hàbits, només d'ocells (RF-45).
  activitat: 'diürna' | 'crepuscular' | 'nocturna' | ''
  on_menja: string // un o més de HABITS (grups.ts), separats per ", "
  /** Si algú l'ha afegit des de l'aplicació, com l'ha descrit (RF-36). */
  propi: string | null
  fitxa: boolean
  mida: Mida | '' // només se sap d'ocells
}

/** El que se'n diu, d'on surt i de qui és la foto (RF-35). El que no se sap és ''. */
export interface Fitxa {
  resum: string
  com_es: string
  on_viu: string
  menja: string
  cria: string
  llargada: string // cm
  pes: string // g
  menu: string
  conservacio: string
  article: string
  revisio: string
  foto: boolean
  foto_autor: string
  foto_llicencia: string
  foto_pagina: string
}

export type Mena = 'animal' | 'planta' | 'objecte'
/** Una cosa afegida des de l'aplicació (RF-36). cerca: el nom científic o, d'un objecte, el nom en anglès. */
export interface Propi {
  id: number
  mena: Mena
  nom: string
  cerca: string
  grup: string
  descripcio: string
  avisa: boolean
  acceptat: boolean
  qui: string
  creat: string
  fotos: number[]
}

/** El que se sap d'una espècie en un lloc. */
export interface AlLloc {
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
  directe: boolean
  font: string | null // l'adreça, sense la contrasenya
  connexio: Connexio | null
  punt: PuntMapa | null
  /** Si es mou pel paisatge en lloc d'estar quieta (RF-51). */
  recorre: boolean
  moviment: (Moviment & { te_clau: boolean }) | null
}

/** pan i tilt de cantó a cantó, en graus. */
export type Tros = [number, number, number, number]
/** Com es mou una càmera: vegeu fauna/ronda.py. clau: null si no es canvia; no torna mai del servidor. */
export interface Moviment {
  adreca: string; usuari: string; clau: string | null
  alcada: number; a_prop: number; lluny: number; des: number; fins: number
  pan: [number, number]; tilt: [number, number]; focal: [number, number]; camp: number
  vetades: Tros[]
}
export interface CapOn { pan: number; tilt: number; focal: number }
export interface Vista extends CapOn { tros: Tros; imatge: string }

/** On és una càmera al mapa (RF-50). zona: només se'n sap el quadre, i el punt n'és el centre. */
export interface PuntMapa { lat: number; lon: number; zona: boolean }

export interface AlMapa {
  id: number
  nom: string
  punt: PuntMapa
  connexio: Connexio['estat'] | null
  /** ultima és null si és una espècie amenaçada, o que no se sap si ho és. */
  especies: { especie: string; vegades: number; sentides: number; ultima: string | null }[]
}

/** Com va una càmera en directe. segons: el vídeo que ha arribat. mirats: el que s'ha passat a analitzar. */
export interface Connexio {
  estat: 'connectant' | 'connectada' | 'tallada'
  error: string | null
  des_de: string | null
  ultim: string | null
  segons: number
  mirats: number
  /** El que li passa a la imatge, si ja fa estona (RF-28). */
  problema: { titol: string; text: string; des_de: string } | null
  /** Per on va una que recorre el paisatge. volta: els segons de l'última. */
  ronda: { lloc: number; llocs: number; voltes: number; volta: number | null; imatges: number } | null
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
  directe: boolean
}

export interface AnalisiSencera extends Analisi {
  fitxers: { numero: number; nom: string; rebut: boolean; error: string | null; te_video: boolean }[]
}

export interface Objecte {
  id: number
  analisi: number
  analisi_nom: string
  camera: number | null
  camera_nom: string | null
  lloc: Lloc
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
  /** D'una càmera en directe: en quants trossos més ha sortit, i l'últim cop. */
  repeticions: number
  ultim_cop: string | null
  /** Quants ocells de la mateixa espècie hi havia junts, com a mínim (RF-55). null: no se sap. */
  alhora: number | null
}

/** El que falta per repassar. Un cas és un objecte sol o, si en surten molts de dubtosos alhora, un grup. */
export interface PerRepassar {
  total: number
  objectes: number
  casos: Objecte[][]
}

/** Què ha encertat el sistema en el que ja ha repassat una persona. «identificats» són tots menys els «No ho sé». */
export interface Encerts {
  repassats: number
  identificats: number
  encerts: number
  avisos: number
  avisos_certs: number
  de_la_cua: number
}

export interface EspecieVista {
  especie: string
  vegades: number
  sentides: number
  confirmades: number
  avisen: number
  alhora: number | null
  primera: string | null
  ultima: string | null
  objecte: number | null
  lloc: Lloc // el de l'última vegada
}

/** Un animal de la col·lecció de qui ha entrat (RF-37). versio: 0 si no en té cap foto. */
export interface VistMeu {
  especie: string
  primera: string
  ultima: string
  dies: number
  versio: number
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
  { metode = 'GET', dades, cos, senyal, caduca }: { metode?: string; dades?: unknown; cos?: Blob; senyal?: AbortSignal; /** Mil·lisegons. */ caduca?: number } = {},
): Promise<T> {
  let resposta: Response, text = ''
  const talla = new AbortController(), plega = () => talla.abort(), rellotge = caduca && setTimeout(plega, caduca)
  if (senyal?.aborted) plega()
  senyal?.addEventListener('abort', plega)
  try {
    resposta = await fetch(`/api${cami}`, {
      method: metode,
      body: cos ?? (dades === undefined ? null : JSON.stringify(dades)),
      headers: dades === undefined ? {} : { 'Content-Type': 'application/json' },
      signal: talla.signal,
    })
    text = await resposta.text() // també es pot tallar a mitges
  } catch (error) {
    if (senyal?.aborted) throw error
    throw new ErrorApi(talla.signal.aborted ? 'La resposta ha trigat massa: potser hi ha poca cobertura' : 'El servidor no respon', 0)
  } finally {
    clearTimeout(rellotge)
    senyal?.removeEventListener('abort', plega)
  }
  if (!resposta.ok) throw errorDe(text, resposta.status)
  return (resposta.status === 204 ? undefined : JSON.parse(text)) as T
}

export const retall = (id: number) => `/api/objectes/${id}/retall`
export const so = (id: number) => `/api/objectes/${id}/so`
export const fotoFitxa = (especie: string) => `/api/fitxes/${encodeURIComponent(especie)}/foto`
export const fotoVist = (v: VistMeu) => `/api/colleccio/${encodeURIComponent(v.especie)}/foto?v=${v.versio}`
export const fotoPropia = (id: number) => `/api/propis/fotos/${id}`
export const fotoCamera = (c: Camera) => (c.foto.versio ? `/api/cameres/${c.id}/foto?v=${c.foto.versio}` : null)

/** Una cosa que es veu en una imatge de la prova en viu (RF-29). La caixa va de 0 a 1. */
export interface Plomatge {
  /** Què es mira d'aquesta espècie. */
  prova: 'sexe' | 'edat' | 'plomatge'
  /** «mascle», «jove», «estiu»… null si no es veu prou clar. */
  etiqueta: string | null
  seguretat: number | null
}

export interface Vist {
  nom: string
  mena: Mena | 'persona'
  /** Si es busca a cada imatge. El que no, només quan toca. */
  rapid: boolean
  caixa: [number, number, number, number]
  confianca: number
  especie: string | null
  seguretat: number | null
  /** Les més probables, amb la seguretat de cada una. */
  podria_ser: [string, number][]
  vigilada: boolean
  /** Què en farien les regles de la càmera triada. null si no se'n tria cap, o si cap regla no ho pot mirar. */
  regla: Decisio | null
  /** Dels objectes, què són. */
  descripcio: string | null
  /** null si d'aquesta espècie no se'n sap. Un servidor d'abans de RF-47 no ho diu. */
  plomatge?: Plomatge | null
}
