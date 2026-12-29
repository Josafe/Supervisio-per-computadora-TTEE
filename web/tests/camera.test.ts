import assert from 'node:assert/strict'
import { test } from 'node:test'
import { deDarrere } from '../src/camera.ts'

const a = (deviceId: string, label: string, kind: MediaDeviceKind = 'videoinput') => ({ deviceId, label, kind })

test('només es pot triar objectiu si darrere n\'hi ha més d\'un', () => {
  assert.deepEqual(deDarrere([a('1', 'camera2 1, facing front'), a('0', 'camera2 0, facing back'), a('m', 'back mic', 'audioinput')]), [])
  assert.deepEqual(deDarrere([a('1', 'camera2 1, facing front'), a('0', 'camera2 0, facing back'), a('2', 'camera2 2, facing back')]), [{ id: '0', nom: 'Objectiu 1' }, { id: '2', nom: 'Objectiu 2' }])
  assert.deepEqual(deDarrere([a('x', 'Back Telephoto Camera'), a('y', 'Back Camera')]).map((o) => o.nom), ['Back Telephoto Camera', 'Back Camera'])
  assert.deepEqual(deDarrere([a('', ''), a('', '')]), []) // sense permís no en diu el nom
})
