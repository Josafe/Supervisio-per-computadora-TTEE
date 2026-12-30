import assert from 'node:assert/strict'
import { test } from 'node:test'
import { aDibuix, aGraus, delta, dinsDelMapa, mou, RADI_ZONA } from '../src/mapa.ts'

test('anar del dibuix als graus i tornar', () => {
  const { x, y } = aDibuix(aGraus({ x: 523, y: 404 }))
  assert.ok(Math.abs(x - 523) < 1e-6 && Math.abs(y - 404) < 1e-6)
  assert.deepEqual(aDibuix({ lat: delta.nord, lon: delta.oest }), { x: 0, y: 0 })
})

test('els pobles són on toca: Deltebre és a 40,72 nord i 0,72 est', () => {
  const { lat, lon } = aGraus(delta.pobles.find((p) => p.nom === 'Deltebre')!)
  assert.ok(Math.abs(lat - 40.72) < 0.01 && Math.abs(lon - 0.72) < 0.02, `${lat} ${lon}`)
})

test('el cercle d\'una zona tapa tot el quadre', () => {
  const a = aDibuix({ lat: 40.7, lon: 0.7 }), b = aDibuix({ lat: 40.73, lon: 0.74 })
  assert.ok(Math.hypot(a.x - b.x, a.y - b.y) / 2 <= RADI_ZONA)
})

test('les fletxes no surten del mapa', () => {
  assert.deepEqual(mou({ x: 5, y: 50 }, 'ArrowLeft'), { x: 0, y: 50 })
  assert.equal(mou({ x: 5, y: 50 }, 'Enter'), null)
  assert.deepEqual(dinsDelMapa({ x: 2000, y: -3 }), { x: delta.ample, y: 0 })
})
