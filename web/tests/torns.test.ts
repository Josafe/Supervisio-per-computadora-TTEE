import assert from 'node:assert/strict'
import { test } from 'node:test'
import type { Vist } from '../src/api.ts'
import { ajunta, grisos, haCanviat, solapament, TORNS } from '../src/torns.ts'

const v = (nom: string, x: number, extra: Partial<Vist> = {}): Vist => ({
  nom, mena: 'objecte', rapid: false, caixa: [x, 0, x + 0.2, 0.2], confianca: 0.5, especie: null, seguretat: null, podria_ser: [], vigilada: false, regla: null, descripcio: null, ...extra,
})
const noms = (vistos: Vist[]) => vistos.map((o) => o.nom).sort()

test('es recorda el que han trobat altres torns, sense repetir-ho', () => {
  const ara = [v('tassa', 0, { rapid: true }), v('persona', 0.5, { rapid: true, mena: 'persona' })]
  // El got és la tassa. L'abric el porta la persona, i es queda. La cadira ràpida ja no surt a la imatge d'ara: se n'ha anat.
  const abans = [[v('got', 0.01, { confianca: 0.9 }), v('abric', 0.5)], [v('cadira', 0.8, { rapid: true }), v('porta', 0.8)]]
  assert.deepEqual(noms(ajunta(ara, abans)), ['abric', 'persona', 'porta', 'tassa'])
  assert.equal(ara.length, 2)
})

test('dels que són el mateix, val el que en sap l\'espècie', () => {
  const planta = v('planta', 0, { rapid: true, mena: 'planta' }), azolla = { ...planta, especie: 'Azolla filiculoides', seguretat: 0.8 }
  assert.deepEqual(ajunta([planta], [[azolla], [v('fulla', 0, { mena: 'planta', confianca: 0.9 })]]), [azolla])
  assert.deepEqual(noms(ajunta([v('pedra', 0)], [[v('animal', 0.01, { mena: 'animal', especie: 'Dreissena polymorpha', seguretat: 0.7 })]])), ['animal'])
  // El mateix animal amb una caixa una mica diferent no surt dos cops; un altre al costat, sí.
  const medusa = (x: number) => v('animal', x, { mena: 'animal', especie: 'Rhizostoma pulmo', seguretat: 0.7 })
  assert.equal(ajunta([medusa(0)], [[medusa(0.1)], [medusa(0.4)]]).length, 2)
  assert.deepEqual(noms(ajunta([v('tassa', 0, { rapid: true })], [[v('animal', 0, { mena: 'animal', especie: 'Unio mancus', seguretat: 0.9 })]])), ['tassa'])
})

test('quan la càmera mira una altra cosa', () => {
  const pla = (n: number) => grisos(Array.from({ length: 16 * 12 * 4 }, () => n))
  assert.equal(pla(100).length, 192)
  assert.ok(!haCanviat(pla(100), pla(108)))
  assert.ok(haCanviat(pla(100), pla(140)))
})

test('els torns ho busquen tot un cop, i la natura més sovint', () => {
  assert.equal(solapament([0, 0, 1, 1], [0, 0, 1, 0.5]), 0.5)
  assert.equal(solapament([0, 0, 0, 0], [0, 0, 0, 0]), 0)
  assert.equal(TORNS.filter((t) => t === 'animals=true').length, 3)
  assert.equal(new Set(TORNS).size, TORNS.length - 2)
})
