import assert from 'node:assert/strict'
import { test } from 'node:test'
import { avui, queHaEncertat, csv, deMes, dia, durada, encaraHiEra, noHoEs, nomLliure, percentatge, perQue, pla, propostes, quants, quantsAlhora, queHiFaElSo, queEnFan, entreQuines, queEs, queSHaMirat, quiCanta } from '../src/text.ts'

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
  const lloc = 'ebre' as const, info = { vigilada: true, recents: 20, mesos: [0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0] }
  assert.match(perQue({ resultat: 'vigilada', tipus: 'ocell', mes: 5, lloc }, info), /llista d'espècies vigilades\. Al delta de l'Ebre no consta cap observació al maig\.$/)
  assert.match(perQue({ resultat: 'vigilada', tipus: 'ocell', mes: 6, lloc: 'llobregat' }, info), /Al delta del Llobregat hi ha 1 observació al juny/)
  assert.match(perQue({ resultat: 'inesperada', tipus: 'ocell', mes: 4, lloc }, undefined), /no hi ha observacions recents/)
  assert.match(perQue({ resultat: 'objecte', tipus: 'gos', mes: null, lloc }, undefined), /gos\.$/)
})

test('com va una càmera en directe', () => {
  assert.deepEqual([0, 45, 59.6, 90, 3600, 12_000].map(durada), ['0 s', '45 s', '1 min', '2 min', '1 h', '3 h 20 min'])
  const c = { estat: 'connectada' as const, error: null, des_de: null, ultim: null, segons: 0, mirats: 0, problema: null, ronda: null }
  assert.equal(queSHaMirat(c), "S'està gravant el primer tros.")
  assert.equal(queSHaMirat({ ...c, segons: 120, mirats: 40 }), "S'ha mirat el 33 % del que ha enviat: 40 s de 2 min.")
})

test('un animal que es queda davant de la càmera', () => {
  const un = (repeticions: number, hora: string | null, tipus: 'ocell' | 'cant' = 'ocell') => ({ tipus, repeticions, ultim_cop: hora && `2026-05-03T${hora}:09+02:00` })
  assert.equal(encaraHiEra([un(0, null)]), '')
  assert.equal(encaraHiEra([un(1, '07:42')]), "S'ha tornat a veure en 1 tros més. L'últim, a les 07:42.")
  assert.equal(encaraHiEra([un(9, '07:42'), un(0, null), un(12, '08:01')]), "S'ha tornat a veure en 12 trossos més. L'últim, a les 08:01.")
  assert.match(encaraHiEra([un(3, '07:42', 'cant')]), /tornat a sentir en 3/)
})

test('quants alhora', () => {
  for (const res of [null, undefined, 0, 1]) assert.equal(quantsAlhora(res), '')
  assert.equal(quantsAlhora(4), 'Com a mínim 4 alhora')
})

test('què ha encertat', () => {
  const res = { repassats: 0, identificats: 0, encerts: 0, avisos: 0, avisos_certs: 0, de_la_cua: 0 }
  assert.deepEqual(queHaEncertat(res), [])
  assert.deepEqual(queHaEncertat({ repassats: 12, identificats: 10, encerts: 7, avisos: 4, avisos_certs: 3, de_la_cua: 1 }),
    ["El nom era bo en 7 de 10 casos repassats.", 'Calia avisar en 3 de 4 avisos.', '1 dubte havia de ser un avís.', "En 2 casos no s'ha sabut què era."])
})

test('el que se sent', () => {
  assert.equal(noHoEs('cant'), "No s'hi sent cap animal")
  assert.match(perQue({ resultat: 'nomes_sentida', tipus: 'cant', mes: null, lloc: 'ebre' }, undefined), /només s'ha sentit, i al delta de l'Ebre no hi ha observacions recents/)
  const ajuda = { abans: ['a', 0.45] as [string, number], sentides: [['b', 0.9], ['c', 0.3]] as [string, number][] }
  assert.equal(queHiFaElSo({ ajuda }, (e) => e.toUpperCase()),
    'En aquell moment se sent B (90 %) i C (30 %). Amb la imatge sola, el model deia A (45 %).')
  assert.equal(queHiFaElSo({ ajuda: null }, (e) => e), '')
})

test('els animals que no són ocells', () => {
  const lloc = 'ebre' as const, info = { vigilada: false, recents: 1, mesos: Array<number>(12).fill(0) }
  assert.match(perQue({ resultat: 'poc_vista', tipus: 'animal', mes: 5, lloc }, info), /molt poques observacions recents \(1\)\. /)
  assert.match(perQue({ resultat: 'poc_vista', tipus: 'animal', mes: 5, lloc }, { ...info, recents: 0 }), /cap observació recent/)
  assert.deepEqual([noHoEs('ocell'), noHoEs('animal', true), noHoEs('gos')], ['No és cap ocell', 'Cap no és un animal', 'No hi és'])
})

test('les espècies que més es repeteixen en un grup', () => {
  const grup = ['Bubo bubo', 'Gavia immer', 'Bubo bubo'].map((proposada) => ({ proposada }))
  assert.deepEqual(propostes(grup), [['Bubo bubo', 2], ['Gavia immer', 1]])
  assert.deepEqual(propostes(grup, 1), [['Bubo bubo', 2]])
})

test('el nom del que es veu en viu', () => {
  const nom = (e: string) => ({ 'Fulica atra': 'Fotja' })[e] ?? e
  assert.equal(queEs({ nom: 'tassa', especie: null, seguretat: null, regla: null }, nom), 'Tassa')
  assert.equal(queEs({ nom: 'ocell', especie: 'Fulica atra', seguretat: 0.7, regla: null }, nom), 'Fotja')
  assert.equal(queEs({ nom: 'ocell', especie: 'Fulica atra', seguretat: 0.4, regla: null }, nom), 'Ocell per confirmar')
  const dubta = (...noms: string[]) => entreQuines({ especie: noms[0] ?? null, seguretat: 0.4, regla: null, podria_ser: noms.map((n) => [n, 0.3]) }, nom)
  assert.equal(dubta('Fulica atra', 'Bubo bubo'), 'Pot ser fotja o Bubo bubo.')
  assert.equal(dubta('Bubo bubo'), 'Pot ser Bubo bubo, o una altra cosa.')
  assert.equal(dubta(), '')
  assert.equal(entreQuines({ especie: 'Fulica atra', seguretat: 0.9, regla: null, podria_ser: [['Fulica atra', 0.9]] }, nom), '')
  const amb = (resultat: string, grup: string, motiu: string | null = null) => ({ resultat, grup, motiu })
  assert.equal(queEs({ nom: 'ocell', especie: 'Fulica atra', seguretat: 0.65, regla: amb('habitual', 'habitual') }, nom), 'Fotja') // la càmera en té prou
  assert.deepEqual([null, amb('vigilada', 'avis'), amb('dubtosa', 'cua'), amb('descartat', 'descartat', 'massa petit'), amb('habitual', 'habitual'), amb('registrat', 'registrat')]
    .map((r) => queEnFan(r).text), ['Cap regla no ho mira', 'Avisaria', 'Per confirmar: dubtosa', 'No compta: massa petit', 'Habitual, no avisa', 'Es compta, no avisa'])
})

test('el que es veu i també se sent', () => {
  const nom = (e: string) => e, vist = { especie: 'Merla', seguretat: 0.9, regla: null, podria_ser: [['Merla', 0.9], ['Tord', 0.05]] as [string, number][] }
  assert.equal(quiCanta(vist, new Set(['Merla']), nom), 'Ara també se sent.')
  assert.equal(quiCanta(vist, new Set(['Tord']), nom), '')
  assert.equal(quiCanta({ ...vist, seguretat: 0.5 }, new Set(['Tord']), nom), 'Ara se sent Tord: potser és això.')
  assert.equal(quiCanta({ ...vist, especie: null, seguretat: null, podria_ser: [] }, new Set(['Tord']), nom), '')
})
