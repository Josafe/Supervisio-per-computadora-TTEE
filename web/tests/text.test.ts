import assert from 'node:assert/strict'
import { test } from 'node:test'
import { avui, csv, deMes, dia, noHoEs, nomLliure, percentatge, perQue, pla, propostes, quants } from '../src/text.ts'

test('dates en català', () => {
  assert.equal(dia('2026-05-14'), '14 de maig de 2026')
  assert.equal(dia('2026-10-01T22:15:00+02:00'), "1 d'octubre de 2026")
  assert.equal(dia(null), '')
  assert.deepEqual([4, 5, 8, 10].map(deMes), ["d'abril", 'de maig', "d'agost", "d'octubre"])
  assert.equal(avui(new Date(2026, 0, 3)), '2026-01-03')
})

test('nombres', () => {
  assert.equal(quants(1, 'foto', 'fotos'), '1 foto')
  assert.equal(quants(0, 'foto', 'fotos'), '0 fotos')
  assert.equal(percentatge(0.9987), '99,9 %')
})

test('dos fitxers amb el mateix nom no xoquen', () => {
  assert.equal(nomLliure('a.b.jpg', new Set(['a.b.jpg', 'a.b (2).jpg'])), 'a.b (3).jpg')
  assert.equal(nomLliure('c.jpg', new Set()), 'c.jpg')
})

test('un CSV que un full de càlcul no pot prendre per una fórmula', () => {
  assert.equal(csv([['a', 'b,c', 'd"e'], ['=1+1', -3, null]]), 'a,"b,c","d""e"\r\n\'=1+1,-3,')
})

test('comparar sense accents', () => assert.equal(pla(' Capó Reial'), 'capo reial'))

test('per què avisa', () => {
  const info = { especie: 'x', nom: '', grup: 'ocell', vigilada: true, recents: 20, mesos: [0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0] }
  assert.match(perQue({ resultat: 'vigilada', tipus: 'ocell', mes: 5 }, info), /llista d'espècies vigilades\. Al Delta no consta cap observació al maig\.$/)
  assert.match(perQue({ resultat: 'vigilada', tipus: 'ocell', mes: 6 }, info), /1 observació al juny/)
  assert.match(perQue({ resultat: 'inesperada', tipus: 'ocell', mes: 4 }, undefined), /no hi ha observacions recents/)
  assert.match(perQue({ resultat: 'objecte', tipus: 'gos', mes: null }, undefined), /gos\.$/)
})

test('els animals que no són ocells', () => {
  const info = { especie: 'x', nom: '', grup: 'peix', vigilada: false, recents: 1, mesos: Array<number>(12).fill(0) }
  assert.match(perQue({ resultat: 'poc_vista', tipus: 'animal', mes: 5 }, info), /molt poques observacions recents \(1\)\. /)
  assert.match(perQue({ resultat: 'poc_vista', tipus: 'animal', mes: 5 }, { ...info, recents: 0 }), /cap observació recent/)
  assert.deepEqual([noHoEs('ocell'), noHoEs('animal', true), noHoEs('gos')], ['No és cap ocell', 'Cap no és un animal', 'No hi és'])
})

test('les espècies que més es repeteixen en un grup', () => {
  const grup = ['Bubo bubo', 'Gavia immer', 'Bubo bubo'].map((proposada) => ({ proposada }))
  assert.deepEqual(propostes(grup), [['Bubo bubo', 2], ['Gavia immer', 1]])
  assert.deepEqual(propostes(grup, 1), [['Bubo bubo', 2]])
})
