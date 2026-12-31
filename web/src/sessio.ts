// Qui ha entrat. Viu fora de les pantalles perquè qualsevol petició pot descobrir que l'entrada ha caducat.
import { useSyncExternalStore } from 'react'

/** undefined: encara no se sap. nom: qui ha entrat. dins: si l'entrada encara és bona. convidat: només pot fer la prova en viu. */
export interface Sessio { nom: string | null; dins: boolean; convidat: boolean }

let actual: Sessio | undefined
const qui = new Set<() => void>()

function posa(nova: Sessio) {
  if (actual?.nom === nova.nom && actual.dins === nova.dins && actual.convidat === nova.convidat) return
  actual = nova
  qui.forEach((avisa) => avisa())
}

const CONVIDAT = 'fauna.convidat'
/** Si l'últim que va entrar des d'aquest navegador era un convidat. Sense això, quan la invitació caduca, se li demanaria una contrasenya que no té. */
export const eraConvidat = () => localStorage.getItem(CONVIDAT) === 'si'

export const useSessio = () => useSyncExternalStore((avisa) => { qui.add(avisa); return () => qui.delete(avisa) }, () => actual)
export const haEntrat = ({ nom, convidat }: { nom: string; convidat: boolean }) => {
  if (convidat) localStorage.setItem(CONVIDAT, 'si')
  else localStorage.removeItem(CONVIDAT)
  posa({ nom, convidat, dins: true })
}
export const haSortit = () => posa({ nom: null, dins: false, convidat: false })
/** El servidor diu que cal tornar a entrar. Es recorda qui era, per no perdre el que tenia a mitges. */
export const haCaducat = () => posa({ nom: actual?.nom ?? null, dins: false, convidat: actual?.convidat ?? false })
