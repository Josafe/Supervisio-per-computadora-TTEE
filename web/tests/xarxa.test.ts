import assert from 'node:assert/strict'
import { test } from 'node:test'
import { demana, ErrorApi } from '../src/api.ts'
import { comprimeix, enMB, Paciencia } from '../src/xarxa.ts'

test("amb l'estalvi s'envia WebP, i si l'aparell no en sap fer, JPEG", async () => {
  const llenc = (sap: string[]) => ({ toBlob: (r: BlobCallback, tipus?: string) => r(new Blob(['x'], { type: sap.includes(tipus!) ? tipus! : 'image/png' })) })
  const tipus = async (sap: string[], estalvia: boolean) => (await comprimeix(llenc(sap), estalvia)).type
  assert.equal(await tipus(['image/webp', 'image/jpeg'], true), 'image/webp')
  assert.equal(await tipus(['image/webp', 'image/jpeg'], false), 'image/jpeg')
  assert.equal(await tipus(['image/jpeg'], true), 'image/jpeg')
  await assert.rejects(comprimeix({ toBlob: (r: BlobCallback) => r(null) }, true))
  let demanada = 0 // una foto quieta es comprimeix menys
  await comprimeix({ toBlob: (r, tipus, q) => { demanada = q as number; r(new Blob(['x'], { type: tipus! })) } }, false, 0.9)
  assert.equal(demanada, 0.9)
})

test("el primer cop s'espera molt, després poc, i més cada cop que falla", () => {
  const p = new Paciencia(), segons = () => p.caduca / 1000
  assert.equal(segons(), 150)
  p.be()
  assert.equal(segons(), 20)
  const seguits = [1, 2, 3, 4].map(() => { p.malament(); return segons() })
  assert.deepEqual(seguits, [40, 80, 150, 20]) // després d'esperar tant, es torna a provar de pressa
  p.be()
  assert.equal(segons(), 20)
})

test('una petició penjada caduca, i la que atura qui mira no és cap error del servidor', async (t) => {
  const penjada = (_: unknown, { signal }: RequestInit) => new Promise<Response>((_be, malament) => signal!.addEventListener('abort', () => malament(new DOMException('tallada', 'AbortError'))))
  t.mock.method(globalThis, 'fetch', penjada as typeof fetch)
  await assert.rejects(demana('/viu', { caduca: 10 }), (e) => e instanceof ErrorApi && e.codi === 0 && /cobertura/.test(e.message))
  const talla = new AbortController(), aturada = demana('/viu', { senyal: talla.signal, caduca: 5000 })
  talla.abort()
  await assert.rejects(aturada, (e) => e instanceof DOMException)
  t.mock.method(globalThis, 'fetch', (async () => new Response('{"ms": 3}')) as typeof fetch)
  assert.deepEqual(await demana('/viu', { caduca: 10 }), { ms: 3 })
  t.mock.method(globalThis, 'fetch', (async () => new Response(null, { status: 204 })) as typeof fetch)
  assert.equal(await demana('/viu'), undefined)
})

test('les dades gastades', () => assert.equal(enMB(12_340_000), '12,3 MB'))
