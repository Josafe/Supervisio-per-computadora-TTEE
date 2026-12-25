import assert from 'node:assert/strict'
import { test } from 'node:test'
import { deText, nomAparell } from '../src/telefon.ts'

test("el nom d'un aparell", () => {
  const casos: [string, string][] = [
    ['Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36', 'Chrome a Android'],
    ['Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36 Edg/140.0.0.0', 'Edge a Windows'],
    ['Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1', 'Safari a iPhone'],
    ['res', 'Navegador'],
  ]
  for (const [agent, nom] of casos) assert.equal(nomAparell(agent), nom)
})

test('la clau del servidor', () => assert.deepEqual([...deText('-_8')], [251, 255]))
