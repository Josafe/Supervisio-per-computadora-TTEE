// Textos i dates. Sense React, perquè es pugui provar.
import type { AlLloc, Connexio, Encerts, Lloc, Mena, Objecte, Tipus, TipusTrobat, Vist } from './api.ts'

export const MESOS = ['gener', 'febrer', 'març', 'abril', 'maig', 'juny', 'juliol', 'agost', 'setembre', 'octubre',
  'novembre', 'desembre']

export const NOMS_TIPUS: Record<Tipus, { un: string; molts: string }> = {
  ocell: { un: 'Ocell', molts: 'Ocells' }, animal: { un: 'Animal', molts: 'Tots els animals' }, persona: { un: 'Persona', molts: 'Persones' },
  bicicleta: { un: 'Bicicleta', molts: 'Bicicletes' }, cotxe: { un: 'Cotxe', molts: 'Cotxes' },
  moto: { un: 'Moto', molts: 'Motos' }, camió: { un: 'Camió', molts: 'Camions' }, barca: { un: 'Barca', molts: 'Barques' },
  gat: { un: 'Gat', molts: 'Gats' }, gos: { un: 'Gos', molts: 'Gossos' }, cavall: { un: 'Cavall', molts: 'Cavalls' },
  ovella: { un: 'Ovella', molts: 'Ovelles' }, vaca: { un: 'Vaca', molts: 'Vaques' },
}

export const MENES: Record<Mena, { un: string; molts: string }> = {
  animal: { un: 'Animal', molts: 'Animals' }, planta: { un: 'Planta', molts: 'Plantes' }, objecte: { un: 'Objecte', molts: 'Objectes' },
}

/** De quina mena és un tipus que miren les càmeres. */
export const menaDe = (tipus: Tipus): Mena | 'persona' =>
  tipus === 'persona' ? 'persona' : ['ocell', 'animal', 'gat', 'gos', 'cavall', 'ovella', 'vaca'].includes(tipus) ? 'animal' : 'objecte'

export const GRUPS_ANIMAL: Record<string, string> = {
  ocell: 'Ocell', mamífer: 'Mamífer', rèptil: 'Rèptil', amfibi: 'Amfibi', peix: 'Peix', crustaci: 'Cranc, gamba o un altre crustaci',
  cargol: 'Cargol o llimac', bivalve: 'Musclo, cloïssa o un altre bivalve', medusa: 'Medusa, anemone o corall', altres: 'Insecte, pop, estrella de mar o un altre animal',
}

/** Si un grup del catàleg no és d'animals. Les càmeres encara no miren plantes: només la prova en viu. */
export const esPlanta = (grup: string | undefined) => grup === 'planta' || grup === 'alga'

/** «190» → «190 g», «2750» → «2,8 kg». */
export const pes = (grams: string) => (!grams ? '' : Number(grams) >= 1000 ? `${(Number(grams) / 1000).toLocaleString('ca', { maximumFractionDigits: 1 })} kg` : `${grams.replace('.', ',')} g`)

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

/** «45 s», «12 min» o «3 h 20 min». */
export function durada(segons: number): string {
  const minuts = Math.round(segons / 60)
  if (Math.round(segons) < 60) return `${Math.round(segons)} s`
  return minuts < 60 ? `${minuts} min` : `${Math.floor(minuts / 60)} h${minuts % 60 ? ` ${minuts % 60} min` : ''}`
}

/** Quina part del que envia la càmera s'ha arribat a mirar. */
export const queSHaMirat = ({ segons, mirats }: Connexio) =>
  !mirats ? "S'està gravant el primer tros." : `S'ha mirat el ${Math.round((100 * mirats) / segons)} % del que ha enviat: ${durada(mirats)} de ${durada(segons)}.`

export const CONNEXIO: Record<Connexio['estat'], [string, 'ok' | 'neutre' | 'avis']> = {
  connectada: ['En directe', 'ok'], connectant: ['Connectant…', 'neutre'], tallada: ['Sense connexió', 'avis'],
}

/** Avui, com el vol un camp de data. */
export function avui(ara = new Date()): string {
  return `${ara.getFullYear()}-${String(ara.getMonth() + 1).padStart(2, '0')}-${String(ara.getDate()).padStart(2, '0')}`
}

export const LLOCS: Record<Lloc, string> = { ebre: "delta de l'Ebre", llobregat: 'delta del Llobregat' }

/** Per què aquest animal és aquí, amb paraules. info: el que se'n sap al lloc on s'ha vist. */
export function perQue(o: Pick<Objecte, 'resultat' | 'tipus' | 'mes' | 'lloc'>, info: AlLloc | undefined): string {
  const aqui = `al ${LLOCS[o.lloc]}`
  const alMes = o.mes && info ? info.mesos[o.mes - 1] ?? 0 : null
  const observacions = alMes === null || !o.mes ? ''
    : alMes === 0 ? ` Al ${LLOCS[o.lloc]} no consta cap observació ${alMesDe(o.mes)}.`
      : ` Al ${LLOCS[o.lloc]} hi ha ${quants(alMes, 'observació', 'observacions')} ${alMesDe(o.mes)}.`
  switch (o.resultat) {
    case 'vigilada': return `Avisa sempre, perquè és a la llista d'espècies vigilades.${observacions}`
    case 'inesperada':
      return `El model n'està prou segur, i ${!info?.recents ? `${aqui} no hi ha observacions recents d'aquesta espècie.`
        : alMes ? `${aqui} s'hi ha vist molt poc.` : `no és habitual ${aqui} en aquesta època.`}${observacions}`
    case 'poc_vista':
      return `El model n'està prou segur, però ${aqui} ${info?.recents ? `hi ha molt poques observacions recents (${info.recents})` : 'no hi consta cap observació recent'}. D'aquests animals se'n publiquen poques: no vol dir que sigui rar.`
    case 'nomes_sentida':
      return `Ningú no l'ha vist: només s'ha sentit, i ${!info?.recents ? `${aqui} no hi ha observacions recents d'aquesta espècie` : `no és habitual ${aqui} en aquesta època`}. No avisa fins que algú ho confirmi.${observacions}`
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

/** Un animal que es queda davant d'una càmera en directe surt un sol cop. D'un grup, mana l'últim que s'ha vist. */
export function encaraHiEra(cas: Pick<Objecte, 'tipus' | 'repeticions' | 'ultim_cop'>[]): string {
  const o = cas.filter((c) => c.ultim_cop).sort((a, b) => Date.parse(b.ultim_cop!) - Date.parse(a.ultim_cop!))[0]
  if (!o) return ''
  return `S'ha tornat a ${o.tipus === 'cant' ? 'sentir' : 'veure'} en ${quants(o.repeticions, 'tros', 'trossos')} més. L'últim, a les ${o.ultim_cop!.slice(11, 16)}.`
}

/** Sempre com a mínim: en un grup gran, o si són petits, se'n perden (docs/resultats.md, 57). */
export const quantsAlhora = (alhora: number | null | undefined) => (alhora && alhora > 1 ? `Com a mínim ${alhora.toLocaleString('ca')} alhora` : '')

/** Els encerts en frases. El que no té cap cas no es diu. */
export function queHaEncertat(e: Encerts): string[] {
  return [
    e.identificats > 0 && `El nom era bo en ${e.encerts.toLocaleString('ca')} de ${quants(e.identificats, 'cas repassat', 'casos repassats')}.`,
    e.avisos > 0 && `Calia avisar en ${e.avisos_certs.toLocaleString('ca')} de ${quants(e.avisos, 'avís', 'avisos')}.`,
    e.de_la_cua > 0 && `${quants(e.de_la_cua, 'dubte havia', 'dubtes havien')} de ser un avís.`,
    e.repassats > e.identificats && `En ${quants(e.repassats - e.identificats, 'cas', 'casos')} no s'ha sabut què era.`,
  ].filter((frase) => frase !== false)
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

export const majuscula = (text: string) => (text[0] ?? '').toUpperCase() + text.slice(1)
/** El nom d'una cosa vista en viu. L'espècie només es diu si n'està prou segur: ho diuen les regles o, si no n'hi ha, val el 70 %. Si no, un nom dubtós sembla inventat (RF-49). */
export function queEs(o: Pick<Vist, 'nom' | 'especie' | 'seguretat' | 'regla'>, nom: (especie: string) => string): string {
  if (!o.especie) return majuscula(o.nom)
  return segurQue(o) ? majuscula(nom(o.especie)) : `${majuscula(o.nom)} per confirmar`
}

/** Entre quines espècies dubta. Buit si no dubta o si no en té cap idea. */
export function entreQuines(o: Pick<Vist, 'especie' | 'seguretat' | 'regla' | 'podria_ser'>, nom: (especie: string) => string): string {
  if (segurQue(o) || !o.podria_ser.length) return ''
  const noms = o.podria_ser.map(([e]) => { const es = nom(e); return es === e ? es : es[0]!.toLowerCase() + es.slice(1) }) // el nom científic sí que va amb majúscula
  return noms.length === 1 ? `Pot ser ${noms[0]}, o una altra cosa.` : `Pot ser ${new Intl.ListFormat('ca', { type: 'disjunction' }).format(noms)}.`
}

/** Si se sap prou bé quina espècie és una cosa vista en viu. */
export const segurQue = (o: Pick<Vist, 'especie' | 'seguretat' | 'regla'>) => !!o.especie && (o.regla ? o.regla.resultat !== 'dubtosa' : o.seguretat! >= 0.7)

/** Si el que es veu també se sent. No canvia el nom: el que canta pot ser un altre. */
export function quiCanta(o: Pick<Vist, 'especie' | 'seguretat' | 'regla' | 'podria_ser'>, sents: ReadonlySet<string>, nom: (especie: string) => string): string {
  if (segurQue(o)) return sents.has(o.especie!) ? 'Ara també se sent.' : ''
  const canten = o.podria_ser.filter(([e]) => sents.has(e)).map(([e]) => nom(e))
  return canten.length ? `Ara se sent ${new Intl.ListFormat('ca').format(canten)}: potser és això.` : ''
}

/** Què farien les regles d'una càmera amb una cosa vista en viu. */
export function queEnFan(regla: Vist['regla']): { text: string; to: 'avis' | 'cua' | 'ok' | 'neutre' } {
  if (!regla) return { text: 'Cap regla no ho mira', to: 'neutre' }
  if (regla.grup === 'avis') return { text: 'Avisaria', to: 'avis' }
  if (regla.grup === 'cua') return { text: `Per confirmar: ${ETIQUETES[regla.resultat]?.curta.toLowerCase() ?? regla.resultat}`, to: 'cua' }
  if (regla.grup === 'descartat') return { text: `No compta: ${regla.motiu}`, to: 'neutre' }
  return regla.resultat === 'habitual' ? { text: 'Habitual, no avisa', to: 'ok' } : { text: 'Es compta, no avisa', to: 'ok' }
}
