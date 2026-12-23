// Qui ha entrat. Viu fora de les pantalles perquè qualsevol petició pot descobrir que l'entrada ha caducat.
import { useSyncExternalStore } from 'react'

/** undefined: encara no se sap. nom: qui ha entrat. dins: si l'entrada encara és bona. */
export interface Sessio { nom: string | null; dins: boolean }

let actual: Sessio | undefined
const qui = new Set<() => void>()

function posa(nova: Sessio) {
  if (actual?.nom === nova.nom && actual.dins === nova.dins) return
  actual = nova
  qui.forEach((avisa) => avisa())
}

export const useSessio = () => useSyncExternalStore((avisa) => { qui.add(avisa); return () => qui.delete(avisa) }, () => actual)
export const haEntrat = (nom: string) => posa({ nom, dins: true })
export const haSortit = () => posa({ nom: null, dins: false })
/** El servidor diu que cal tornar a entrar. Es recorda qui era, per no perdre el que tenia a mitges. */
export const haCaducat = () => posa({ nom: actual?.nom ?? null, dins: false })
