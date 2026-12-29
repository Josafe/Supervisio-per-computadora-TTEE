// Què vol veure qui mira en viu, i què s'ha de buscar perquè surti (RF-42).
import type { Vist } from './api.ts'
import { TORNS } from './torns.ts'

/** L'ordre és el de la pantalla. */
export const CLASSES = {
  aus: 'Aus', animals: 'Altres animals', plantes: 'Plantes i algues', vehicles: 'Vehicles', objectes: 'Objectes', persones: 'Persones',
} as const
export type Classe = keyof typeof CLASSES
export const TOTES = Object.keys(CLASSES) as Classe[]
export const D_ENTRADA: readonly Classe[] = ['aus']

const VEHICLES: ReadonlySet<string> = new Set(['bicicleta', 'cotxe', 'moto', 'avió', 'autobús', 'tren', 'camió', 'barca'])

/** El servidor en diu «ocell» quan l'espècie ho és, o quan no la sap i sembla un ocell. */
export function classeDe({ mena, nom }: Pick<Vist, 'mena' | 'nom'>): Classe {
  if (mena === 'animal') return nom === 'ocell' ? 'aus' : 'animals'
  if (mena === 'planta') return 'plantes'
  if (mena === 'persona') return 'persones'
  return VEHICLES.has(nom) ? 'vehicles' : 'objectes'
}

const NATURA = 'animals=true'
export const TOTS = '' // tots els objectes, per torns

/**
 * Què es busca a cada imatge, per torns. Els vehicles, la gent i alguns objectes surten sempre, sense demanar-los.
 * Les aus també demanen la cerca de natura: sense, moltes de les que són lluny no es troben (docs/resultats.md, 38).
 * objectes: TOTS o un sol grup, com «coses=roba».
 */
export function tornsDe(tria: ReadonlySet<Classe>, objectes: string): readonly string[] {
  const natura = tria.has('aus') || tria.has('animals') || tria.has('plantes')
  const coses = !tria.has('objectes') ? [] : objectes === TOTS ? TORNS.filter((t) => t !== NATURA) : [objectes]
  if (natura && coses.length > 1) return TORNS
  return natura || coses.length ? [...(natura ? [NATURA] : []), ...coses] : ['']
}

/** Sempre n'hi ha d'haver una de triada. */
export function canvia(tria: ReadonlySet<Classe>, classe: Classe): ReadonlySet<Classe> {
  const nova = new Set(tria)
  if (!nova.delete(classe)) nova.add(classe)
  return nova.size ? nova : tria
}
