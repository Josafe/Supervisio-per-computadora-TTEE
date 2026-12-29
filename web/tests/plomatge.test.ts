import assert from 'node:assert/strict'
import { test } from 'node:test'
import type { Vist } from '../src/api.ts'
import { curt, frase, OBLIDA, Plomatges, SEPARADES } from '../src/plomatge.ts'

const v = (etiqueta: string | null, x = 0, especie = 'Turdus merula'): Vist => ({
  nom: 'ocell', mena: 'animal', rapid: true, caixa: [x, 0, x + 0.2, 0.2], confianca: 0.9, especie, seguretat: 0.9, podria_ser: [], vigilada: false, regla: null, descripcio: null,
  plomatge: { prova: 'sexe', etiqueta, seguretat: 0.9 },
})
const diu = (vistos: Vist[]) => vistos.map((o) => o.plomatge!.etiqueta)

test('cal que ho diguin dues imatges separades, i després no es perd', () => {
  const p = new Plomatges()
  assert.deepEqual(diu(p.mira([v('mascle')], 0)), [null])
  assert.deepEqual(diu(p.mira([v('mascle')], SEPARADES - 1)), [null])
  assert.deepEqual(diu(p.mira([v('mascle')], SEPARADES)), ['mascle'])
  assert.deepEqual(diu(p.mira([v(null)], 900)), ['mascle']) // en aquesta no es veia clar
})

test('una errada sola no canvia res, i si no es posen d\'acord no es diu', () => {
  const p = new Plomatges(), segueix = (etiquetes: string[], des: number) => etiquetes.map((e, i) => diu(p.mira([v(e)], des + 500 * i))[0])
  assert.deepEqual(segueix(['mascle', 'mascle', 'mascle', 'mascle', 'femella'], 0), [null, 'mascle', 'mascle', 'mascle', 'mascle'])
  assert.deepEqual(segueix(['femella', 'femella'], 2500), [null, null])
})

test('dues aus de la mateixa espècie no es barregen', () => {
  const p = new Plomatges(), parella = () => [v('mascle'), v('femella', 0.5)]
  p.mira(parella(), 0)
  assert.deepEqual(diu(p.mira(parella().reverse(), 500)), ['femella', 'mascle'])
})

test('una de sola és la mateixa encara que es mogui, però s\'oblida quan fa estona que no hi és', () => {
  const p = new Plomatges()
  p.mira([v('mascle')], 0)
  assert.deepEqual(diu(p.mira([v('mascle', 0.7)], 500)), ['mascle'])
  assert.deepEqual(diu(p.mira([v('femella', 0.7, 'Passer domesticus')], 1000)), [null])
  assert.deepEqual(diu(p.mira([v('mascle')], 501 + OBLIDA)), [null])
})

test('amb paraules', () => {
  assert.equal(curt(v('mascle')), ' · mascle')
  assert.equal(curt({ ...v('mascle'), seguretat: 0.5 }), '')
  assert.equal(curt({ ...v('estiu') }), " · plomatge d'estiu")
  assert.match(frase(v('femella')), /jove/)
  assert.match(frase(v(null)), /encara no es veu/)
  assert.match(frase({ ...v(null), plomatge: null }), /no se sap/)
  assert.equal(frase({ ...v(null), plomatge: undefined }), '')
  assert.equal(frase({ ...v(null), nom: 'animal', plomatge: null }), '')
})
