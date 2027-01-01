// Un Chrome sense finestra, portat pel seu protocol de proves (CDP). Sense cap paquet: Node ja sap parlar per WebSocket.
import { spawn, type ChildProcess } from 'node:child_process'
import { existsSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const LLOCS = [process.env.CHROME, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
const PACIENCIA = 10_000
export const dorm = (ms: number) => new Promise((fet) => setTimeout(fet, ms))

type Dades = Record<string, any>
type Escolta = (metode: string, dades: Dades) => void

export class Navegador {
  private proces: ChildProcess
  private canal!: WebSocket
  private espera = new Map<number, (r: Dades) => void>()
  private escolten = new Map<string, Escolta>()
  private ultim = 0

  private constructor(proces: ChildProcess) { this.proces = proces }

  static async obre(carpeta: string): Promise<Navegador> {
    const programa = LLOCS.find((l) => l && existsSync(l))
    if (!programa) throw new Error("no s'ha trobat el Chrome ni l'Edge. Digues on és amb la variable CHROME")
    // Fa veure que hi ha una càmera i un micròfon. Les pàgines del fons no s'han d'alentir.
    const proces = spawn(programa, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${join(carpeta, 'chrome')}`, '--no-first-run',
      '--no-default-browser-check', '--use-fake-device-for-media-stream', '--disable-gpu', '--disable-renderer-backgrounding', '--disable-background-timer-throttling',
      '--disable-backgrounding-occluded-windows', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] })
    const nou = new Navegador(proces)
    const adreca = await new Promise<string>((fet, falla) => {
      let text = ''
      const prou = setTimeout(() => falla(new Error(`el navegador no s'obre: ${text}`)), 20_000)
      proces.stderr!.on('data', (tros) => { const on = (text += tros).match(/listening on (ws:\S+)/)?.[1]; if (on) { clearTimeout(prou); fet(on) } })
      proces.on('error', falla)
    })
    nou.canal = new WebSocket(adreca)
    await new Promise((fet) => { nou.canal.onopen = fet })
    nou.canal.onmessage = ({ data }) => {
      const m = JSON.parse(data as string) as Dades
      if (m.id) { nou.espera.get(m.id)?.(m); nou.espera.delete(m.id) } else nou.escolten.get(m.sessionId)?.(m.method, m.params)
    }
    return nou
  }

  async envia(method: string, params: Dades = {}, sessionId?: string): Promise<Dades> {
    const id = ++this.ultim
    const r = await new Promise<Dades>((fet) => { this.espera.set(id, fet); this.canal.send(JSON.stringify({ id, method, params, sessionId })) })
    if (r.error) throw new Error(`${method}: ${r.error.message}`)
    return r.result
  }

  /** Una finestra privada: cap galeta ni cap memòria de les altres. */
  async pagina(arrel: string, opcions: { ample?: number; alt?: number; dits?: boolean; permisos?: string[] } = {}): Promise<Pagina> {
    const { browserContextId } = await this.envia('Target.createBrowserContext')
    if (opcions.permisos) await this.envia('Browser.grantPermissions', { browserContextId, origin: arrel, permissions: opcions.permisos })
    const { targetId } = await this.envia('Target.createTarget', { url: 'about:blank', browserContextId })
    const { sessionId } = await this.envia('Target.attachToTarget', { targetId, flatten: true })
    const p = new Pagina(arrel, (m, d) => this.envia(m, d, sessionId), () => this.envia('Target.disposeBrowserContext', { browserContextId }))
    this.escolten.set(sessionId, p.rep)
    await p.prepara(opcions.ample ?? 390, opcions.alt ?? 750, opcions.dits ?? true)
    return p
  }

  async tanca() {
    const fora = new Promise((fet) => this.proces.once('exit', fet))
    await Promise.race([this.envia('Browser.close').catch(() => {}), dorm(2000)])
    await Promise.race([fora, dorm(3000)])
    this.proces.kill()
  }
}

/** Codi que corre dins de la pàgina. El nom d'una cosa és el que en diria un lector de pantalla. */
const DINS = `window.prova = {
  nom(e) {
    const per = e.getAttribute('aria-labelledby')
    const text = e.getAttribute('aria-label') || (per && per.split(' ').map((i) => document.getElementById(i)?.textContent).join(' ')) || (e.labels?.length ? [...e.labels].map((l) => l.textContent).join(' ') : '')
      || e.innerText || e.getAttribute('alt') || e.querySelector?.('img[alt]')?.alt || e.title || e.placeholder || ''
    return text.replace(/\\s+/g, ' ').trim()
  },
  esVeu(e) { return e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().width > 0 },
  troba(tria, nom) { // amb un diàleg obert només es pot tocar el que hi ha a dins
    const dalt = [...document.querySelectorAll('dialog:modal')].at(-1) ?? document
    const tots = [...document.querySelectorAll(tria)].filter((e) => dalt.contains(e) && this.esVeu(e))
    return nom === undefined ? tots[0] : tots.find((e) => this.nom(e) === nom) ?? tots.find((e) => this.nom(e).startsWith(nom))
  },
}`

export class Pagina {
  /** El que ha anat malament sense que ningú ho veiés: excepcions, errors de la consola i respostes 5xx. */
  errors: string[] = []
  readonly arrel: string
  private envia: (metode: string, dades?: Dades) => Promise<Dades>
  tanca: () => Promise<unknown>

  constructor(arrel: string, envia: (metode: string, dades?: Dades) => Promise<Dades>, tanca: () => Promise<unknown>) {
    this.arrel = arrel
    this.envia = envia
    this.tanca = tanca
  }

  rep: Escolta = (metode, d) => {
    if (metode === 'Runtime.exceptionThrown') this.errors.push(d.exceptionDetails.exception?.description ?? d.exceptionDetails.text)
    if (metode === 'Runtime.consoleAPICalled' && d.type === 'error') this.errors.push(d.args.map((a: Dades) => a.value ?? a.description).join(' '))
    if (metode === 'Network.responseReceived' && d.response.status >= 500) this.errors.push(`${d.response.status} ${d.response.url}`)
  }

  async prepara(ample: number, alt: number, dits: boolean) {
    for (const que of ['Runtime', 'Page', 'Network']) await this.envia(`${que}.enable`)
    await this.envia('Page.addScriptToEvaluateOnNewDocument', { source: DINS })
    await this.mida(ample, alt, dits)
  }

  async mida(ample: number, alt: number, dits = true) {
    await this.envia('Emulation.setDeviceMetricsOverride', { width: ample, height: alt, screenWidth: ample, screenHeight: alt, deviceScaleFactor: 1, mobile: dits,
      screenOrientation: ample > alt ? { type: 'landscapePrimary', angle: 90 } : { type: 'portraitPrimary', angle: 0 } })
    await this.envia('Emulation.setTouchEmulationEnabled', { enabled: dits, maxTouchPoints: dits ? 5 : 1 })
  }

  async ves(cami: string) {
    await this.envia('Page.navigate', { url: this.arrel + cami })
    await this.fins(`document.readyState === 'complete' && window.prova && !!document.querySelector('#arrel')?.children.length`, `s'obri ${cami}`)
  }

  /** El valor d'una expressió dins de la pàgina. */
  async mira<T = unknown>(expressio: string): Promise<T> {
    const r = await this.envia('Runtime.evaluate', { expression: `(async () => (${expressio}))()`, awaitPromise: true, returnByValue: true })
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text)
    return r.result.value as T
  }

  /** Espera que una expressió sigui certa. En canviar de pàgina n'hi ha una estona que no se'n pot preguntar res. */
  async fins(expressio: string, que: string, ms = PACIENCIA) {
    for (const prou = Date.now() + ms; ;) {
      if (await this.mira(expressio).catch(() => false)) return
      if (Date.now() > prou) throw new Error(`no s'ha arribat a veure ${que}, a ${await this.mira('location.pathname')}. Hi diu: ${(await this.text()).slice(0, 600)}`)
      await dorm(50)
    }
  }

  text = () => this.mira<string>(`document.body.innerText.replace(/\\s+/g, ' ')`)
  diu = (text: string, ms?: number) => this.fins(`document.body.innerText.replace(/\\s+/g, ' ').includes(${JSON.stringify(text)})`, `«${text}»`, ms)
  hiHa = (tria: string, nom?: string) => this.mira<boolean>(`!!prova.troba(${JSON.stringify(tria)}, ${JSON.stringify(nom)})`)

  /** Toca una cosa com ho faria una persona: ha de ser a la pantalla, activa i sense res a sobre. */
  async toca(tria: string, nom?: string) {
    const quin = `prova.troba(${JSON.stringify(tria)}, ${JSON.stringify(nom)})`, que = `${tria} «${nom ?? ''}»`
    await this.fins(`${quin} && !${quin}.disabled`, `${que}, per tocar-ho`)
    // Quieta: una finestra creix quan n'arriba la foto, i el que s'anava a tocar es mou.
    const lloc = `(async () => { const e = ${quin}; e.scrollIntoView({ block: 'center', behavior: 'instant' }); const on = () => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] }
      const [x, y] = on(); await new Promise((r) => setTimeout(r, 120)); const [ax, ay] = on(), dalt = document.elementFromPoint(x, y)
      return x === ax && y === ay && dalt && e.contains(dalt) ? [x, y] : null })()`
    let punt: [number, number] | null = null
    for (const prou = Date.now() + PACIENCIA; !punt;) {
      punt = await this.mira<[number, number] | null>(lloc).catch(() => null)
      if (!punt && Date.now() > prou) throw new Error(`${que} no es pot tocar: es mou o té alguna cosa a sobre, a ${await this.mira('location.pathname')}`)
    }
    const [x, y] = punt
    const boto = { x, y, button: 'left', clickCount: 1 }
    await this.envia('Input.dispatchMouseEvent', { type: 'mousePressed', ...boto })
    await this.envia('Input.dispatchMouseEvent', { type: 'mouseReleased', ...boto })
  }

  async escriu(nom: string, text: string) {
    await this.toca('input:not([type=checkbox]):not([type=radio]), textarea', nom)
    await this.tecla('a', 2)
    await this.envia('Input.insertText', { text })
  }

  /** modificadors: 2 és Control. */
  async tecla(key: string, modifiers = 0) {
    const codis: Record<string, number> = { Escape: 27, Enter: 13 }, windowsVirtualKeyCode = codis[key] ?? key.toUpperCase().charCodeAt(0)
    const commands = modifiers === 2 && key === 'a' ? ['selectAll'] : undefined
    await this.envia('Input.dispatchKeyEvent', { type: 'keyDown', key, windowsVirtualKeyCode, modifiers, commands, text: key === 'Enter' ? '\r' : key.length === 1 && !modifiers ? key : undefined })
    await this.envia('Input.dispatchKeyEvent', { type: 'keyUp', key, windowsVirtualKeyCode, modifiers })
  }

  async posaFitxer(tria: string, cami: string) {
    await this.fins(`!!document.querySelector(${JSON.stringify(tria)})`, tria)
    const { root } = await this.envia('DOM.getDocument'), { nodeId } = await this.envia('DOM.querySelector', { nodeId: root.nodeId, selector: tria })
    await this.envia('DOM.setFileInputFiles', { nodeId, files: [cami] })
  }

  /** Que en demanar un fitxer no s'obri cap finestra del sistema. */
  senseFinestres = () => this.envia('Page.setInterceptFileChooserDialog', { enabled: true })
  /** Com si es tanqués la càmera del telèfon sense fer cap foto. */
  cancela = (tria: string) => this.mira(`document.querySelector(${JSON.stringify(tria)}).dispatchEvent(new Event('cancel'))`)
  xarxa = (engegada: boolean) => this.envia('Network.emulateNetworkConditions', { offline: !engegada, latency: 0, downloadThroughput: -1, uploadThroughput: -1 })
  galeta = (name: string, value: string) => this.envia('Network.setCookie', { name, value, url: this.arrel })
  foto = async (cami: string) => writeFileSync(cami, Buffer.from((await this.envia('Page.captureScreenshot')).data, 'base64'))
}
