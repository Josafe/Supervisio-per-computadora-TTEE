// El que s'edita a la pantalla d'una càmera i com es passa als filtres del motor, i al revés.
// Sense React, perquè es pugui provar. Qui decideix què es descarta és sempre fauna/filtres.py.
import type { Accio, Filtres, Lloc, Mira, Punt, Regla, Tipus } from '../api.ts'
import { esTipus, MESOS, sIdentifica } from '../text.ts'

export type Us = 'dins' | 'fora'

/** Una zona porta un id propi: així es pot canviar de nom sense perdre qui la fa servir. */
export interface Zona { id: string; nom: string; punts: Punt[] }

export interface ReglaEdicio extends Omit<Regla, 'zones' | 'zones_fora' | 'hores'> {
  activa: boolean // si no, s'ignora, però es recorda què feia
  us: Record<string, Us>
  des: number | null
  fins: number | null
}

export interface Edicio extends Omit<Filtres, 'objectes' | 'zones'> {
  zones: Zona[]
  regles: Partial<Record<Tipus, ReglaEdicio>>
  mira: Mira
  so: boolean
  lloc: Lloc
}

const accioInicial = (tipus: Tipus): Accio => (sIdentifica(tipus) ? 'identifica' : 'registra')

export function edicioDe(filtres: Filtres): Edicio {
  const { objectes, zones, ...resta } = filtres
  const llista = Object.entries(zones).map(([nom, punts], i) => ({ id: `z${i}`, nom, punts }))
  const id = (nom: string) => llista.find((z) => z.nom === nom)?.id ?? nom
  const regles: Edicio['regles'] = {}
  for (const [tipus, regla] of Object.entries(objectes) as [Tipus, Regla][]) {
    const { zones: dins, zones_fora, hores, ...igual } = regla
    regles[tipus] = {
      ...igual,
      activa: regla.accio !== 'ignora',
      accio: regla.accio === 'ignora' ? accioInicial(tipus) : regla.accio,
      us: Object.fromEntries([...dins.map((n) => [id(n), 'dins']), ...zones_fora.map((n) => [id(n), 'fora'])]),
      des: hores[0] ?? null,
      fins: hores[1] ?? null,
    }
  }
  return { ...resta, mira: filtres.mira ?? 'ocells', so: filtres.so ?? true, lloc: filtres.lloc ?? 'ebre', zones: llista, regles }
}

/** El tipus del qual es diu l'espècie. Un ocell també és un animal: no es miren mai alhora. */
export const principal = (mira: Mira): Tipus => (mira === 'animals' ? 'animal' : 'ocell')

/** Si la càmera escolta: ho ha de tenir posat, i ha de mirar ocells o animals. Com Filtres.escolta del motor. */
export const escolta = ({ so = true, mira = 'ocells', objectes }: Filtres) => {
  const regla = objectes[principal(mira)]
  return so && !!regla && regla.accio !== 'ignora'
}

/**
 * Els filtres d'una càmera quan, des de la prova en viu, es diu què se n'ha de fer d'una cosa (RF-36).
 * especie: si se sap. Si no, el tipus. null: les regles d'una càmera no ho saben mirar.
 */
export function ambOrdre(filtres: Filtres, que: { especie?: string | null; nom: string }, ordre: 'avisa' | 'ignora', base: Regla): Filtres | null {
  const { especie, nom } = que
  if (especie) {
    const sense = (llista: string[]) => llista.filter((e) => e !== especie)
    const vigilades = sense(filtres.vigilades), ignorades = sense(filtres.ignorades)
    return { ...filtres, vigilades: ordre === 'avisa' ? [...vigilades, especie] : vigilades, ignorades: ordre === 'ignora' ? [...ignorades, especie] : ignorades }
  }
  if (!esTipus(nom) || sIdentifica(nom) || nom === 'persona') return null
  return { ...filtres, objectes: { ...filtres.objectes, [nom]: { ...(filtres.objectes[nom] ?? base), accio: ordre } } }
}

/** Els tipus que hi pinten alguna cosa: l'altre dels dos principals no es mira. */
export const esTria = (tipus: Tipus, mira: Mira) => !sIdentifica(tipus) || tipus === principal(mira)

/** El primer cop que es miren tots els animals, la regla comença com la dels ocells: mateixes zones i mateix horari. */
export function posaMira(edicio: Edicio, mira: Mira, base: Regla): Edicio {
  const { regles } = edicio, tipus = principal(mira)
  if (regles[tipus]) return { ...edicio, mira }
  const altra = regles[principal(mira === 'animals' ? 'ocells' : 'animals')] ?? { ...reglaNova(tipus, base), confianca: 0.3 }
  return { ...edicio, mira, regles: { ...regles, [tipus]: { ...altra, activa: true } } }
}

export function filtresDe(edicio: Edicio): Filtres {
  const { regles, zones, ...resta } = edicio
  const objectes: Filtres['objectes'] = {}
  for (const [tipus, regla] of Object.entries(regles) as [Tipus, ReglaEdicio][]) {
    const { activa, us, des, fins, ...igual } = regla
    const amb = (quin: Us) => zones.filter((z) => us[z.id] === quin).map((z) => z.nom.trim())
    objectes[tipus] = {
      ...igual,
      accio: activa ? regla.accio : 'ignora',
      zones: amb('dins'),
      zones_fora: amb('fora'),
      hores: des !== null && fins !== null && des !== fins ? [des, fins] : [],
    }
  }
  return { ...resta, objectes, zones: Object.fromEntries(zones.map((z) => [z.nom.trim(), z.punts])) }
}

export function reglaNova(tipus: Tipus, base: Regla): ReglaEdicio {
  const { zones: _dins, zones_fora: _fora, hores: _hores, ...igual } = base
  return { ...igual, accio: accioInicial(tipus), activa: true, us: {}, des: null, fins: null }
}

/** Què li passa al nom d'una zona, o null si és bo. */
export function errorNom(zona: Zona, zones: Zona[]): string | null {
  const nom = zona.nom.trim()
  if (!nom) return 'La zona ha de tenir un nom'
  if (!/^[\p{L}\p{N}_ '’·-]{1,40}$/u.test(nom)) return 'El nom només pot tenir lletres, números, espais, apòstrofs i guions'
  if (zones.some((z) => z.id !== zona.id && z.nom.trim() === nom)) return 'Ja hi ha una zona amb aquest nom'
  return null
}

export function afegeixZona(edicio: Edicio, tipus: Tipus, punts: Punt[]): { edicio: Edicio; id: string } {
  let n = 1
  while (edicio.zones.some((z) => z.id === `n${n}` || z.nom.trim() === `Zona ${n}`)) n++
  const id = `n${n}`, regla = edicio.regles[tipus]
  return {
    id,
    edicio: {
      ...edicio,
      zones: [...edicio.zones, { id, nom: `Zona ${n}`, punts }],
      regles: regla ? { ...edicio.regles, [tipus]: { ...regla, us: { ...regla.us, [id]: 'dins' } } } : edicio.regles,
    },
  }
}

export function treuZona(edicio: Edicio, id: string): Edicio {
  const regles = Object.fromEntries(Object.entries(edicio.regles).map(([tipus, regla]) => {
    const { [id]: _treta, ...us } = regla.us
    return [tipus, { ...regla, us }]
  }))
  return { ...edicio, zones: edicio.zones.filter((z) => z.id !== id), regles }
}

const limita = (v: number) => Math.min(1, Math.max(0, Math.round(v * 10000) / 10000))
export const punt = (x: number, y: number): Punt => [limita(x), limita(y)]

export function mouPunt(edicio: Edicio, id: string, quin: number, nou: Punt): Edicio {
  return { ...edicio, zones: edicio.zones.map((z) => (z.id === id ? { ...z, punts: z.punts.map((p, i) => (i === quin ? nou : p)) } : z)) }
}

export const dinsHorari = (h: number, des: number | null, fins: number | null) =>
  des === null || fins === null || des === fins || (des < fins ? h >= des && h < fins : h >= des || h < fins)

/** La regla en una frase. */
export function frase(tipus: Tipus, regla: ReglaEdicio, zones: Zona[]): string {
  if (!regla.activa) return 'No es mira'
  const amb = (us: Us) => zones.filter((z) => regla.us[z.id] === us).map((z) => `«${z.nom}»`).join(' o ')
  const parts = [sIdentifica(tipus) ? "Diu l'espècie" : regla.accio === 'avisa' ? 'Avisa' : 'Només compta']
  if (amb('dins')) parts.push(`només a ${amb('dins')}`)
  if (amb('fora')) parts.push(`mai a ${amb('fora')}`)
  if (regla.mesos.length) parts.push(regla.mesos.map((m) => MESOS[m - 1]).join(', '))
  if (regla.des !== null && regla.fins !== null && regla.des !== regla.fins) parts.push(`de ${regla.des} a ${regla.fins} h`)
  return parts.join(' · ')
}
