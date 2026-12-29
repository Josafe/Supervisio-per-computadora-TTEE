import assert from 'node:assert/strict'
import { test } from 'node:test'
import type { Especie } from '../src/api.ts'
import { fotosDe, perBuscar, progres } from '../src/colleccio.ts'

const e = (especie: string, gener: number, extra: { grup?: string; origen?: string; vigilada?: boolean; recents?: number } = {}) => {
  const seu = { vigilada: !!extra.vigilada, recents: extra.recents ?? 20, mesos: [gener, ...Array<number>(11).fill(1)] }
  return { especie, grup: extra.grup ?? 'ocell', origen: extra.origen ?? 'autòctona', llocs: { ebre: seu, llobregat: { ...seu, recents: 0, mesos: Array<number>(12).fill(0) } } } as unknown as Especie
}
const TOTS = [e('poc', 2), e('molt', 90), e('tinc', 50), e('estiu', 0), e('visó', 80, { origen: 'invasora', grup: 'mamífer' }), e('ibis', 70, { vigilada: true }), e('rata', 5, { grup: 'mamífer' }), e('antic', 0, { recents: 0 })]
const noms = (especies: Especie[]) => especies.map((x) => x.especie)

test('es proposa el que més es veu ara i encara no es té', () => {
  assert.deepEqual(noms(perBuscar(TOTS, new Set(['tinc']), 'ebre', 1)), ['molt', 'rata', 'poc'])
  assert.deepEqual(noms(perBuscar(TOTS, new Set(), 'ebre', 1, 'mamífer')), ['rata'])
  assert.deepEqual(perBuscar(TOTS, new Set(), 'llobregat', 1), [])
})

test('el progrés compta les que s\'hi han vist els últims anys', () => {
  assert.deepEqual([...progres(TOTS, new Set(['tinc', 'visó', 'antic']), 'ebre')], [['ocell', { tinc: 1, total: 5 }], ['mamífer', { tinc: 1, total: 2 }]])
})

test('primer la foto de la fitxa, i la pròpia només si no n\'hi ha', () => {
  const de = (feta: string | null, fitxa?: Especie) => fotosDe('Pavo cristatus', fitxa, feta), amb = { fitxa: true } as Especie, sense = { fitxa: false } as Especie
  const seva = '/api/fitxes/Pavo%20cristatus/foto', propia = '/api/colleccio/Pavo%20cristatus/foto?v=2'
  assert.deepEqual(de(propia, amb), [seva, propia]) // la segona, per si la fitxa no en té
  assert.deepEqual(de(null, amb), [seva])
  assert.deepEqual(de(propia, sense), [propia])
  assert.deepEqual(de(null), [])
})
