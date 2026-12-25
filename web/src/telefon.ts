// Apuntar aquest aparell als avisos del navegador (RF-27).
import { demana } from './api.ts'

export interface Telefon { id: number; nom: string; adreca: string; creat: string; avisat: string | null; error: string | null }
export interface Telefons { clau: string; telefons: Telefon[] }

/** Per què aquest navegador no pot rebre avisos, o null si pot. */
export function perQueNo(agent = navigator.userAgent): string | null {
  if (!isSecureContext) return "Cal entrar per l'adreça que comença per https://."
  if ('serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window) return null
  return /iPhone|iPad/.test(agent)
    ? "A l'iPhone cal afegir abans l'aplicació a la pantalla d'inici: Compartir, «Afegeix a la pantalla d'inici». Després obre-la des d'allà."
    : 'Aquest navegador no en pot rebre. Prova-ho amb Chrome, Edge o Firefox.'
}

/** «Chrome a Android», per reconèixer l'aparell a la llista. */
export function nomAparell(agent: string): string {
  const te = (llista: [RegExp, string][]) => llista.find(([r]) => r.test(agent))?.[1]
  const navegador = te([[/Edg/, 'Edge'], [/SamsungBrowser/, 'Samsung Internet'], [/Firefox|FxiOS/, 'Firefox'], [/Chrome|CriOS/, 'Chrome'], [/Safari/, 'Safari']])
  const sistema = te([[/iPhone/, 'iPhone'], [/iPad/, 'iPad'], [/Android/, 'Android'], [/Windows/, 'Windows'], [/Mac OS/, 'Mac'], [/Linux/, 'Linux']])
  return [navegador ?? 'Navegador', sistema && `a ${sistema}`].filter(Boolean).join(' ')
}

export const deText = (text: string) =>
  Uint8Array.from(atob(text.replaceAll('-', '+').replaceAll('_', '/')), (c) => c.charCodeAt(0))

/** L'apunt que ja té aquest navegador, si en té. */
export async function apuntActual(): Promise<PushSubscription | null> {
  if (perQueNo()) return null
  return (await (await navigator.serviceWorker.getRegistration('/'))?.pushManager.getSubscription()) ?? null
}

/** S'ha de cridar des d'un clic: el navegador demana permís. */
export async function apunta(clau: string): Promise<PushSubscription> {
  if (await Notification.requestPermission() !== 'granted') {
    throw new Error("El navegador no té permís per ensenyar avisos. Dona-l'hi a la configuració d'aquest lloc web")
  }
  await navigator.serviceWorker.register('/avisos.js')
  const { pushManager } = await navigator.serviceWorker.ready
  await (await pushManager.getSubscription())?.unsubscribe() // una d'antiga pot ser d'una altra clau
  const apunt = await pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: deText(clau) })
  const { keys } = apunt.toJSON()
  try {
    await demana('/telefons', { metode: 'POST', dades: { adreca: apunt.endpoint, p256dh: keys!.p256dh, auth: keys!.auth, nom: nomAparell(navigator.userAgent) } })
  } catch (e) {
    await apunt.unsubscribe()
    throw e
  }
  return apunt
}

/** En sortir del compte: aquest aparell ja no ha de rebre res. */
export async function desapuntaAquest(): Promise<void> {
  const apunt = await apuntActual()
  if (!apunt) return
  const { telefons } = await demana<Telefons>('/telefons')
  const meu = telefons.find((t) => t.adreca === apunt.endpoint)
  if (meu) await demana(`/telefons/${meu.id}`, { metode: 'DELETE' })
  await apunt.unsubscribe()
}
