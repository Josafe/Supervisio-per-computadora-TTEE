import assert from 'node:assert/strict'
import { test } from 'node:test'
import type { Filtres, Regla } from '../src/api.ts'
import { ambOrdre, afegeixZona, dinsHorari, edicioDe, escolta, errorNom, esTria, filtresDe, frase, mouPunt, posaMira, punt, reglaNova, treuZona } from '../src/configurador/model.ts'

const BASE: Regla = { accio: 'ignora', confianca: 0.5, mida_minima: 0, mida_maxima: 1, zones: [], zones_fora: [], mesos: [], hores: [], segons_minims: 0 }
const quadrat = (x: number): [number, number][] => [[x, 0], [x + 0.1, 0], [x + 0.1, 0.1]]
const FILTRES: Filtres = {
  objectes: {
    ocell: { ...BASE, accio: 'identifica', confianca: 0.3, zones: ['aigua'], zones_fora: ["vora l'illa"], hores: [22, 6], mida_maxima: 0.4 },
    gos: { ...BASE, accio: 'avisa', mesos: [4, 5] }, cotxe: BASE,
  },
  zones: { aigua: quadrat(0), "vora l'illa": quadrat(0.5) }, linia: [0, 0, 1, 1], confianca_minima: 0.7, minim_recents: 3,
  vigilades: ['Ardea alba'], ignorades: ['Pica pica'], mira: 'ocells', so: true, lloc: 'llobregat',
}

test('obrir i desar sense tocar res no canvia cap filtre', () => {
  assert.deepEqual(filtresDe(edicioDe(FILTRES)), FILTRES)
})

test('mirar tots els animals comença amb la regla dels ocells, i es pot tornar enrere', () => {
  const e = edicioDe(FILTRES), tots = posaMira(e, 'animals', BASE), filtres = filtresDe(tots)
  assert.equal(filtres.mira, 'animals')
  assert.deepEqual(filtres.objectes.animal, FILTRES.objectes.ocell)
  assert.deepEqual(filtres.objectes.ocell, FILTRES.objectes.ocell)
  assert.deepEqual((['ocell', 'animal', 'gos'] as const).map((t) => esTria(t, tots.mira)), [false, true, true])
  // La que ja hi era no es torna a copiar.
  const canviada = { ...tots, regles: { ...tots.regles, animal: { ...tots.regles.animal!, confianca: 0.4 } } }
  assert.equal(posaMira(posaMira(canviada, 'ocells', BASE), 'animals', BASE).regles.animal?.confianca, 0.4)
})

test('una càmera escolta si ho té posat i mira ocells o animals', () => {
  const { so: _treta, ...vella } = FILTRES
  assert.equal(edicioDe(vella).so, true)
  assert.deepEqual([escolta(FILTRES), escolta(vella), escolta({ ...FILTRES, so: false }), escolta({ ...FILTRES, objectes: {} })], [true, true, false, false])
})

test('una càmera d\'abans, que no diu què mira, mira ocells', () => {
  const { mira: _treta, ...vella } = FILTRES
  assert.equal(edicioDe(vella).mira, 'ocells')
})

test('apagar una regla la ignora, i en tornar-la a encendre recorda què feia', () => {
  const e = edicioDe(FILTRES), gos = e.regles.gos!
  const apagada = { ...e, regles: { ...e.regles, gos: { ...gos, activa: false } } }
  assert.equal(filtresDe(apagada).objectes.gos?.accio, 'ignora')
  assert.equal(gos.accio, 'avisa')
  assert.equal(e.regles.cotxe?.activa, false)
  assert.equal(e.regles.cotxe?.accio, 'registra')
})

test('canviar el nom d\'una zona no la treu de les regles', () => {
  const e = edicioDe(FILTRES)
  const nova = filtresDe({ ...e, zones: e.zones.map((z) => (z.nom === 'aigua' ? { ...z, nom: ' Llacuna ' } : z)) })
  assert.deepEqual(nova.objectes.ocell?.zones, ['Llacuna'])
  assert.deepEqual(Object.keys(nova.zones), ['Llacuna', "vora l'illa"])
})

test('una zona nova només compta per al tipus obert, i esborrar-la la treu de tot arreu', () => {
  const { edicio, id } = afegeixZona(edicioDe(FILTRES), 'gos', quadrat(0.2))
  assert.deepEqual(filtresDe(edicio).objectes.gos?.zones, ['Zona 1'])
  assert.deepEqual(filtresDe(edicio).objectes.ocell?.zones, ['aigua'])
  assert.equal(afegeixZona(edicio, 'gos', quadrat(0)).edicio.zones.at(-1)?.nom, 'Zona 2')
  assert.deepEqual(filtresDe(treuZona(edicio, id)), FILTRES)
})

test('un punt no surt mai de la imatge', () => {
  assert.deepEqual(punt(-3, 1.2), [0, 1])
  assert.deepEqual(mouPunt(edicioDe(FILTRES), 'z0', 1, punt(0.33333333, 0.5)).zones[0]?.punts[1], [0.3333, 0.5])
})

test('els noms de zona que el motor no acceptaria', () => {
  const zones = edicioDe(FILTRES).zones, amb = (nom: string) => errorNom({ ...zones[0]!, nom }, zones)
  for (const bo of ['aigua', "Vora l'illa petita", 'Cel·la 3', 'àrea-nord_2']) assert.equal(amb(bo), null, bo)
  for (const dolent of ['', '  ', 'a/b', 'x'.repeat(41), "vora l'illa ", '<b>']) assert.ok(amb(dolent), dolent)
})

test("l'horari passa de mitjanit i només compta amb les dues hores", () => {
  assert.deepEqual([21, 22, 3, 6].map((h) => dinsHorari(h, 22, 6)), [false, true, true, false])
  assert.equal(dinsHorari(12, 22, null), true)
  const e = edicioDe(FILTRES)
  assert.deepEqual(filtresDe({ ...e, regles: { ocell: { ...e.regles.ocell!, fins: null } } }).objectes.ocell?.hores, [])
})

test('la frase de cada regla', () => {
  const e = edicioDe(FILTRES)
  assert.equal(frase('ocell', e.regles.ocell!, e.zones), "Diu l'espècie · només a «aigua» · mai a «vora l'illa» · de 22 a 6 h")
  assert.equal(frase('gos', e.regles.gos!, e.zones), 'Avisa · abril, maig')
  assert.equal(frase('cotxe', e.regles.cotxe!, e.zones), 'No es mira')
  assert.equal(frase('persona', reglaNova('persona', BASE), []), 'Només compta')
})

test('dir a una càmera què ha de fer amb una cosa vista en viu', () => {
  const ibis = 'Threskiornis aethiopicus', avisa = ambOrdre(FILTRES, { especie: ibis, nom: 'ocell' }, 'avisa', BASE)!
  assert.ok(avisa.vigilades.includes(ibis) && !avisa.ignorades.includes(ibis))
  const ignora = ambOrdre(avisa, { especie: ibis, nom: 'ocell' }, 'ignora', BASE)!
  assert.ok(ignora.ignorades.includes(ibis) && !ignora.vigilades.includes(ibis))
  assert.deepEqual(ambOrdre(ignora, { especie: ibis, nom: 'ocell' }, 'ignora', BASE)!.ignorades, ignora.ignorades)
  assert.deepEqual(ambOrdre(FILTRES, { nom: 'barca' }, 'avisa', BASE)!.objectes.barca, { ...BASE, accio: 'avisa' })
  assert.deepEqual(ambOrdre(FILTRES, { nom: 'gos' }, 'ignora', BASE)!.objectes.gos, { ...FILTRES.objectes.gos, accio: 'ignora' })
  for (const nom of ['persona', 'tassa', 'ocell']) assert.equal(ambOrdre(FILTRES, { nom }, 'avisa', BASE), null, nom)
})
