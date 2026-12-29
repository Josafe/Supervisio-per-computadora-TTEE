/** Obrir la càmera de l'aparell amb tot el que dona (RF-46). */

/** El navegador agafa el que s'hi acosti més. 4K: retallant el mig, encara queda detall. */
const GRAN = { width: { ideal: 3840 }, height: { ideal: 2160 } }, NORMAL = { width: { ideal: 1920 }, height: { ideal: 1080 } }
const FLUID = { frameRate: { ideal: 30 } }, ZOOM: object = { zoom: true } // el TypeScript encara no el coneix

export interface Objectiu { id: string; nom: string }

/** objectiu: el que s'ha triat d'una llista. Si no, la càmera de davant o la de darrere. */
export function obre(davant: boolean, objectiu?: string): Promise<MediaStream> {
  const quina = objectiu ? { deviceId: { exact: objectiu } } : { facingMode: davant ? 'user' : 'environment' }
  // Sense demanar el zoom aquí, el Chrome fa veure que l'objectiu no es pot moure (especificació de Media Capture and Streams Image Capture).
  return navigator.mediaDevices.getUserMedia({ audio: false, video: { ...quina, ...GRAN, ...FLUID, ...ZOOM } })
}

/** Si l'aparell no pot amb tants píxels, val més menys detall que una imatge a batzegades. */
export const menysPixels = (pista: MediaStreamTrack) => pista.applyConstraints({ ...NORMAL, ...FLUID })

/** Els objectius de darrere, si el navegador en deixa triar. L'Android en diu «camera2 0, facing back». */
export function deDarrere(aparells: Pick<MediaDeviceInfo, 'kind' | 'label' | 'deviceId'>[]): Objectiu[] {
  const seus = aparells.filter((a) => a.kind === 'videoinput' && /back|rear|environment|darrere|posterior|trasera/i.test(a.label))
  return seus.length > 1 ? seus.map((a, i) => ({ id: a.deviceId, nom: /^camera\d* \d+,/i.test(a.label) ? `Objectiu ${i + 1}` : a.label })) : []
}
