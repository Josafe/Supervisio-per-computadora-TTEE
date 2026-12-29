import assert from 'node:assert/strict'
import { test } from 'node:test'
import { hiEs, Rastre, type Fotograma } from '../src/rastre.ts'
import type { Quadre } from '../src/zoom.ts'

const W = 320, H = 180
// Un paisatge inventat, suau i sempre igual.
const fons = (x: number, y: number) => 120 + 40 * Math.sin(x / 9) * Math.cos(y / 7) + 25 * Math.sin((x + 2 * y) / 17) + 20 * Math.cos((3 * x - y) / 31)
const ocell = (x: number, y: number) => 40 + 30 * Math.sin(x) + 20 * Math.cos(y / 2)
/** La càmera mira des de cx, cy, i l'ocell, de 24 x 16, és a ox, oy de la imatge. */
function imatge(quan: number, cam: [number, number], o: [number, number] | null, { llis = false, zoom = 1 } = {}): Fotograma {
  const punts = new Uint8Array(W * H)
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const dins = o && x >= o[0] && x < o[0] + 24 && y >= o[1] && y < o[1] + 16
    punts[y * W + x] = dins ? ocell(x - o[0], y - o[1]) : llis ? 200 : fons(x + cam[0], y + cam[1])
  }
  return { quan, zoom, ample: W, alt: H, punts }
}
const caixa = ([x, y]: [number, number]): Quadre => [x / W, y / H, (x + 24) / W, (y + 16) / H]
const lluny = (a: Quadre, b: Quadre) => Math.max(Math.abs(a[0] - b[0]) * W, Math.abs(a[1] - b[1]) * H)

test('segueix un ocell que vola mentre la càmera es mou, i posa al dia una resposta que arriba tard', () => {
  const r = new Rastre<object>(), clau = {}, on = (i: number): [number, number] => [60 + 5 * i, 90 - 2 * i]
  for (let i = 0; i < 40; i++) {
    r.entra(imatge(i * 33, [3 * i, i], on(i)))
    if (i === 15) r.comenca([[clau, caixa(on(3))]], 3 * 33, 1) // dotze imatges de retard
    if (i >= 15) assert.ok(lluny(r.on(clau)!, caixa(on(i))) <= 2, `imatge ${i}: ${lluny(r.on(clau)!, caixa(on(i)))}`)
  }
})

test('el que està quiet segueix la mà que mou el telèfon', () => {
  const r = new Rastre<object>(), clau = {}
  for (let i = 0; i < 30; i++) {
    r.entra(imatge(i * 33, [Math.round(20 * Math.sin(i / 4)), Math.round(9 * Math.cos(i / 3))], null))
    if (!i) r.comenca([[clau, caixa([150, 80])]], 0, 1)
  }
  const [x, y] = [150 - Math.round(20 * Math.sin(29 / 4)), 80 - Math.round(9 * Math.cos(29 / 3)) + 9]
  assert.ok(lluny(r.on(clau)!, caixa([x, y])) <= 2)
})

test('sobre un cel llis ni es perd ni fuig', () => {
  const r = new Rastre<object>(), ocellet = {}, res = {}
  for (let i = 0; i < 30; i++) {
    r.entra(imatge(i * 33, [0, 0], [40 + 6 * i, 100 - i], { llis: true }))
    if (!i) r.comenca([[ocellet, caixa([40, 100])], [res, caixa([20, 20])]], 0, 1)
  }
  assert.ok(lluny(r.on(ocellet)!, caixa([40 + 6 * 29, 71])) <= 2)
  assert.ok(lluny(r.on(res)!, caixa([20, 20])) <= 1)
})

test('amb el zoom les caixes creixen, i el que no se segueix s\'oblida', () => {
  const r = new Rastre<object>(), a = {}, b = {}
  r.entra(imatge(0, [0, 0], null))
  r.comenca([[a, [0.4, 0.4, 0.6, 0.6]], [b, [0, 0, 0.1, 0.1]]], 0, 1)
  r.entra(imatge(33, [0, 0], null, { zoom: 2 }))
  assert.deepEqual(r.on(a)!.map((n) => Math.round(100 * n)), [30, 30, 70, 70])
  r.comenca([[a, [0.4, 0.4, 0.6, 0.6]]], 0, 1) // la resposta era d'abans del zoom
  assert.deepEqual(r.on(a)!.map((n) => Math.round(100 * n)), [30, 30, 70, 70])
  r.queda(new Set([a]))
  assert.equal(r.on(b), undefined)
})

test('se sap quan ha sortit de la imatge, i és ràpid', () => {
  assert.deepEqual([hiEs([0.9, 0, 1.2, 0.5]), hiEs([-0.3, 0, 0.1, 0.5]), hiEs([0.2, 0.2, 0.3, 0.3])], [false, false, true])
  const r = new Rastre<object>(), fotos = Array.from({ length: 30 }, (_, i) => imatge(i * 33, [i, 0], null))
  r.entra(fotos[0]!)
  r.comenca(Array.from({ length: 10 }, (_, i) => [{}, caixa([20 + 25 * i, 60])] as [object, Quadre]), 0, 1)
  const abans = performance.now()
  for (const f of fotos.slice(1)) r.entra(f)
  const cada = (performance.now() - abans) / 29
  assert.ok(cada < 15, `${cada} ms per imatge`)
  console.log(`rastre: ${cada.toFixed(2)} ms per imatge amb 10 caixes`)
})
