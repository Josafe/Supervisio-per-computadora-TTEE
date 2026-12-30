// Del mapa del Delta (RF-50): passar de graus a unitats del dibuix i a l'inrevés.
import type { PuntMapa } from './api.ts'
import delta from './delta.json' with { type: 'json' }

export { delta }
export type Lloc2D = { x: number; y: number }
/** El radi del cercle d'una zona, en unitats del dibuix: hi cap tot el quadre de fauna/mapa.py, sigui on sigui. */
export const RADI_ZONA = 75

export const aDibuix = ({ lat, lon }: Pick<PuntMapa, 'lat' | 'lon'>): Lloc2D => ({
  x: ((lon - delta.oest) / (delta.est - delta.oest)) * delta.ample,
  y: ((delta.nord - lat) / (delta.nord - delta.sud)) * delta.alt,
})

export const aGraus = ({ x, y }: Lloc2D): Pick<PuntMapa, 'lat' | 'lon'> => ({
  lat: delta.nord - (y / delta.alt) * (delta.nord - delta.sud),
  lon: delta.oest + (x / delta.ample) * (delta.est - delta.oest),
})

export const dinsDelMapa = ({ x, y }: Lloc2D): Lloc2D => ({ x: Math.min(delta.ample, Math.max(0, x)), y: Math.min(delta.alt, Math.max(0, y)) })

const PAS = 10
const FLETXES: Record<string, [number, number]> = { ArrowLeft: [-PAS, 0], ArrowRight: [PAS, 0], ArrowUp: [0, -PAS], ArrowDown: [0, PAS] }
/** On va el punt en prémer una fletxa, o null si la tecla no és cap fletxa. */
export const mou = (p: Lloc2D, tecla: string): Lloc2D | null => {
  const cap = FLETXES[tecla]
  return cap ? dinsDelMapa({ x: p.x + cap[0], y: p.y + cap[1] }) : null
}
