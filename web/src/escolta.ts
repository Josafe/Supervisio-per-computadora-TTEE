// Escoltar amb el micròfon d'aquest aparell i anar sumant el que se sent (RF-48).

const TROS = 3, GUARDA = 12 // segons: el que mira el model de cop i el que es recorda del micròfon
export const COMENCA = 3, SEGUEIX = 5, MAXIM = 8 // segons de so que es demanen el primer cop, després, i com a molt
const RITME = 32_000 // mostres per segon, les del model. Si el navegador no hi pot, n'envia més i les canvia el servidor

/** Què se sent en cada 3 segons, començant cada segon. */
export interface RespostaSo { trossos: [string, number][][]; vigilades: string[] }

/** Un WAV d'un canal i 16 bits. */
export function wav(so: Float32Array, ritme: number): Blob {
  const v = new DataView(new ArrayBuffer(44 + 2 * so.length)), text = (on: number, t: string) => { for (let i = 0; i < t.length; i++) v.setUint8(on + i, t.charCodeAt(i)) }
  text(0, 'RIFF'); v.setUint32(4, 36 + 2 * so.length, true); text(8, 'WAVEfmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true)
  v.setUint32(24, ritme, true); v.setUint32(28, 2 * ritme, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); text(36, 'data'); v.setUint32(40, 2 * so.length, true)
  for (let i = 0; i < so.length; i++) v.setInt16(44 + 2 * i, Math.max(-1, Math.min(1, so[i]!)) * 32767, true)
  return new Blob([v.buffer], { type: 'audio/wav' })
}

/** El que ha arribat del micròfon, i quin tros toca enviar: que cap segon no es quedi sense escoltar, i que cap no s'escolti dos cops. */
export class Cinta {
  private blocs: Float32Array[] = []
  private inici = 0 // mostres que ja s'han oblidat
  private total = 0
  private seguent = 0
  private readonly ritme: number
  private demana = COMENCA
  constructor(ritme: number) { this.ritme = ritme }

  entra(bloc: Float32Array) {
    this.blocs.push(bloc)
    this.total += bloc.length
    while (this.total - this.inici - this.blocs[0]!.length >= GUARDA * this.ritme) this.inici += this.blocs.shift()!.length
  }

  /** null si encara no n'hi ha prou. Si s'ha fet tard, se salta el més vell: val més saber què canta ara. */
  talla(): Float32Array | null {
    const hiHa = Math.floor((this.total - this.seguent) / this.ritme)
    if (hiHa < this.demana) return null
    if (hiHa > MAXIM) this.seguent = this.total - MAXIM * this.ritme
    const segons = Math.min(hiHa, MAXIM), des = this.seguent - this.inici, tros = new Float32Array(segons * this.ritme)
    let on = 0
    for (const bloc of this.blocs) {
      if (on + bloc.length > des && on < des + tros.length) tros.set(bloc.subarray(Math.max(0, des - on), des + tros.length - on), Math.max(0, on - des))
      on += bloc.length
    }
    this.seguent += (segons - TROS + 1) * this.ritme
    this.demana = SEGUEIX
    return tros
  }

  /** La pantalla ha estat amagada: el d'abans ja no interessa. */
  salta() { this.seguent = this.total; this.demana = COMENCA }
}

export const CLARA = 0.5, FLUIXA = 0.25, COPS = 2, DINS = 15_000, OBLIDA = 120_000 // aquests dos, en mil·lisegons
export interface Sentit { especie: string; seguretat: number; clara: boolean; ultim: number }

/**
 * Amb soroll, un animal que en tres segons no se sent prou clar es pot dir igualment si se sent en dos trossos (docs/resultats.md, 44).
 * Es queda a la llista dos minuts: les aus callen entre un cant i l'altre.
 */
export class Sentits {
  private notes = new Map<string, [quan: number, nota: number][]>()
  private dits = new Map<string, Sentit>()

  mira(trossos: RespostaSo['trossos'], ara: number): Sentit[] {
    trossos.forEach((tros, i) => { for (const [especie, nota] of tros) if (nota >= FLUIXA) this.notes.set(especie, [...this.notes.get(especie) ?? [], [ara - 1000 * (trossos.length - 1 - i), nota]]) })
    for (const [especie, totes] of this.notes) {
      const seves = totes.filter(([quan]) => ara - quan <= DINS)
      if (!seves.length) { this.notes.delete(especie); continue }
      this.notes.set(especie, seves)
      const seguretat = Math.max(...seves.map(([, nota]) => nota)), clara = seguretat >= CLARA
      if (clara || seves.length >= COPS) this.dits.set(especie, { especie, seguretat, clara, ultim: seves.at(-1)![0] })
    }
    for (const [especie, { ultim }] of this.dits) if (ara - ultim > OBLIDA) this.dits.delete(especie)
    return [...this.dits.values()].sort((a, b) => b.ultim - a.ultim || b.seguretat - a.seguretat)
  }
}

export interface Volum { fort: number; avis: '' | 'mut' | 'saturat' }
const MUT = 1e-4, RETALLAT = 0.99, MASSA = 0.002 // quina part de les mostres pot arribar al màxim

/** Com de fort arriba el so, de 0 a 1 per dibuixar-ho, i si hi ha res que no deixi escoltar. */
export class Mesurador {
  private blocs: [quantes: number, maxim: number, retallades: number][] = []
  private readonly quants: number
  constructor(ritme: number, bloc = 4096) { this.quants = Math.ceil(TROS * ritme / bloc) }

  mira(so: Float32Array): Volum {
    let suma = 0, maxim = 0, retallades = 0
    for (const x of so) { const fort = Math.abs(x); suma += x * x; if (fort > maxim) maxim = fort; if (fort >= RETALLAT) retallades++ }
    this.blocs = [...this.blocs, [so.length, maxim, retallades] as [number, number, number]].slice(-this.quants)
    const ple = this.blocs.length === this.quants, db = 10 * Math.log10(suma / so.length + 1e-12)
    const mut = ple && this.blocs.every(([, m]) => m < MUT), saturat = this.blocs.reduce((s, b) => s + b[2], 0) > MASSA * this.blocs.reduce((s, b) => s + b[0], 0)
    return { fort: Math.max(0, Math.min(1, (db + 70) / 60)), avis: mut ? 'mut' : saturat ? 'saturat' : '' }
  }
}

/**
 * Obre el micròfon sense que el navegador toqui el so. La seva cancel·lació de soroll està feta per a veus de persones, i esborra part dels cants
 * (docs/resultats.md, 44).
 */
export async function obreOrella(rep: (so: Float32Array) => void, plega: () => void): Promise<{ ritme: number; engega: () => void; tanca: () => void }> {
  const flux = await navigator.mediaDevices.getUserMedia({ audio: { noiseSuppression: false, echoCancellation: false, autoGainControl: false, channelCount: 1 }, video: false })
  const pistes = flux.getTracks()
  let context: AudioContext | null = null
  const tanca = () => { for (const p of pistes) { p.onended = null; p.stop() } void context?.close().catch(() => {}) }
  try {
    let font: MediaStreamAudioSourceNode
    try {
      context = new AudioContext({ sampleRate: RITME })
      font = context.createMediaStreamSource(flux)
    } catch { // el Firefox només escolta al ritme del micròfon
      void context?.close()
      context = new AudioContext()
      font = context.createMediaStreamSource(flux)
    }
    await context.audioWorklet.addModule('/orella.js')
    const orella = new AudioWorkletNode(context, 'orella', { numberOfOutputs: 0, channelCount: 1, channelCountMode: 'explicit' }), seu = context
    orella.port.onmessage = ({ data }: MessageEvent<Float32Array>) => rep(data)
    font.connect(orella)
    for (const p of pistes) p.onended = plega
    const engega = () => { if (seu.state !== 'running') void seu.resume().catch(() => {}) }
    engega()
    return { ritme: context.sampleRate, engega, tanca }
  } catch (e) {
    tanca()
    throw e
  }
}
