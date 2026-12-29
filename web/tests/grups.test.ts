import assert from 'node:assert/strict'
import { test } from 'node:test'
import { descriu, grupDe, grupDeVist, GRUPS, GRUPS_ANIMALS, teHabit } from '../src/grups.ts'

const e = (origen: string, presencia = '', social = '', cria = '') => ({ origen, presencia, social, cria }) as Parameters<typeof grupDe>[0]

test('el que és de fora mana sobre quan hi és', () => {
  assert.equal(grupDe(e('invasora', "tot l'any"), 'ebre'), 'invasora')
  assert.equal(grupDe(e('introduïda', "tot l'any"), 'ebre'), 'introduida')
  assert.equal(grupDe(e('autòctona', 'hivernant'), 'ebre'), 'hivernant')
  assert.equal(grupDe(e('', 'de pas'), 'ebre'), 'pas')
  assert.equal(grupDe(e('autòctona'), 'ebre'), 'autoctona')
  assert.equal(grupDe(e(''), 'ebre'), 'desconeguda')
  assert.equal(grupDe(undefined, 'ebre'), 'desconeguda')
})

test("quan hi és només es diu del delta de l'Ebre", () => {
  assert.equal(grupDe(e('autòctona', 'hivernant'), 'llobregat'), 'autoctona')
  assert.equal(descriu(e('autòctona', 'hivernant', 'gregària', 'en colònia'), 'ebre'), "Autòctona, migratòria, hi passa l'hivern. Gregària, cria en colònia.")
  assert.equal(descriu(e('autòctona', 'hivernant', 'gregària'), 'llobregat'), 'Autòctona. Gregària.')
  assert.equal(descriu(e('', '', '', 'sola'), 'ebre'), 'Cria sola.')
  assert.equal(descriu(e(''), 'ebre'), '')
  assert.equal(descriu({ ...e('autòctona', '', 'gregària')!, mida: 'molt petita' }, 'ebre'), 'Autòctona. Gregària. Mida molt petita.')
})

test('els hàbits es llegeixen i es poden triar', () => {
  const bernat = { ...e('autòctona')!, activitat: 'diürna', on_menja: "a l'aigua, a terra" } as const
  assert.equal(descriu(bernat, 'ebre'), "Autòctona. Diürna, menja a l'aigua i a terra.")
  assert.ok(teHabit(bernat, "a l'aigua") && teHabit(bernat, 'a terra') && teHabit(bernat, 'diürna'))
  assert.ok(!teHabit(bernat, 'volant') && !teHabit(e(''), 'nocturna') && !teHabit(undefined, 'diürna'))
})

test('la lletra es llegeix bé sobre el color de cada grup', () => {
  const llum = (c: string) => {
    const hex = c.length === 4 ? [...c.slice(1)].map((x) => x + x).join('') : c.slice(1)
    const [r, g, b] = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!
  }
  for (const [grup, [, fons, lletra]] of Object.entries(GRUPS)) {
    const [a, b] = [llum(fons), llum(lletra)].sort((x, y) => y - x)
    assert.ok((a! + 0.05) / (b! + 0.05) >= 4.5, grup)
  }
})

test('els animals, les plantes, els objectes i les persones no es barregen', () => {
  const v = (nom: string, mena: string, especie: string | null = null) => ({ nom, mena, especie }) as Parameters<typeof grupDeVist>[0]
  assert.equal(grupDeVist(v('ocell', 'animal', 'Ardea alba'), true, e('invasora'), 'ebre'), 'invasora')
  assert.equal(grupDeVist(v('ocell', 'animal', 'Ardea alba'), false, e('invasora'), 'ebre'), 'desconeguda')
  assert.equal(grupDeVist(v('ocell', 'animal'), false, undefined, 'ebre'), 'desconeguda')
  assert.equal(grupDeVist(v('gos', 'animal'), false, undefined, 'ebre'), 'domestica')
  assert.deepEqual(['planta', 'objecte', 'persona'].map((m) => grupDeVist(v('x', m), false, undefined, 'ebre')), ['planta', 'objecte', 'persona'])
  assert.ok(!GRUPS_ANIMALS.some((g) => ['planta', 'objecte', 'persona'].includes(g)))
})
