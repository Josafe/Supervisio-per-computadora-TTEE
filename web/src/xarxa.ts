// La prova en viu fora de casa, amb dades mòbils i poca cobertura (RF-52).

export const CADA = 1000 // mil·lisegons entre dues imatges, amb l'estalvi
const QUALITAT = 0.8 // amb menys, els ocells petits perden el nom (docs/resultats.md, 52)
const PRIMER = 150_000, NORMAL = 20_000 // mil·lisegons: el primer cop es carreguen els models
export const LENTA = 2000 // mil·lisegons de viatge a partir dels quals es diu que la xarxa va lenta

/**
 * Quant s'espera una resposta. Amb mala cobertura, una petició es pot quedar penjada molts minuts i no se'n fa cap més. Però si es talla
 * massa d'hora mentre es carreguen els models, no arribaria mai: cada cop que falla, s'espera el doble.
 */
export class Paciencia {
  caduca = PRIMER
  be() { this.caduca = NORMAL }
  malament() { this.caduca = this.caduca === PRIMER ? NORMAL : Math.min(PRIMER, 2 * this.caduca) }
}

type Llenc = Pick<HTMLCanvasElement, 'toBlob'>
const enBlob = (llenc: Llenc, tipus: string, qualitat: number) => new Promise<Blob | null>((r) => llenc.toBlob(r, tipus, qualitat))

/** La imatge que s'envia. Amb l'estalvi, en WebP: pesa menys i es reconeix igual de bé. L'iPhone no en sap fer, i en dona una PNG, que pesaria molt més. */
export async function comprimeix(llenc: Llenc, estalvia: boolean, qualitat = QUALITAT): Promise<Blob> {
  const webp = estalvia ? await enBlob(llenc, 'image/webp', QUALITAT) : null
  const imatge = webp?.type === 'image/webp' ? webp : await enBlob(llenc, 'image/jpeg', qualitat)
  if (!imatge) throw new Error("No s'ha pogut preparar la imatge")
  return imatge
}

const MB = new Intl.NumberFormat('ca', { maximumFractionDigits: 1 })
export const enMB = (bytes: number) => `${MB.format(bytes / 1e6)} MB`
