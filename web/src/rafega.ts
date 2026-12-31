// Una foto sense sortir de la prova en viu (RF-53). És una ràfega: si l'animal es mou, alguna de les imatges surt més quieta que les altres.
import { grisos } from './torns.ts'
import type { Quadre } from './zoom.ts'

export const IMATGES = 5
const CADA = 50 // mil·lisegons entre dues imatges, si la càmera les dona
const ENCALLAT = 500 // mil·lisegons: si el vídeo no avança, es queda amb les que té
const GRAN = 1920 // el que accepta el servidor
const MIG: Quadre = [0.25, 0.25, 0.75, 0.75]
const TROS = 640 // píxels de costat que es miren, com a molt, per saber si és nítida

/** Quant de detall fi hi ha. Només serveix per comparar imatges del mateix lloc: una de moguda en té menys. */
export function nitidesa(punts: ArrayLike<number>, ample: number, alt: number): number {
  let suma = 0
  for (let y = 1; y < alt - 1; y++) for (let x = 1; x < ample - 1; x++) {
    const i = y * ample + x
    suma += (4 * punts[i]! - punts[i - 1]! - punts[i + 1]! - punts[i - ample]! - punts[i + ample]!) ** 2
  }
  return suma / Math.max(1, (ample - 2) * (alt - 2))
}

/** On es mira si és nítida: a l'animal més gran que es veu, amb marge perquè es mou. Si no se'n veu cap, al mig. */
export function onMira(caixes: Quadre[]): Quadre {
  const mida = ([x1, y1, x2, y2]: Quadre) => (x2 - x1) * (y2 - y1)
  const gran = caixes.reduce<Quadre | null>((a, b) => (a && mida(a) >= mida(b) ? a : b), null)
  if (!gran) return MIG
  const [x1, y1, x2, y2] = gran, mx = (x2 - x1) / 2, my = (y2 - y1) / 2
  const tros: Quadre = [Math.max(0, x1 - mx), Math.max(0, y1 - my), Math.min(1, x2 + mx), Math.min(1, y2 + my)]
  return tros[2] > tros[0] && tros[3] > tros[1] ? tros : MIG
}

/** La més nítida. Si empaten, la primera: és la del moment que s'ha tocat el botó. */
export const laMillor = (nitideses: number[]) => nitideses.indexOf(Math.max(...nitideses))

function mesura(llenc: HTMLCanvasElement, [x1, y1, x2, y2]: Quadre): number {
  const ample = Math.max(3, Math.min(TROS, Math.round((x2 - x1) * llenc.width))), alt = Math.max(3, Math.min(TROS, Math.round((y2 - y1) * llenc.height)))
  // Sense encongir-lo, que amagaria si és mogut: d'un tros massa gran, només el mig.
  const x = Math.round((x1 + x2) / 2 * llenc.width - ample / 2), y = Math.round((y1 + y2) / 2 * llenc.height - alt / 2)
  const tros = document.createElement('canvas')
  tros.width = ample
  tros.height = alt
  const pinzell = tros.getContext('2d', { willReadFrequently: true })!
  pinzell.drawImage(llenc, x, y, ample, alt, 0, 0, ample, alt)
  return nitidesa(grisos(pinzell.getImageData(0, 0, ample, alt).data), ample, alt)
}

/** La imatge següent de la càmera, o false si el vídeo no avança. */
const seguent = (video: HTMLVideoElement) => Promise.race([
  new Promise<boolean>((r) => { if ('requestVideoFrameCallback' in video) video.requestVideoFrameCallback(() => r(true)); else requestAnimationFrame(() => r(true)) }),
  new Promise<boolean>((r) => setTimeout(() => r(false), ENCALLAT)),
])

/** Les imatges, per ordre, i quina és la més nítida. La primera és la que es veia en tocar el botó. */
export async function fesRafega(video: HTMLVideoElement, retallat: number, on: Quadre): Promise<{ fotos: File[]; millor: number }> {
  const ample = video.videoWidth / retallat, alt = video.videoHeight / retallat, escala = Math.min(1, GRAN / Math.max(ample, alt)), llencos: HTMLCanvasElement[] = []
  for (let ultima = -Infinity; llencos.length < IMATGES;) {
    if (performance.now() - ultima >= CADA) {
      ultima = performance.now()
      const llenc = document.createElement('canvas'), pinzell = llenc.getContext('2d')!
      llenc.width = Math.round(ample * escala)
      llenc.height = Math.round(alt * escala)
      pinzell.imageSmoothingQuality = 'high'
      pinzell.drawImage(video, (video.videoWidth - ample) / 2, (video.videoHeight - alt) / 2, ample, alt, 0, 0, llenc.width, llenc.height)
      llencos.push(llenc)
    }
    if (llencos.length < IMATGES && !await seguent(video)) break
  }
  const millor = laMillor(llencos.map((l) => mesura(l, on))), nom = `foto-${new Date().toLocaleString('sv').replace(/\D/g, '-')}`
  const fotos = await Promise.all(llencos.map(async (l, i) => {
    const imatge = await new Promise<Blob | null>((r) => l.toBlob(r, 'image/jpeg', 0.9))
    if (!imatge) throw new Error("No s'ha pogut fer la foto")
    return new File([imatge], `${nom}-${i + 1}.jpg`, { type: 'image/jpeg' })
  }))
  return { fotos, millor }
}
