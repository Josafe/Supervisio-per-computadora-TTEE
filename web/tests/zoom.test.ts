import assert from 'node:assert/strict'
import { test } from 'node:test'
import { acosta, fites, Lent, limita, retall } from '../src/zoom.ts'

function pista(capacitats: object, ara: object = {}, falla = false) {
  const fets: Record<string, unknown>[] = []
  return { fets, getCapabilities: () => capacitats, getSettings: () => ara, applyConstraints: async (c?: MediaTrackConstraints) => {
    await new Promise((r) => setTimeout(r, 1))
    if (falla) throw new Error('no')
    fets.push(c!.advanced![0] as Record<string, unknown>)
  } }
}

test("si l'objectiu no es pot moure, tot es retalla i no se li demana res", async () => {
  const p = pista({}), l = new Lent(p)
  await l.mou(3)
  assert.deepEqual([l.posada, l.optic, l.maxim, l.teLlum, p.fets.length], [1, 1, 4, false, 0])
  assert.equal(retall(3, l.posada), 3)
})

test("primer va l'objectiu i després el retall", async () => {
  const p = pista({ zoom: { min: 0.5, max: 4 } }, { zoom: 1 }), l = new Lent(p)
  assert.equal(l.maxim, 16)
  await l.mou(8)
  assert.deepEqual([l.posada, retall(8, l.posada), p.fets], [4, 2, [{ zoom: 4 }]])
  await l.mou(1)
  assert.equal(l.posada, 1)
})

test("l'1 és on era l'objectiu en obrir-la, compti com compti l'aparell", async () => {
  const p = pista({ zoom: { min: 100, max: 800 } }, { zoom: 100 }), l = new Lent(p)
  await l.mou(2)
  assert.deepEqual([l.optic, l.maxim, p.fets], [8, 20, [{ zoom: 200 }]])
})

test('amb més píxels es pot retallar més', () => {
  const l = new Lent(pista({}))
  l.fa(2160, 3840)
  assert.equal(l.maxim, 8)
  l.fa(1280, 720)
  assert.equal(l.maxim, 4)
})

test('de moltes mides seguides només es fan la primera i la darrera', async () => {
  const p = pista({ zoom: { min: 1, max: 8 } }, { zoom: 1 }), l = new Lent(p)
  await Promise.all([1.2, 1.5, 2, 3].map((z) => l.mou(z)))
  assert.deepEqual([p.fets.map((f) => f.zoom), l.posada], [[1.2, 3], 3])
})

test("si l'aparell diu que en té i després falla, es retalla", async () => {
  let avisos = 0
  const l = new Lent(pista({ zoom: { min: 1, max: 8 } }, { zoom: 1 }, true), () => avisos++)
  await l.mou(3)
  assert.deepEqual([l.posada, l.optic, l.maxim, retall(3, l.posada), avisos], [1, 1, 4, 3, 1])
})

test('el zoom no apaga el llum, ni el llum treu el zoom', async () => {
  const p = pista({ zoom: { min: 1, max: 8 }, torch: true }, { zoom: 1 }), l = new Lent(p)
  await l.encen(true)
  await l.mou(2)
  await l.encen(false)
  assert.deepEqual(p.fets, [{ zoom: 1, torch: true }, { zoom: 2, torch: true }, { zoom: 2, torch: false }])
})

test('les caixes creixen des del mig, i a prop de la mida normal hi torna', () => {
  assert.deepEqual(acosta([0.25, 0.5, 0.5, 0.75], 2), [0, 0.5, 0.5, 1])
  assert.deepEqual([limita(1.02, 4), limita(0.3, 4), limita(9, 4), limita(2, 4)], [1, 1, 4, 2])
})

test("els salts de zoom arriben fins on arriba la càmera", () => {
  assert.deepEqual([1, 1.4, 4, 5, 8, 16, 20].map(fites), [[1], [1], [1, 2, 4], [1, 2, 5], [1, 2, 5, 8], [1, 2, 5, 10, 16], [1, 2, 5, 10, 20]])
})
