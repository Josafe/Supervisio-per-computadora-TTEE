import assert from 'node:assert/strict'
import { test } from 'node:test'
import type { Vist } from '../src/api.ts'
import { DESCANS, Descobriments, ENTRE, MINIM, senseFons, SEPARADES, type Mida } from '../src/descobriments.ts'

const v = (especie: string | null, seguretat: number, extra: Partial<Vist> = {}): Vist => ({
  nom: 'ocell', mena: 'animal', rapid: true, caixa: [0, 0, 0.2, 0.2], confianca: 0.9, especie, seguretat, podria_ser: [], vigilada: false, regla: null, descripcio: null, ...extra,
})
const MIDA: Mida = [1280, 720]
const noms = (vistos: Vist[]) => vistos.map((o) => o.especie)

test('es desa quan es veu en dues imatges, i un sol cop', () => {
  const d = new Descobriments()
  assert.deepEqual(d.mira([v('martinet', 0.9), v('martinet', 0.95)], 0, MIDA), []) // dos ocells en una imatge no són dues imatges
  assert.deepEqual(d.mira([v('martinet', 0.85), v('martinet', 0.95), v('flamenc', 0.9)], 500, MIDA).map((o) => [o.especie, o.seguretat]), [['martinet', 0.95]])
  assert.deepEqual(noms(d.mira([v('martinet', 0.9), v('flamenc', 0.9)], 1000, MIDA)), ['flamenc'])
  assert.deepEqual(d.mira([v('martinet', 0.9), v('flamenc', 0.9)], 1500, MIDA), [])
})

test('el que no és segur, no és un animal o les regles descarten no es desa', () => {
  const d = new Descobriments(), regla = (grup: string) => ({ resultat: 'habitual', grup, motiu: null }) as unknown as Vist['regla']
  const imatge = [v('dubtós', 0.79), v(null, 0), v(null, null as unknown as number), v('canya', 0.99, { mena: 'planta' }), v('gavina', 0.99, { regla: regla('descartat') }), v('polla', 0.99, { regla: regla('registre') })]
  d.mira(imatge, 0, MIDA)
  assert.deepEqual(noms(d.mira(imatge, 500, MIDA)), ['polla'])
})

test('dues imatges massa separades no compten', () => {
  const d = new Descobriments(), imatge = [v('martinet', 0.9)]
  d.mira(imatge, 0, MIDA)
  assert.deepEqual(d.mira(imatge, ENTRE + 1, MIDA), [])
  assert.deepEqual(noms(d.mira(imatge, ENTRE + 500, MIDA)), ['martinet'])
})

test('si no s\'ha pogut desar es torna a provar, menys si l\'han tret', () => {
  const d = new Descobriments(), imatge = [v('martinet', 0.9)]
  d.mira(imatge, 0, MIDA)
  assert.deepEqual(noms(d.mira(imatge, 500, MIDA)), ['martinet'])
  d.torna('martinet', 500)
  assert.deepEqual([...d.mira(imatge, 1000, MIDA), ...d.mira(imatge, 2000, MIDA)], [])
  assert.deepEqual(d.mira(imatge, DESCANS + 500, MIDA), [])
  assert.deepEqual(noms(d.mira(imatge, DESCANS + 1000, MIDA)), ['martinet'])
  d.treu('martinet')
  d.torna('martinet', DESCANS + 1500)
  assert.deepEqual([...d.mira(imatge, 3 * DESCANS, MIDA), ...d.mira(imatge, 3 * DESCANS + 500, MIDA)], [])
})

test('dues imatges gairebé alhora són la mateixa', () => {
  const d = new Descobriments(), imatge = [v('martinet', 0.9)]
  d.mira(imatge, 0, MIDA)
  assert.deepEqual(d.mira(imatge, SEPARADES - 1, MIDA), [])
  assert.deepEqual(noms(d.mira(imatge, SEPARADES, MIDA)), ['martinet'])
})

test('el que es veu massa petit no es desa fins que el zoom el fa prou gran', () => {
  const d = new Descobriments(), petit = [v('martinet', 0.9, { caixa: [0.5, 0.5, 0.51, 0.5 + (MINIM - 1) / 720] })], gran = [v('martinet', 0.9, { caixa: [0.5, 0.5, 0.51, 0.5 + (MINIM + 1) / 720] })]
  assert.deepEqual([...d.mira(petit, 0, MIDA), ...d.mira(petit, 500, MIDA), ...d.mira(gran, 1000, MIDA)], [])
  assert.deepEqual(noms(d.mira(gran, 1500, MIDA)), ['martinet'])
})

test("un camp que rep el nom de l'ocell que hi ha a dins no compta", () => {
  const camp = v('martinet', 0.99, { caixa: [0.1, 0.1, 0.9, 0.9] })
  const mira = (dins: Vist) => { const d = new Descobriments(); d.mira([camp, dins], 0, MIDA); return d.mira([camp, dins], 500, MIDA).map((o) => o.caixa) }
  assert.deepEqual(mira(v('martinet', 0.9, { caixa: [0.5, 0.5, 0.51, 0.52] })), [])
  assert.deepEqual(mira(v('martinet', 0.9, { caixa: [0.4, 0.4, 0.5, 0.6] })), [[0.4, 0.4, 0.5, 0.6]])
  assert.deepEqual(mira(v('flamenc', 0.9, { caixa: [0.5, 0.5, 0.51, 0.52] })), [camp.caixa])
})

test("no s'ensenya el camp si a dins ja es veu millor el mateix animal", () => {
  const camp = v('martinet', 0.67, { caixa: [0.1, 0.1, 0.9, 0.9] }), dins = v('martinet', 0.99, { caixa: [0.4, 0.4, 0.5, 0.6] })
  assert.deepEqual(senseFons([camp, dins]), [dins])
  const estol = { ...camp, seguretat: 0.995 }, altre = v('flamenc', 0.99, { caixa: dins.caixa }), costat = v('martinet', 0.99, { caixa: [0.8, 0.8, 1, 1] }), tassa = v(null, null as unknown as number)
  for (const tots of [[estol, dins], [camp, altre], [camp, costat], [tassa, { ...tassa, caixa: dins.caixa }]]) assert.deepEqual(senseFons(tots), tots)
})
