// Les pantalles, obertes de veritat en un navegador i tocades com ho faria una persona. L'aplicació és d'usar i llençar, amb models
// falsos: comprova que les pantalles van, no que els noms dels animals siguin bons.
//
//   npm run pantalles --prefix web
//
// Si una falla, la imatge de com estava queda a la carpeta que diu l'error.
import assert from 'node:assert/strict'
import { spawn, type ChildProcess } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { createInterface } from 'node:readline'
import { after, before, describe, test } from 'node:test'
import { build } from 'vite'
import { Navegador, type Pagina } from './navegador.ts'

const WEB = resolve(import.meta.dirname, '..'), PROJECTE = resolve(WEB, '..')
const FALLES = join(tmpdir(), 'fauna-pantalles')
const PYTHON = ['.venv/Scripts/python.exe', '.venv/bin/python'].map((p) => join(PROJECTE, p)).find((p) => existsSync(p)) ?? 'python'

let carpeta: string, servidor: ChildProcess, navegador: Navegador, app: { adreca: string; usuari: string; clau: string; foto: string; estol: string; gran: string }, sessio: string
let queixes = '' // el que el servidor escriu quan alguna cosa va malament
let camera: number // la que hi ha des del principi

/** Una petició com la que faria la pantalla, per preparar el que calgui. */
async function demana(cami: string, method = 'GET', cos?: unknown) {
  const r = await fetch(`${app.adreca}/api${cami}`, { method, headers: { cookie: `fauna_sessio=${sessio}`, ...(cos && !(cos instanceof Uint8Array) ? { 'content-type': 'application/json' } : {}) },
    body: cos instanceof Uint8Array ? cos as BodyInit : cos ? JSON.stringify(cos) : undefined })
  assert.ok(r.ok, `${method} ${cami}: ${r.status} ${await r.clone().text()}`)
  return r
}

before(async () => {
  carpeta = mkdtempSync(join(tmpdir(), 'fauna-prova-'))
  rmSync(FALLES, { recursive: true, force: true })
  // Es construeixen a part: les de web/dist poden ser d'una aplicació engegada.
  await build({ root: WEB, logLevel: 'error', build: { outDir: join(carpeta, 'web'), emptyOutDir: true, reportCompressedSize: false, chunkSizeWarningLimit: 2000 } })
  servidor = spawn(PYTHON, ['-X', 'utf8', join(PROJECTE, 'tests/servidor_pantalles.py'), carpeta, join(carpeta, 'web')], { cwd: PROJECTE, stdio: 'pipe' })
  servidor.stderr!.on('data', (tros) => { queixes += tros })
  app = JSON.parse(await new Promise<string>((fet, falla) => {
    createInterface({ input: servidor.stdout! }).once('line', fet)
    servidor.once('exit', (codi) => falla(new Error(`el servidor de prova s'ha aturat: ${codi}\n${queixes}`)))
  }))
  const r = await fetch(`${app.adreca}/api/entrada`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ usuari: app.usuari, clau: app.clau }) })
  sessio = r.headers.getSetCookie().join(';').match(/fauna_sessio=([^;]+)/)![1]!
  camera = (await (await demana('/cameres', 'POST', { nom: 'Bassa de prova' })).json()).id
  await demana(`/cameres/${camera}/punt`, 'PUT', { lat: 40.7, lon: 0.75, zona: true })
  navegador = await Navegador.obre(carpeta)
}, { timeout: 60_000 })

after(async () => {
  await navegador?.tanca()
  if (servidor && servidor.exitCode === null) {
    const fora = new Promise((fet) => servidor.once('exit', fet))
    servidor.stdin!.end()
    await fora
  }
  rmSync(carpeta, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 })
  assert.ok(!queixes.includes('Exception in ASGI application'), `el servidor ha tingut errors:\n${queixes}`)
})

type Opcions = Parameters<Navegador['pagina']>[1] & { dins?: boolean }
/** Una prova amb la seva pròpia finestra. També falla si a la pàgina hi ha hagut cap error que no es veia. */
function prova(nom: string, opcions: Opcions, fes: (p: Pagina) => Promise<void>) {
  test(nom, { timeout: 60_000 }, async () => {
    const p = await navegador.pagina(app.adreca, opcions)
    try {
      if (opcions.dins !== false) await p.galeta('fauna_sessio', sessio)
      await fes(p)
      assert.deepEqual(p.errors, [], 'la pàgina ha tingut errors')
    } catch (error) {
      mkdirSync(FALLES, { recursive: true })
      const imatge = join(FALLES, `${nom.replace(/[^\p{L}\d]+/gu, '_')}.png`)
      await p.foto(imatge).catch(() => {})
      ;(error as Error).message += `\nImatge: ${imatge}`
      throw error
    } finally { await p.tanca() }
  })
}

/** Puja una foto per una càmera i espera que estigui analitzada. */
async function analitza(nom: string) {
  const { id } = await (await demana('/analisis', 'POST', { nom, camera, mes: 5 })).json()
  await demana(`/analisis/${id}/fitxers/foto.jpg`, 'PUT', readFileSync(app.estol))
  await demana(`/analisis/${id}/comenca`, 'POST')
  for (let k = 0; k < 100; k++) {
    const { estat, error } = await (await demana(`/analisis/${id}`)).json()
    if (estat === 'feta') return id as number
    assert.notEqual(estat, 'fallada', error)
    await new Promise((fet) => setTimeout(fet, 100))
  }
  throw new Error("l'anàlisi no acaba")
}

describe('pantalles', { concurrency: 3 }, () => {
prova("s'entra amb la contrasenya bona i no amb una de dolenta", { dins: false }, async (p) => {
  await p.ves('/especies')
  await p.escriu('Usuari', app.usuari)
  await p.escriu('Contrasenya', 'aquesta no ho és')
  await p.toca('button', 'Entra')
  await p.fins(`!!prova.troba('[role=alert]')`, "l'avís que no és bona")
  assert.equal(await p.mira(`prova.troba('input', 'Contrasenya').value`), '', 'la contrasenya dolenta no es queda escrita')
  await p.escriu('Contrasenya', app.clau)
  await p.tecla('Enter')
  await p.fins(`!!prova.troba('h1', 'Espècies')`, 'la pantalla que es demanava')
  const baixat = `performance.getEntriesByType('resource').reduce((suma, r) => suma + r.transferSize, 0)`
  await p.ves('/viu')
  await p.fins(`!!prova.troba('h1', 'Prova en viu')`, 'la prova en viu')
  assert.ok(await p.mira<number>(baixat) < 20_000, 'el segon cop gairebé no es baixa res')
  await p.ves('/compte')
  await p.toca('button', 'Surt')
  await p.fins(`!!prova.troba('input', 'Contrasenya')`, "l'entrada, un cop fora")
  await p.ves('/')
  await p.fins(`!!prova.troba('input', 'Contrasenya')`, "l'entrada, en tornar-hi")
})

// Cada pantalla, a la mida d'un telèfon, d'un de petit i d'un ordinador.
const MIDES = [[390, 750, true], [320, 560, true], [1280, 800, false]] as const
// En un telèfon, si alguna cosa és massa ampla, innerWidth també creix: es compara amb l'amplada que s'ha demanat.
const REVISA = `(() => {
  const m = [], amplada = document.documentElement.scrollWidth, ample = screen.width
  if (amplada > ample) m.push('sobra amplada: ' + amplada + ' en lloc de ' + ample + ', per ' + [...document.querySelectorAll('main *')].filter((e) => prova.esVeu(e) && e.getBoundingClientRect().right > ample + 1).slice(0, 3).map((e) => e.tagName + ' «' + prova.nom(e).slice(0, 40) + '»').join(', '))
  for (const e of document.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea')) if (prova.esVeu(e) && !prova.nom(e)) m.push('sense nom: ' + e.outerHTML.slice(0, 120))
  for (const e of document.images) if (e.complete && !e.naturalWidth && prova.esVeu(e)) m.push('imatge trencada: ' + e.src)
  for (const e of document.querySelectorAll('[role=alert]')) if (prova.esVeu(e)) m.push('surt un avís: ' + e.innerText)
  return m })()`
// El títol que ha de tenir cada una: així se sap que és ella i no la de «no existeix».
const PANTALLES: Record<string, string>[] = [
  { '/': 'Inici', '/repas': 'Repàs', '/cameres': 'Càmeres', '/cameres/nova': 'Afegeix una càmera', '/cameres/CAMERA': 'Bassa de prova', '/mapa': 'Mapa', '/viu': 'Prova en viu' },
  { '/analisis': 'Anàlisis', '/analisis/ANALISI': 'Pantalles 2', '/especies': 'Espècies', '/afegits': 'Afegits', '/colleccio': 'La meva col·lecció', '/compte': 'El teu compte', '/no-existeix': 'No hi és' },
]
const AMB_DOS = ['/repas', '/analisis/ANALISI', '/especies'] // surten a la foto amb dos ocells
PANTALLES.forEach((unes, k) => prova(`les pantalles es veuen bé a tres mides: ${Object.values(unes).join(', ')}`, {}, async (p) => {
  const analisi = await analitza(`Pantalles ${k + 1}`), malament: string[] = []
  for (const [cami, titol] of Object.entries(unes)) {
    await p.ves(cami.replace('CAMERA', String(camera)).replace('ANALISI', String(analisi)))
    await p.fins(`document.title === ${JSON.stringify(`${titol} · Fauna del Delta`)} && !!prova.troba('h1') && ![...document.querySelectorAll('[role=status]')].some((e) => prova.esVeu(e) && e.innerText.startsWith("S'est"))`, `${cami}, ja carregada, amb el títol «${titol}»`)
    for (const [ample, alt, dits] of MIDES) {
      await p.mida(ample, alt, dits)
      await p.fins(`screen.width === ${ample}`, 'la mida nova')
      if (AMB_DOS.includes(cami)) await p.diu('Com a mínim 2 alhora')
      malament.push(...(await p.mira<string[]>(REVISA)).map((m) => `${cami}, a ${ample} × ${alt}: ${m}`))
    }
  }
  assert.deepEqual(malament, [])
}))

prova("s'analitza una foto i se'n repassa el que ha trobat", {}, async (p) => {
  await p.ves(`/analisis?camera=${camera}`)
  await p.posaFitxer('input[type=file]', app.foto)
  await p.diu('1 fitxer triat')
  await p.escriu('Nom', 'La meva sortida')
  await p.toca('button', "Comença l'anàlisi")
  await p.toca('table a', 'La meva sortida')
  await p.diu('Ibis sagrat')
  const analisi = Number((await p.mira<string>('location.pathname')).split('/').pop())

  await p.ves(`/repas?analisi=${analisi}`)
  await p.diu('En queden 1')
  await p.fins(`!!prova.troba('h2', 'Ibis sagrat')`, "l'espècie proposada")
  await p.toca('button', 'Sí, ho és')
  await p.diu('Ja no queda res per repassar.')
  await p.toca('button', 'Desfés')
  await p.diu('En queden 1')

  // Si no hi ha xarxa, la resposta no es pot donar per bona.
  await p.xarxa(false)
  await p.toca('button', 'No ho sé')
  await p.diu("No s'ha desat la resposta")
  assert.ok(await p.hiHa('button', 'Sí, ho és'))
  await p.xarxa(true)
  await p.toca('button', 'Sí, ho és')
  await p.diu('Ja no queda res per repassar.')
  await p.ves(`/repas?analisi=${analisi}`)
  await p.diu('Tot repassat')
  await p.diu("El nom era bo en 1 de 1 cas repassat.")

  // Una resposta es pot canviar encara que ja s'hagi sortit del repàs.
  await p.ves(`/analisis/${analisi}`)
  await p.diu('Calia avisar en 1 de 1 avís.')
  await p.toca('button', 'Torna a repassar Ibis sagrat')
  await p.diu('En queden 1')
  await p.toca('button', 'No és cap ocell')
  await p.diu('Calia avisar en 0 de 1 avís.')
})

prova("s'afegeix una càmera, se'n canvien les regles i s'esborra", {}, async (p) => {
  await p.ves('/cameres/nova')
  await p.escriu('Nom de la càmera', 'Llacuna nord')
  assert.ok(await p.mira(`prova.troba('button', 'Continua').disabled`), 'sense foto no es pot continuar')
  await p.posaFitxer('input[type=file]', app.foto)
  await p.toca('button', 'Continua')
  await p.toca('label', 'Barques massa a prop')
  await p.toca('button', 'Continua')
  await p.diu('En aquesta foto troba Ibis sagrat. 1 avisaria')
  await p.toca('button', 'Acaba i dibuixa les zones')
  await p.fins(`!!prova.troba('h1', 'Llacuna nord')`, 'la càmera nova')
  await p.diu('Tot desat')

  await p.toca('summary', 'Nom i foto de la càmera')
  await p.escriu('Nom', 'Llacuna sud')
  await p.toca('button', 'Canvia el nom')
  await p.fins(`!!prova.troba('h1', 'Llacuna sud')`, 'el nom nou')
  await p.toca('button', 'Esborra la càmera')
  await p.toca('dialog button', 'Esborra-la')
  await p.fins(`location.pathname === '/cameres'`, 'la llista de càmeres')
  await p.diu('Bassa de prova')
  assert.ok(!(await p.text()).includes('Llacuna sud'), 'la càmera esborrada ja no hi és')
})

const OBERT = `document.querySelector('dialog[aria-label="Càmera"]').matches(':modal')`
prova('la prova en viu: càmera, foto, fitxa i aturar-la', { permisos: ['videoCapture', 'audioCapture', 'cameraPanTiltZoom'] }, async (p) => {
  await p.ves('/viu')
  await p.toca('button', 'Engega la càmera')
  await p.fins(OBERT, 'la càmera a pantalla completa')
  await p.fins(`!!prova.troba('dialog ul button', 'Ibis sagrat')`, 'el nom de l\'animal sobre la imatge')
  // Tot ha de cabre, també girat i en un telèfon petit, i ser prou gros per al dit.
  for (const [ample, alt] of [[390, 750], [320, 560], [780, 340]] as const) {
    await p.mida(ample, alt)
    await p.fins(`screen.width === ${ample}`, 'la mida nova')
    assert.deepEqual(await p.mira(`[...document.querySelectorAll('dialog[aria-label="Càmera"] button')].filter((b) => { const r = b.getBoundingClientRect(); return r.width < 44 || r.height < 44 || r.top < 0 || r.bottom > innerHeight || (!b.closest('ul') && (r.left < 0 || r.right > innerWidth)) }).map((b) => prova.nom(b))`), [], `botons petits o fora, a ${ample} × ${alt}`)
  }
  await p.mida(390, 750)

  // Una finestra creix, i el botó es mou, fins que hi ha arribat tot.
  const sencera = `(() => { const d = [...document.querySelectorAll('dialog:modal')].at(-1); return [...d.querySelectorAll('img')].every((i) => i.complete) && ![...d.querySelectorAll('[role=status]')].some((e) => /^(S'est|Carregant)/.test(e.innerText)) })()`
  const tanca = async () => { await p.fins(sencera, 'la finestra, ja sencera'); await p.toca('dialog button', 'Tanca'); await p.fins(`document.querySelectorAll('dialog[open]').length === 1`, 'només la càmera oberta') }
  await p.toca('dialog button', 'Zoom de 2')
  await p.fins(`!!prova.troba('dialog button[aria-pressed=true]', 'Zoom de 2')`, 'el zoom de 2')
  await p.toca('dialog button', 'Fes una foto')
  await p.fins(`document.querySelectorAll('dialog[open]').length === 2`, 'la foto oberta')
  await tanca()
  await p.toca('dialog button', "Torna a obrir l'última foto")
  await p.fins(`document.querySelectorAll('dialog[open]').length === 2`, "l'última foto, un altre cop")
  await tanca()
  await p.toca('dialog ul button', 'Ibis sagrat')
  await p.fins(`!!prova.troba('dialog h2', 'Ibis sagrat')`, 'la fitxa')
  await tanca()

  await p.tecla('Escape')
  await p.fins(`!${OBERT}`, 'la pàgina, fora de la pantalla completa')
  const abans = await p.mira<number>(`document.querySelector('video').currentTime`)
  await p.fins(`document.querySelector('video').currentTime > ${abans}`, 'la càmera encara engegada')
  await p.toca('button', 'Atura la càmera')
  await p.fins(`!!prova.troba('button', 'Engega la càmera')`, 'la càmera aturada')
  assert.deepEqual(await p.mira(`document.querySelector('video').srcObject.getTracks().map((t) => t.readyState)`), ['ended'], 'la càmera de debò també s\'apaga')
})

prova("des del visor s'obre la càmera del telèfon, i la foto es mira amb detall", { permisos: ['videoCapture', 'audioCapture', 'cameraPanTiltZoom'] }, async (p) => {
  const ENTRADA = 'input[type=file][capture]', boto = "Fes la foto amb l'aplicació de càmera del telèfon", engegada = `${OBERT} && document.querySelector('video').srcObject?.getTracks().every((t) => t.readyState === 'live')`
  await p.ves('/viu')
  await p.senseFinestres()
  await p.toca('button', 'Engega la càmera')
  await p.fins(engegada, 'la càmera a pantalla completa')
  await p.toca('dialog button', boto)
  await p.fins(`!${OBERT}`, "la càmera d'aquí, apagada: el telèfon no en deixa tenir dues")
  await p.cancela(ENTRADA)
  await p.fins(engegada, 'un altre cop la càmera, a pantalla completa, sense haver fet cap foto')
  // Si es torna abans que el navegador avisi que la pantalla completa s'ha tancat, l'avís vell no l'ha de treure.
  await p.mira(`(async () => { prova.troba('dialog button', ${JSON.stringify(boto)}).click(); for (let i = 0; i < 20; i++) await null; document.querySelector('${ENTRADA}').dispatchEvent(new Event('cancel')); await new Promise((r) => setTimeout(r, 400)) })()`)
  await p.fins(engegada, 'la càmera encara a pantalla completa, tot i tornar-hi de seguida')

  await p.toca('dialog button', boto)
  await p.fins(`!${OBERT}`, "la càmera d'aquí, apagada")
  await p.posaFitxer(ENTRADA, app.gran)
  await p.fins(`!!prova.troba('dialog ul button', 'Ibis sagrat') && !prova.troba('dialog [role=alert]')`, "l'animal de la foto")
  assert.equal(await p.mira(`performance.getEntriesByType('resource').filter((r) => r.name.includes('detall=true')).length`), 1, 'la foto sencera només viatja un cop')
  assert.deepEqual(await p.mira(`(() => { const i = prova.troba('dialog img', 'La foto que has fet'); return [i.naturalWidth, i.naturalHeight] })()`), [4096, 2731])
  await p.toca('dialog button', 'Tanca')
  await p.fins(engegada, 'la càmera, com estava')
})

prova('la prova en viu diu per què no va, si no té permís', { permisos: [] }, async (p) => {
  await p.ves('/viu')
  await p.toca('button', 'Engega la càmera')
  await p.diu('El navegador no té permís per fer servir la càmera')
  assert.ok(await p.hiHa('button', 'Engega la càmera'), 'es pot tornar a provar')
})

prova('un convidat hi entra amb el seu enllaç i no veu res més', {}, async (p) => {
  await p.ves('/compte')
  await p.escriu('Per a qui', 'Visita de prova')
  await p.toca('button', "Crea l'enllaç")
  await p.fins(`!!prova.troba('input', 'Enllaç')`, "l'enllaç")
  const enllac = new URL(await p.mira<string>(`prova.troba('input', 'Enllaç').value`))

  const altre = await navegador.pagina(app.adreca, {})
  try {
    await altre.ves(enllac.pathname + enllac.hash)
    await altre.toca('button', 'Entra com a convidat')
    await altre.fins(`!!prova.troba('h1', 'Prova en viu')`, 'la prova en viu')
    assert.equal(await altre.mira('location.hash'), '', "el codi no es queda a l'adreça")
    for (const cami of ['/cameres', '/repas', '/compte', '/']) {
      await altre.ves(cami)
      await altre.fins(`!!prova.troba('h1', 'Prova en viu')`, `la prova en viu en lloc de ${cami}`)
    }
    assert.equal(await altre.mira(`fetch('/api/cameres').then((r) => r.status)`), 403)
    await altre.ves('/colleccio')
    await altre.fins(`!!prova.troba('h1')`, 'la seva col·lecció')
    assert.deepEqual(altre.errors, [])

    await p.toca('button', 'Treu Visita de prova')
    await p.fins(`!prova.troba('button', 'Treu Visita de prova')`, 'la invitació treta')
    await altre.toca('a', 'Prova en viu')
    await altre.diu('Demana un enllaç nou')
    await altre.ves('/') // i si ho torna a obrir l'endemà, també
    await altre.diu("torna a obrir l'enllaç de la teva invitació")
    await altre.toca('button', 'Tinc usuari i contrasenya')
    await altre.fins(`!!prova.troba('input', 'Contrasenya')`, "l'entrada amb contrasenya")
  } finally { await altre.tanca() }
})
})
