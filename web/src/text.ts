// Textos i dates. Sense React, perquè es pugui provar.
import type { Especie, Objecte, Tipus, TipusTrobat } from './api.ts'

export const MESOS = ['gener', 'febrer', 'març', 'abril', 'maig', 'juny', 'juliol', 'agost', 'setembre', 'octubre',
  'novembre', 'desembre']

export const NOMS_TIPUS: Record<Tipus, { un: string; molts: string }> = {
  ocell: { un: 'Ocell', molts: 'Ocells' }, animal: { un: 'Animal', molts: 'Tots els animals' }, persona: { un: 'Persona', molts: 'Persones' },
  bicicleta: { un: 'Bicicleta', molts: 'Bicicletes' }, cotxe: { un: 'Cotxe', molts: 'Cotxes' },
  moto: { un: 'Moto', molts: 'Motos' }, camió: { un: 'Camió', molts: 'Camions' }, barca: { un: 'Barca', molts: 'Barques' },
  gat: { un: 'Gat', molts: 'Gats' }, gos: { un: 'Gos', molts: 'Gossos' }, cavall: { un: 'Cavall', molts: 'Cavalls' },
  ovella: { un: 'Ovella', molts: 'Ovelles' }, vaca: { un: 'Vaca', molts: 'Vaques' },
}

/** D'aquests se'n diu l'espècie. */
export const sIdentifica = (tipus: TipusTrobat) => tipus === 'ocell' || tipus === 'animal' || tipus === 'cant'

/** El que es respon quan no és el que diu el model. */
export const noHoEs = (tipus: TipusTrobat, grup = false) =>
  tipus === 'cant' ? "No s'hi sent cap animal" : sIdentifica(tipus) ? `${grup ? 'Cap no és un' : 'No és cap'} ${tipus}` : 'No hi és'

export const esVideo = (nom: string) => /\.(mp4|avi|mov|mkv)$/i.test(nom)
export const esSo = (nom: string) => /\.(wav|mp3|m4a|aac|ogg|opus|flac)$/i.test(nom)

export const esTipus = (nom: string): nom is Tipus => Object.hasOwn(NOMS_TIPUS, nom)

/** «de maig» o «d'abril». */
export const deMes = (mes: number) => {
  const nom = MESOS[mes - 1] ?? ''
  return /^[aeiou]/.test(nom) ? `d'${nom}` : `de ${nom}`
}

export const quants = (n: number, un: string, molts: string) => `${n.toLocaleString('ca')} ${n === 1 ? un : molts}`

export const percentatge = (v: number) => `${(100 * v).toLocaleString('ca', { maximumFractionDigits: 1 })} %`

/** «2026-05-14» o una data amb hora → «14 de maig de 2026». */
export function dia(data: string | null): string {
  const parts = data?.match(/^(\d{4})-(\d{2})-(\d{2})/)
  return parts ? `${Number(parts[3])} ${deMes(Number(parts[2]))} de ${parts[1]}` : ''
}

export const mesDe = (data: string | null) => (data ? Number(data.slice(5, 7)) : null)

/** Avui, com el vol un camp de data. */
export function avui(ara = new Date()): string {
  return `${ara.getFullYear()}-${String(ara.getMonth() + 1).padStart(2, '0')}-${String(ara.getDate()).padStart(2, '0')}`
}

/** Per què aquest animal és aquí, amb paraules. */
export function perQue(o: Pick<Objecte, 'resultat' | 'tipus' | 'mes'>, info: Especie | undefined): string {
  const alMes = o.mes && info ? info.mesos[o.mes - 1] ?? 0 : null
  const observacions = alMes === null || !o.mes ? ''
    : alMes === 0 ? ` Al Delta no consta cap observació ${alMesDe(o.mes)}.`
      : ` Al Delta hi ha ${quants(alMes, 'observació', 'observacions')} ${alMesDe(o.mes)}.`
  switch (o.resultat) {
    case 'vigilada': return `Avisa sempre, perquè és a la llista d'espècies vigilades.${observacions}`
    case 'inesperada':
      return `El model n'està prou segur, i ${!info?.recents ? 'al Delta no hi ha observacions recents d\'aquesta espècie.'
        : alMes ? 'al Delta s\'hi ha vist molt poc.' : 'no és habitual al Delta en aquesta època.'}${observacions}`
    case 'poc_vista':
      return `El model n'està prou segur, però al Delta ${info?.recents ? `hi ha molt poques observacions recents (${info.recents})` : 'no hi consta cap observació recent'}. D'aquests animals se'n publiquen poques: no vol dir que sigui rar.`
    case 'nomes_sentida':
      return `Ningú no l'ha vist: només s'ha sentit, i ${!info?.recents ? 'al Delta no hi ha observacions recents d\'aquesta espècie' : 'no és habitual al Delta en aquesta època'}. No avisa fins que algú ho confirmi.${observacions}`
    case 'dubtosa': return 'El model no n\'està prou segur. No avisa fins que algú ho miri.'
    case 'sense_data': return 'No se sap de quin mes és la imatge, i segons el mes seria habitual o no.'
    case 'objecte': return `La càmera està configurada per avisar quan surt: ${NOMS_TIPUS[o.tipus as Tipus].un.toLowerCase()}.`
    default: return ''
  }
}

/** Què ha fet el so amb un ocell que amb la imatge sola era dubtós. */
export function queHiFaElSo(o: Pick<Objecte, 'ajuda'>, nom: (especie: string) => string): string {
  if (!o.ajuda) return ''
  const { abans: [especie, confianca], sentides } = o.ajuda
  const llista = new Intl.ListFormat('ca').format(sentides.map(([e, c]) => `${nom(e)} (${percentatge(c)})`))
  return `En aquell moment se sent ${llista}. Amb la imatge sola, el model deia ${nom(especie)} (${percentatge(confianca)}).`
}

/** Les espècies que el model proposa més vegades en un grup, amb quantes. */
export function propostes(grup: Pick<Objecte, 'proposada'>[], quantes = 4): [string, number][] {
  const compte = new Map<string, number>()
  for (const { proposada } of grup) compte.set(proposada, (compte.get(proposada) ?? 0) + 1)
  return [...compte].sort((a, b) => b[1] - a[1]).slice(0, quantes)
}

const alMesDe = (mes: number) => (/^[aeiou]/.test(MESOS[mes - 1] ?? '') ? `a l'${MESOS[mes - 1]}` : `al ${MESOS[mes - 1]}`)

export const ETIQUETES: Record<string, { to: 'avis' | 'cua'; curta: string; llarga: string }> = {
  vigilada: { to: 'avis', curta: 'Vigilada', llarga: 'Avís: espècie vigilada' },
  inesperada: { to: 'avis', curta: 'Inesperada', llarga: 'Avís: inesperada' },
  objecte: { to: 'avis', curta: 'Avís', llarga: 'Avís de la càmera' },
  dubtosa: { to: 'cua', curta: 'Dubtosa', llarga: 'Per confirmar: dubtosa' },
  poc_vista: { to: 'cua', curta: 'Poc vista', llarga: 'Per confirmar: poc vista' },
  nomes_sentida: { to: 'cua', curta: 'Només sentida', llarga: 'Per confirmar: només sentida' },
  sense_data: { to: 'cua', curta: 'Sense data', llarga: 'Per confirmar: sense data' },
}

/** Un nom de fitxer que no és a la llista: «a.jpg» → «a (2).jpg». */
export function nomLliure(nom: string, fets: ReadonlySet<string>): string {
  const punt = nom.lastIndexOf('.')
  let lliure = nom
  for (let n = 2; fets.has(lliure); n++) lliure = `${nom.slice(0, punt)} (${n})${nom.slice(punt)}`
  return lliure
}

/** Files a CSV. Una cel·la que un full de càlcul prendria per una fórmula s'escapa. */
export function csv(files: (string | number | null)[][]): string {
  const cella = (v: string | number | null) => {
    let text = String(v ?? '')
    if (typeof v === 'string' && /^[=+\-@\t\r]/.test(text)) text = `'${text}`
    return /[",\n;]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text
  }
  return files.map((f) => f.map(cella).join(',')).join('\r\n')
}

/** Sense accents ni majúscules, per comparar el que algú escriu. */
export const pla = (text: string) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim()
