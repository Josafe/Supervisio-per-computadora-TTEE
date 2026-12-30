// Preparar una càmera que recorre el paisatge (RF-51): cap on va en prémer un botó, i què vol dir en paraules.
import type { Camera, CapOn, Moviment, Tros, Vista } from './api.ts'

/** El que se sap abans de llegir cap fitxa: una càmera de 25 augments com la de fauna/recorregut.py. */
export const PER_COMENCAR: Omit<Moviment, 'adreca'> = {
  usuari: '', clau: null, alcada: 10, a_prop: 20, lluny: 300, des: -45, fins: 45, pan: [-180, 180], tilt: [-90, 0], focal: [4.8, 120], camp: 60.5, vetades: [],
}

/** L'adreça que fan servir gairebé totes, a la mateixa màquina que envia el vídeo. */
export function adrecaOnvif(font: string | null): string {
  const lloc = font?.match(/^\w+:\/\/(?:[^/]*@)?(\[[^\]]+\]|[^/:]+)/)?.[1]
  return lloc ? `http://${lloc}/onvif/device_service` : ''
}

export function movimentDe(camera: Pick<Camera, 'font' | 'moviment'>): Moviment {
  if (!camera.moviment) return { ...PER_COMENCAR, adreca: adrecaOnvif(camera.font) }
  const { te_clau: _, ...moviment } = camera.moviment
  return moviment
}

export type Pas = 'esquerra' | 'dreta' | 'amunt' | 'avall' | 'mes' | 'menys'
/** Cap on ha d'anar: mig tros del que es veu, o el doble de zoom. Es queda entre els topalls. */
export function pas({ pan, tilt, focal, tros }: Vista, cap: Pas, { tilt: topalls, focal: [curta, llarga] }: Pick<Moviment, 'tilt' | 'focal'>): CapOn {
  const ample = (tros[2] - tros[0]) / 2, alt = (tros[3] - tros[1]) / 2, entre = (n: number, a: number, b: number) => Math.min(Math.max(a, b), Math.max(Math.min(a, b), n))
  const costat = cap === 'esquerra' ? -ample : cap === 'dreta' ? ample : 0, dalt = cap === 'amunt' ? alt : cap === 'avall' ? -alt : 0
  return { pan: volta(pan + costat), tilt: entre(tilt + dalt, ...topalls), focal: entre(focal * (cap === 'mes' ? 2 : cap === 'menys' ? 0.5 : 1), curta, llarga) }
}

/** De -180 a 180. */
export const volta = (graus: number) => ((((graus + 180) % 360) + 360) % 360) - 180

const u = (n: number) => Math.round(n * 10) / 10
/** Des del costat esquerre del que es veu. L'altre costat es conserva, i sempre queda a la dreta. */
export function comenca(m: Moviment, tros: Tros): Moviment {
  const [esquerra, dreta] = topalls(m)
  const des = u(dreta - esquerra < 360 ? Math.max(esquerra, tros[0]) : volta(tros[0]))
  return { ...m, des, fins: aLaDreta(des, m.fins) }
}
export function acaba(m: Moviment, tros: Tros): Moviment {
  const [esquerra, dreta] = topalls(m)
  return { ...m, fins: aLaDreta(m.des, dreta - esquerra < 360 ? Math.min(dreta, tros[2]) : tros[2]) }
}
const topalls = ({ pan }: Moviment): [number, number] => [Math.min(...pan), Math.max(...pan)]
function aLaDreta(des: number, fins: number): number {
  const lluny = (((fins - des) % 360) + 360) % 360
  return u(des + (lluny || 360))
}

export const veta = (m: Moviment, tros: Tros): Moviment => ({ ...m, vetades: [...m.vetades, tros.map(u) as Tros] })

const text = (n: number) => String(Math.abs(u(n))).replace('.', ',')
export const graus = (n: number) => `${u(n) < 0 ? '−' : ''}${text(n)}°`
export function capOnMira({ pan, tilt, focal }: CapOn, curta: number): string {
  const costat = !u(pan) ? 'Recte' : `${text(pan)}° a ${pan < 0 ? "l'esquerra" : 'la dreta'}`
  const alt = !u(tilt) ? "a l'horitzó" : `${text(tilt)}° per ${tilt < 0 ? 'sota' : 'sobre'} de l'horitzó`
  return `${costat}, ${alt}, zoom ×${text(focal / curta)}`
}

export function minuts(segons: number): string {
  if (segons < 90) return `${segons} segons`
  return `${Math.round(segons / 60)} minuts`
}
