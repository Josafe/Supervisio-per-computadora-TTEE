import assert from 'node:assert/strict'
import test from 'node:test'
import { Cinta, MAXIM, Mesurador, OBLIDA, Sentits, wav } from '../src/escolta.ts'

const R = 100 // mostres per segon, per fer-ho curt
const compta = (des: number, quantes: number) => Float32Array.from({ length: quantes }, (_, i) => des + i)

test('cap segon no es queda sense escoltar, ni s\'escolta dos cops', () => {
  const cinta = new Cinta(R), comencen: number[] = []
  for (let n = 0; n < 60 * R; n += 37) {
    cinta.entra(compta(n, 37))
    const tros = cinta.talla()
    if (!tros) continue
    assert.deepEqual([...tros], [...compta(tros[0]!, tros.length)]) // seguit i sense forats
    for (let i = 0; i + 3 * R <= tros.length; i += R) comencen.push((tros[0]! + i) / R)
  }
  assert.deepEqual(comencen, [...comencen.keys()])
  assert.ok(comencen.length > 50)
})

test('si es fa tard, val el més nou', () => {
  const cinta = new Cinta(R)
  cinta.entra(compta(0, 30 * R))
  assert.equal(cinta.talla()!.length, MAXIM * R)
  const tard = new Cinta(R)
  for (let n = 0; n < 30 * R; n += R) tard.entra(compta(n, R))
  assert.equal(tard.talla()!.at(-1), 30 * R - 1)
  assert.equal(tard.talla(), null)
  tard.entra(compta(30 * R, 5 * R))
  tard.salta()
  assert.equal(tard.talla(), null)
})

test('un cop clar o dos de fluixos', () => {
  const s = new Sentits()
  assert.deepEqual(s.mira([[['Merla', 0.3]], [], [['Mussol', 0.9], ['Boira', 0.1]]], 10_000).map((x) => [x.especie, x.clara]), [['Mussol', true]])
  assert.deepEqual(s.mira([[], [['Merla', 0.4]], []], 13_000).map((x) => [x.especie, x.clara, x.seguretat, x.ultim]), [['Merla', false, 0.4, 12_000], ['Mussol', true, 0.9, 10_000]])
  assert.deepEqual(s.mira([[]], 10_000 + OBLIDA + 1).map((x) => x.especie), ['Merla'])
  assert.deepEqual(s.mira([[['Merla', 0.3]]], 400_000), []) // el cop fluix d'abans ja és massa vell
})

test('el WAV es pot llegir', async () => {
  const v = new DataView(await wav(Float32Array.of(0, 1, -2), 32_000).arrayBuffer())
  assert.deepEqual([v.byteLength, v.getUint32(24, true), v.getUint32(40, true), v.getInt16(44, true), v.getInt16(46, true), v.getInt16(48, true)], [50, 32_000, 6, 0, 32767, -32767])
})

test('avisa si no arriba so o si es retalla', () => {
  const prova = (bloc: Float32Array) => { const m = new Mesurador(400, 100); let v = m.mira(bloc); for (let i = 0; i < 20; i++) v = m.mira(bloc); return v }
  const to = (fort: number) => Float32Array.from({ length: 100 }, (_, i) => Math.max(-1, Math.min(1, fort * Math.sin(i))))
  assert.deepEqual(prova(new Float32Array(100)), { fort: 0, avis: 'mut' })
  assert.equal(prova(to(0.1)).avis, '')
  assert.equal(prova(to(0.001)).avis, '')
  assert.equal(prova(to(3)).avis, 'saturat')
})
