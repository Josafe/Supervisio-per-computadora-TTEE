import assert from 'node:assert/strict'
import { test } from 'node:test'
import type { Vist } from '../src/api.ts'
import { Noms, OBLIDA, SEPARADES } from '../src/noms.ts'
import { segurQue } from '../src/text.ts'

const v = (podria_ser: [string, number][], x = 0, mes: Partial<Vist> = {}): Vist => ({
  nom: 'ocell', mena: 'animal', rapid: true, caixa: [x, 0, x + 0.2, 0.2], confianca: 0.9, especie: podria_ser[0]![1] >= 0.3 ? podria_ser[0]![0] : null, seguretat: podria_ser[0]![1],
  podria_ser, vigilada: false, regla: null, descripcio: null, plomatge: null, ...mes,
})
const MARTINET: [string, number][] = [['Egretta garzetta', 0.9], ['Ardea alba', 0.08]], AGRO: [string, number][] = [['Ardea alba', 0.9]]

test('un nom no és segur fins que ho diuen dues imatges separades', () => {
  const n = new Noms(), diu = (ara: number) => n.mira([v(MARTINET)], ara).map(segurQue)
  assert.deepEqual([0, SEPARADES - 1, SEPARADES].map(diu), [[], [false], [true]]) // el que només ha sortit un cop no s'ensenya
})

test('si cada imatge en diu un de diferent, no se n\'afirma cap i queden tots dos per triar', () => {
  const n = new Noms()
  n.mira([v(MARTINET)], 0)
  const [o] = n.mira([v(AGRO)], 500)
  assert.equal(segurQue(o!), false)
  assert.deepEqual(o!.podria_ser.map(([e]) => e), ['Ardea alba', 'Egretta garzetta'])
})

test('una imatge dolenta enmig de moltes de bones no canvia el nom, ni el que en depèn', () => {
  const n = new Noms(), plomatge = { prova: 'sexe' as const, etiqueta: 'mascle', seguretat: 0.9 }
  for (let i = 0; i < 5; i++) n.mira([v(MARTINET, 0, { vigilada: true, plomatge })], 200 * i)
  const [o] = n.mira([v(AGRO)], 1000)
  assert.equal(o!.especie, 'Egretta garzetta')
  assert.equal(segurQue(o!), true)
  assert.equal(o!.vigilada, true)
  assert.deepEqual(o!.plomatge, plomatge)
})

test('dos animals de costat no es barregen, i un de sol és el mateix encara que es mogui', () => {
  const n = new Noms()
  n.mira([v(MARTINET), v(AGRO, 0.5)], 0)
  assert.deepEqual(n.mira([v(AGRO, 0.5), v(MARTINET)], 500).map((o) => [o.especie, segurQue(o)]), [['Ardea alba', true], ['Egretta garzetta', true]])
  const m = new Noms()
  m.mira([v(MARTINET)], 0)
  assert.equal(segurQue(m.mira([v(MARTINET, 0.7)], 500)[0]!), true)
})

test('quan fa estona que no hi és, torna a començar', () => {
  const n = new Noms()
  n.mira([v(MARTINET)], 0)
  n.mira([], 1000)
  assert.deepEqual(n.mira([v(MARTINET)], OBLIDA + 1), [])
})

test('el que només surt en una imatge solta de tant en tant no s\'ensenya mai, però el que es busca per torns sí', () => {
  const surt = (rapid: boolean) => {
    const n = new Noms()
    return Array.from({ length: 13 }, (_, i) => n.mira(i % 6 ? [] : [v(MARTINET, 0, { rapid })], 200 * i).length)
  }
  assert.equal(surt(true).some(Boolean), false)
  assert.deepEqual(surt(false).filter(Boolean), [1, 1])
})

test('amb una connexió o un ordinador molt lents, també surt', () => {
  const n = new Noms()
  n.mira([v(MARTINET)], 0)
  assert.equal(segurQue(n.mira([v(MARTINET)], 3 * OBLIDA)[0]!), true)
})

test('el que només troba el detector lent i no s\'assembla a cap animal no s\'ensenya, però una planta sí', () => {
  const surt = (podria_ser: [string, number][], mes: Partial<Vist>) => {
    const n = new Noms()
    n.mira([v(podria_ser, 0, mes)], 0)
    return n.mira([v(podria_ser, 0, mes)], 500).length
  }
  const fluix: [string, number][] = [['Ensis leei', 0.2]]
  assert.equal(surt(fluix, { nom: 'animal', rapid: false }), 0)
  assert.equal(surt(fluix, { nom: 'ocell', rapid: true }), 1)
  assert.equal(surt([['Pelophylax perezi', 0.4]], { nom: 'animal', rapid: false }), 1)
  assert.equal(surt(fluix, { nom: 'planta', mena: 'planta', rapid: false }), 1)
})

test('si cap nom no hi arriba, no se\'n diu cap; els objectes i les regles d\'una càmera no es toquen', () => {
  const n = new Noms(), fluix = v([['Ardea alba', 0.2], ['Egretta garzetta', 0.19]])
  n.mira([fluix], 0)
  assert.equal(n.mira([fluix], 100)[0]!.especie, null)
  const cadira = { ...v(MARTINET), nom: 'cadira', mena: 'objecte' as const, especie: null, podria_ser: [] }
  const jutjat = v(MARTINET, 0, { regla: { resultat: 'habitual', grup: 'ok', motiu: '' } as unknown as Vist['regla'] })
  assert.deepEqual(n.mira([cadira, jutjat], 500), [cadira, jutjat])
})
