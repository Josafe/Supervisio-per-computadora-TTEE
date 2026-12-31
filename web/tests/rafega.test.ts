import assert from 'node:assert/strict'
import { test } from 'node:test'
import { laMillor, nitidesa, onMira } from '../src/rafega.ts'

const A = 64, B = 48
/** Unes ratlles i uns quadres, moguts de costat tants píxels mentre es feia la foto. */
const foto = (mogut: number) => Float64Array.from({ length: A * B }, (_, i) => {
  const x = i % A, y = Math.floor(i / A)
  let suma = 0
  for (let m = 0; m <= mogut; m++) suma += (Math.floor((x + m) / 5) + Math.floor(y / 7)) % 2 ? 200 : 40
  return suma / (mogut + 1)
})

test('com més moguda és la foto, menys nítida', () => {
  const [quieta, poc, molt] = [0, 1, 4].map((m) => nitidesa(foto(m), A, B))
  assert.ok(quieta! > poc! && poc! > molt!, `${quieta} ${poc} ${molt}`)
  assert.equal(nitidesa(new Uint8Array(A * B).fill(90), A, B), 0)
})

test('es tria la més nítida, i si empaten la primera', () => {
  assert.equal(laMillor([3, 9, 1]), 1)
  assert.equal(laMillor([4, 4, 4]), 0)
  assert.equal(laMillor([7]), 0)
})

test("es mira l'animal més gran, amb marge i sense sortir de la imatge", () => {
  assert.deepEqual(onMira([]), [0.25, 0.25, 0.75, 0.75])
  assert.deepEqual(onMira([[0.5, 0.5, 0.52, 0.52], [0.25, 0.25, 0.5, 0.75]]), [0.125, 0, 0.625, 1])
  assert.deepEqual(onMira([[-0.5, 0, 0.5, 0.5]]), [0, 0, 1, 0.75])
  assert.deepEqual(onMira([[1.5, 0, 1.6, 0.5]]), [0.25, 0.25, 0.75, 0.75]) // ja ha sortit de la imatge
})
