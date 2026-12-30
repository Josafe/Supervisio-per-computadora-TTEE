import assert from 'node:assert/strict'
import { test } from 'node:test'
import { acaba, adrecaOnvif, capOnMira, comenca, minuts, movimentDe, pas, PER_COMENCAR, veta } from '../src/recorregut.ts'

const M = { ...PER_COMENCAR, adreca: 'http://a/' }
const VISTA = { pan: 170, tilt: -5, focal: 10, tros: [155, -15, 185, 5] as [number, number, number, number], imatge: '' }

test("l'adreça del moviment surt de la del vídeo, sense el port ni la contrasenya", () => {
  assert.equal(adrecaOnvif('rtsp://***@192.168.1.50:554/…'), 'http://192.168.1.50/onvif/device_service')
  assert.equal(adrecaOnvif('rtsp://camera'), 'http://camera/onvif/device_service')
  assert.equal(adrecaOnvif(null), '')
})

test('la contrasenya desada no torna: només es diu si n\'hi ha', () => {
  const m = movimentDe({ font: null, moviment: { ...M, clau: null, te_clau: true } })
  assert.equal(m.clau, null)
  assert.ok(!('te_clau' in m))
})

test('un pas és mig tros del que es veu, i no passa dels topalls', () => {
  assert.deepEqual(pas(VISTA, 'dreta', M), { pan: -175, tilt: -5, focal: 10 })
  assert.deepEqual(pas(VISTA, 'amunt', M), { pan: 170, tilt: 0, focal: 10 })
  assert.equal(pas({ ...VISTA, focal: 100 }, 'mes', M).focal, 120)
  assert.equal(pas(VISTA, 'amunt', { ...M, tilt: [0, -90] }).tilt, 0)
})

test("on acaba sempre queda a la dreta d'on comença", () => {
  const des = comenca({ ...M, fins: -160 }, [155, 0, 185, 0])
  assert.deepEqual([des.des, des.fins], [155, 200])
  const fins = acaba({ ...M, des: 155 }, [-190, 0, -170, 0])
  assert.equal(fins.fins, 190)
  assert.ok(acaba({ ...M, des: -10 }, [0, 0, -10, 0]).fins === 350)
  const curta = { ...M, pan: [90, -90] as [number, number] }  // una que no gira del tot, i va al revés
  assert.equal(comenca(curta, [-110, 0, -70, 0]).des, -90)
  assert.equal(acaba(curta, [70, 0, 110, 0]).fins, 90)
})

test('en paraules', () => {
  assert.equal(capOnMira({ pan: -12.34, tilt: -3, focal: 9.6 }, 4.8), "12,3° a l'esquerra, 3° per sota de l'horitzó, zoom ×2")
  assert.equal(capOnMira({ pan: 0, tilt: 0, focal: 4.8 }, 4.8), "Recte, a l'horitzó, zoom ×1")
  assert.deepEqual([minuts(80), minuts(600)], ['80 segons', '10 minuts'])
  assert.deepEqual(veta(M, [1.04, 2, 3, 4]).vetades, [[1, 2, 3, 4]])
})
