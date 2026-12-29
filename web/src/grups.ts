// De quin grup és cada animal, amb el seu color (RF-34).
import type { Especie, Lloc, Mida, Vist } from './api.ts'
import { majuscula } from './text.ts'

/** [com es diu, color, color de la lletra a sobre]. L'ordre és el del filtre. */
export const GRUPS = {
  invasora: ['Invasores', '#c8143f', '#fff'],
  introduida: ['Introduïdes', '#a8480a', '#fff'],
  resident: ["Autòctones, tot l'any", '#157a3a', '#fff'],
  estival: ["Migratòries d'estiu", '#f2c230', '#0b1a22'],
  hivernant: ["Migratòries d'hivern", '#1d55d6', '#fff'],
  pas: ['Migratòries de pas', '#7a3ad1', '#fff'],
  accidental: ['Hi venen molt poc', '#d64fc0', '#0b1a22'],
  autoctona: ['Altres autòctones', '#3fb8a8', '#0b1a22'],
  domestica: ['Domèstics', '#7c5c35', '#fff'],
  desconeguda: ['Sense classificar', '#51626c', '#fff'],
  planta: ['Plantes', '#b7dc6a', '#0b1a22'],
  objecte: ['Objectes', '#ffffff', '#0b1a22'],
  persona: ['Persones', '#0b1a22', '#fff'],
} as const satisfies Record<string, readonly [string, string, string]>
export type Grup = keyof typeof GRUPS
/** El que no és cap animal va a part: només té el seu color. */
const A_PART: ReadonlySet<Grup> = new Set<Grup>(['planta', 'objecte', 'persona'])
export const GRUPS_ANIMALS = (Object.keys(GRUPS) as Grup[]).filter((g) => !A_PART.has(g))
/** Els que el detector anomena, però que no són fauna salvatge. */
const DOMESTICS: ReadonlySet<string> = new Set(['gat', 'gos', 'cavall', 'ovella', 'vaca'])

/** El grup d'una cosa de la prova en viu. segur: si se sap prou bé quina espècie és. */
export function grupDeVist(o: Pick<Vist, 'nom' | 'mena' | 'especie'>, segur: boolean, fitxa: Classe | undefined, lloc: Lloc): Grup {
  const seu = segur && o.especie ? grupDe(fitxa, lloc) : 'desconeguda'
  if (o.mena === 'planta') return seu === 'invasora' || seu === 'introduida' ? seu : 'planta'
  if (o.mena !== 'animal') return o.mena
  if (DOMESTICS.has(o.nom)) return 'domestica'
  return seu
}

type Classe = Pick<Especie, 'origen' | 'presencia' | 'social' | 'cria'> & Partial<Pick<Especie, 'mida' | 'activitat' | 'on_menja'>>
/** Com es diu cada mida al filtre. Els pesos són els de fauna/fitxes.py. */
export const MIDES: Record<Mida, string> = {
  'molt petita': 'Molt petites, com un pit-roig: fins a 30 g', petita: 'Petites, com una merla: fins a 200 g',
  mitjana: 'Mitjanes, com una gavina: fins a 1 kg', gran: "Grans, com un bernat: d'1 kg en amunt",
}
/** Com es diu cada hàbit al filtre. */
export const HABITS = {
  'diürna': 'Van de dia', crepuscular: 'Van al capvespre i a l\'alba', nocturna: 'Van de nit',
  "a l'aigua": "Mengen a l'aigua", 'a terra': 'Mengen a terra', 'entre la vegetació': 'Mengen entre la vegetació', volant: 'Mengen volant',
} as const
export type Habit = keyof typeof HABITS
export const teHabit = (e: Classe | undefined, habit: Habit) => e?.activitat === habit || !!e?.on_menja?.split(', ').includes(habit)
const PRESENCIES: Record<Exclude<Classe['presencia'], ''>, [Grup, string]> = {
  "tot l'any": ['resident', "hi és tot l'any"],
  estival: ['estival', "migratòria, hi és a l'estiu"],
  hivernant: ['hivernant', "migratòria, hi passa l'hivern"],
  'de pas': ['pas', 'migratòria, hi passa de viatge'],
  accidental: ['accidental', 'hi arriba molt de tant en tant'],
}

/** El que no és d'aquí mana sobre quan hi és. Quan hi és només se sap del delta de l'Ebre. */
export function grupDe(e: Classe | undefined, lloc: Lloc): Grup {
  if (e?.origen === 'invasora') return 'invasora'
  if (e?.origen === 'introduïda') return 'introduida'
  if (e?.presencia && lloc === 'ebre') return PRESENCIES[e.presencia][0]
  return e?.origen ? 'autoctona' : 'desconeguda'
}

/** Per exemple: «Autòctona, migratòria, hi passa l'hivern. Gregària, cria en colònia. Diürna, menja a l'aigua. Mida gran.» Buit si no se'n sap res. */
export function descriu(e: Classe | undefined, lloc: Lloc): string {
  if (!e) return ''
  const viu = [e.origen, lloc === 'ebre' && e.presencia && PRESENCIES[e.presencia][1]], fa = [e.social, e.cria && `cria ${e.cria}`], habits = [e.activitat, e.on_menja && `menja ${e.on_menja.replace(/, ([^,]*)$/, ' i $1')}`], mida = [e.mida && `mida ${e.mida}`]
  return [viu, fa, habits, mida].map((parts) => parts.filter(Boolean).join(', ')).filter(Boolean).map((frase) => `${majuscula(frase)}.`).join(' ')
}
