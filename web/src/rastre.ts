/**
 * Els requadres segueixen el que marquen a cada imatge de la càmera, al mateix telèfon (RF-46). El servidor reconeix unes quantes
 * imatges per segon i la resposta sempre arriba tard: mentrestant es mira cap on s'ha mogut cada tros de la imatge.
 */
import { acosta, type Quadre } from './zoom.ts'

/** Una imatge petita en grisos. */
export interface Fotograma { quan: number; zoom: number; ample: number; alt: number; punts: Uint8Array }
type Punt = [x: number, y: number]
interface Entrada { foto: Fotograma; /** Quant s'ha mogut tota la imatge des de la primera. */ cam: Punt }
interface Seguit { foto: Fotograma; caixa: Quadre; mogut: Punt }

export const AMPLADA = 320 // píxels: prou per veure cap on va un ocell, i es llegeix en pocs mil·lisegons
const RECORDA = 3000 // mil·lisegons: el que pot trigar una resposta
const MOSTRES = 16, RADI = 10, RADI_CAM = 24
const CANVIAT = 12, PERDUT = 28 // de 255: diferència mitjana amb el tros que es buscava
const LLIGAT = 0.15 // sobre un cel llis tots els llocs s'assemblen: mana el que ha fet tota la imatge
const SALTS = 12 // imatges que es miren, com a molt, per posar al dia una resposta

/** Els punts d'un tros que es comparen, i quant valen a la primera imatge. */
function mostres({ punts, ample, alt }: Fotograma, [x1, y1, x2, y2]: Quadre, maxim: number) {
  const eix = (a: number, b: number, fi: number) => {
    const [c, d] = b - a < 12 ? [(a + b) / 2 - 6, (a + b) / 2 + 6] : [a, b], n = Math.min(maxim, Math.max(6, Math.round(d - c)))
    return Array.from({ length: n }, (_, i) => Math.floor(c + (i + 0.5) * (d - c) / n)).filter((p) => p >= 0 && p < fi)
  }
  const xs = eix(x1, x2, ample), ys = eix(y1, y2, alt)
  return { xs, ys, valors: Uint8Array.from(ys.flatMap((y) => xs.map((x) => punts[y * ample + x]!))) }
}

/** Cap on ha anat el tros: el lloc on s'assembla més, a prop d'on s'espera. */
function busca(m: ReturnType<typeof mostres>, { punts, ample, alt }: Fotograma, espera: Punt, radi: number, pas: number, lligat: number): { mogut: Punt; cost: number } {
  const total = m.xs.length * m.ys.length
  let millor: Punt = espera, minim = Infinity, cost = Infinity
  const prova = (dx: number, dy: number) => {
    let suma = 0, n = 0, i = 0
    for (const y0 of m.ys) {
      const y = y0 + dy
      if (y < 0 || y >= alt) { i += m.xs.length; continue }
      for (const x0 of m.xs) {
        const x = x0 + dx, v = m.valors[i++]!
        if (x >= 0 && x < ample) { suma += Math.abs(punts[y * ample + x]! - v); n++ }
      }
    }
    if (n < total / 2) return
    const c = suma / n, amb = c + lligat * Math.hypot(dx - espera[0], dy - espera[1])
    if (amb < minim) { minim = amb; cost = c; millor = [dx, dy] }
  }
  if (!total) return { mogut: espera, cost }
  for (let dy = -radi; dy <= radi; dy += pas) for (let dx = -radi; dx <= radi; dx += pas) prova(espera[0] + dx, espera[1] + dy)
  const [cx, cy] = millor
  for (let dy = 1 - pas; dy < pas; dy++) for (let dx = 1 - pas; dx < pas; dx++) if (dx || dy) prova(cx + dx, cy + dy)
  return { mogut: millor, cost }
}

/** Si ha canviat gairebé tota la imatge és que s'ha mogut la càmera. Si només n'ha canviat un tros, és el que hi vola. */
function haMogut({ xs, ys, valors }: ReturnType<typeof mostres>, { punts, ample }: Fotograma) {
  let canviats = 0
  ys.forEach((y, j) => xs.forEach((x, i) => { if (Math.abs(punts[y * ample + x]! - valors[j * xs.length + i]!) > 4) canviats++ }))
  return canviats > 0.1 * valors.length
}

const desplaca = ([x1, y1, x2, y2]: Quadre, [dx, dy]: Punt): Quadre => [x1 + dx, y1 + dy, x2 + dx, y2 + dy]

export class Rastre<Clau extends object> {
  private cua: Entrada[] = []
  private seguits = new Map<Clau, Seguit>()

  /** El zoom de l'última imatge: les caixes són d'aquella mida. */
  get zoom() { return this.cua.at(-1)?.foto.zoom ?? 1 }

  /** Una imatge nova de la càmera: mou tot el que se segueix. */
  entra(foto: Fotograma) {
    const abans = this.cua.at(-1)
    if (abans && (abans.foto.ample !== foto.ample || abans.foto.alt !== foto.alt || abans.foto.zoom !== foto.zoom)) {
      const cops = foto.zoom / abans.foto.zoom, x = foto.ample / abans.foto.ample, y = foto.alt / abans.foto.alt
      for (const s of this.seguits.values()) {
        const ara = desplaca(s.caixa, s.mogut), [a, b, c, d] = acosta([ara[0] / abans.foto.ample, ara[1] / abans.foto.alt, ara[2] / abans.foto.ample, ara[3] / abans.foto.alt], cops)
        Object.assign(s, { foto, mogut: [0, 0], caixa: [a * abans.foto.ample * x, b * abans.foto.alt * y, c * abans.foto.ample * x, d * abans.foto.alt * y] })
      }
      this.cua = [{ foto, cam: [0, 0] }]
      return
    }
    const cam: Punt = [0, 0]
    if (abans) {
      const tot = mostres(abans.foto, [0, 0, foto.ample, foto.alt], 24)
      const { mogut, cost } = haMogut(tot, foto) ? busca(tot, foto, [0, 0], RADI_CAM, 3, 0.02) : { mogut: [0, 0], cost: 0 }
      const m = cost < PERDUT ? mogut : [0, 0]
      cam[0] = abans.cam[0] + m[0]!
      cam[1] = abans.cam[1] + m[1]!
    }
    const ara = { foto, cam }
    if (abans) for (const s of this.seguits.values()) this.mou(s, abans, ara)
    this.cua.push(ara)
    while (foto.quan - this.cua[0]!.foto.quan > RECORDA) this.cua.shift()
  }

  /** Comença a seguir el que s'ha trobat en una imatge d'abans, i ho porta fins a on és ara. */
  comenca(caixes: Iterable<[Clau, Quadre]>, quan: number, zoom: number) {
    const ultima = this.cua.at(-1)
    if (!ultima) return
    let des = this.cua.length - 1
    while (des > 0 && this.cua[des]!.foto.quan > quan) des--
    const { ample, alt } = ultima.foto, pas = Math.max(1, Math.ceil((this.cua.length - 1 - des) / SALTS)), mateix = zoom === ultima.foto.zoom
    for (const [clau, caixa] of caixes) {
      const [x1, y1, x2, y2] = mateix ? caixa : acosta(caixa, ultima.foto.zoom / zoom)
      const s: Seguit = { foto: (mateix ? this.cua[des]! : ultima).foto, caixa: [x1 * ample, y1 * alt, x2 * ample, y2 * alt], mogut: [0, 0] }
      if (mateix) for (let i = des; i < this.cua.length - 1;) {
        const j = Math.min(i + pas, this.cua.length - 1)
        this.mou(s, this.cua[i]!, this.cua[j]!)
        i = j
      }
      this.seguits.set(clau, s)
    }
  }

  private mou(s: Seguit, abans: Entrada, ara: Entrada) {
    const passa: Punt = [ara.cam[0] - abans.cam[0], ara.cam[1] - abans.cam[1]], espera: Punt = [s.mogut[0] + passa[0], s.mogut[1] + passa[1]]
    let trobat = busca(mostres(s.foto, s.caixa, MOSTRES), ara.foto, espera, RADI, 2, LLIGAT)
    if (trobat.cost > CANVIAT) { // ha canviat d'aspecte: es busca com era a la imatge d'abans
      const caixa = desplaca(s.caixa, s.mogut), nou = busca(mostres(abans.foto, caixa, MOSTRES), ara.foto, passa, RADI, 2, LLIGAT)
      if (nou.cost < trobat.cost) {
        Object.assign(s, { foto: abans.foto, caixa, mogut: [0, 0] })
        trobat = nou
      }
    }
    s.mogut = trobat.cost > PERDUT ? [s.mogut[0] + passa[0], s.mogut[1] + passa[1]] : trobat.mogut // si no es troba, va amb tota la imatge
  }

  /** On és ara, de 0 a 1. undefined si no se segueix. */
  on(clau: Clau): Quadre | undefined {
    const s = this.seguits.get(clau)
    if (!s) return
    const [x1, y1, x2, y2] = desplaca(s.caixa, s.mogut), { ample, alt } = this.cua.at(-1)!.foto
    return [x1 / ample, y1 / alt, x2 / ample, y2 / alt]
  }

  /** Oblida la resta. */
  queda(claus: ReadonlySet<Clau>) { for (const clau of this.seguits.keys()) if (!claus.has(clau)) this.seguits.delete(clau) }
  buida() { this.cua = []; this.seguits.clear() }
}

/** Si el mig de la caixa encara surt a la imatge. */
export const hiEs = ([x1, y1, x2, y2]: Quadre) => x1 + x2 > 0 && x1 + x2 < 2 && y1 + y2 > 0 && y1 + y2 < 2
