import assert from 'node:assert/strict'
import { test } from 'node:test'
import { TORNS } from '../src/torns.ts'
import { canvia, classeDe, CLASSES, D_ENTRADA, TOTES, TOTS, tornsDe, type Classe } from '../src/tria.ts'

const torns = (...classes: Classe[]) => tornsDe(new Set(classes), TOTS)

test("d'entrada es busquen aus, i a cada imatge", () => {
  assert.deepEqual(tornsDe(new Set(D_ENTRADA), TOTS), ['animals=true'])
  assert.deepEqual([torns('plantes'), torns('aus', 'vehicles')], [['animals=true'], ['animals=true']])
})

test('els objectes van per torns, i sense natura si no se n\'ha triat', () => {
  assert.deepEqual(torns('aus', 'objectes'), TORNS)
  assert.deepEqual(tornsDe(new Set(TOTES), TOTS), TORNS)
  assert.equal(torns('objectes').length, new Set(TORNS).size - 1)
  assert.ok(!torns('objectes').includes('animals=true'))
  assert.deepEqual(tornsDe(new Set<Classe>(['objectes']), 'coses=roba'), ['coses=roba'])
  assert.deepEqual(tornsDe(new Set<Classe>(['objectes', 'aus']), 'coses=roba'), ['animals=true', 'coses=roba'])
  assert.deepEqual(tornsDe(new Set<Classe>(['aus']), 'coses=roba'), ['animals=true']) // si no es volen objectes, el grup tant és
})

test('el que surt sempre no demana cap cerca més', () => {
  assert.deepEqual(torns('vehicles', 'persones'), [''])
})

test('de quina classe és cada cosa', () => {
  const classe = (mena: 'animal' | 'planta' | 'objecte' | 'persona', nom: string) => CLASSES[classeDe({ mena, nom })]
  assert.deepEqual([classe('animal', 'ocell'), classe('animal', 'animal'), classe('animal', 'gos'), classe('planta', 'alga'), classe('objecte', 'barca'), classe('objecte', 'tassa'), classe('persona', 'persona')],
    ['Aus', 'Altres animals', 'Altres animals', 'Plantes i algues', 'Vehicles', 'Objectes', 'Persones'])
})

test('sempre en queda una de triada', () => {
  const aus = new Set(D_ENTRADA)
  assert.deepEqual([...canvia(aus, 'plantes')], ['aus', 'plantes'])
  assert.deepEqual([...canvia(aus, 'aus')], ['aus'])
  assert.deepEqual([...canvia(canvia(aus, 'plantes'), 'aus')], ['plantes'])
  assert.equal(aus.size, 1)
})
