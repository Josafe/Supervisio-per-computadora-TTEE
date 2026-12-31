/** El zoom de la prova en viu (RF-41): primer el de l'objectiu, si el navegador el deixa moure, i la resta retallant el mig de la imatge. */
export type Quadre = [number, number, number, number]
type Pista = Pick<MediaStreamTrack, 'applyConstraints'> & Partial<Pick<MediaStreamTrack, 'getCapabilities' | 'getSettings'>>

export const RETALL = 4 // d'una imatge de 1.920 píxels en queden 480: més enllà ja no hi ha detall
const DETALL = 480 // píxels d'ample que han de quedar: d'una imatge 4K, retallant s'arriba a 8
export const TOTAL = 20 // fins on s'arriba retallant, si l'objectiu sol no hi arriba
const SALTS = [1, 2, 5, 10, 20] // com els botons d'una aplicació de càmera

export class Lent {
  /** Fins on arriba l'objectiu, amb 1 com a mida d'entrada. Si no se'n pot moure, 1. */
  optic = 1
  /** On és ara l'objectiu. */
  posada = 1
  readonly teLlum: boolean
  /** Quant es pot retallar: depèn dels píxels que doni la càmera. */
  retalla = RETALL
  private llum = false
  private base = 1
  private volguda = 1
  private movent: Promise<void> | null = null
  private pista: Pista
  private onCanvi: () => void

  constructor(pista: Pista, onCanvi: () => void = () => {}) {
    this.pista = pista
    this.onCanvi = onCanvi
    const pot = (pista.getCapabilities?.() ?? {}) as { zoom?: { min?: number; max?: number }; torch?: boolean }
    this.teLlum = 'torch' in pot
    const max = pot.zoom?.max ?? 0
    // Hi ha aparells que compten d'1 a 8 i d'altres de 100 a 800: l'1 és on és en obrir-la.
    const ara = (pista.getSettings?.() as { zoom?: number } | undefined)?.zoom ?? Math.max(1, pot.zoom?.min ?? 1)
    if (ara > 0 && max > ara) { this.base = ara; this.optic = max / ara }
  }

  /** Quan se sap de quina mida és la imatge. */
  fa(ample: number, alt: number) { this.retalla = Math.max(RETALL, Math.max(ample, alt) / DETALL) }

  get maxim() { return Math.max(this.optic, Math.min(this.optic * this.retalla, TOTAL)) }

  /** Mou l'objectiu fins on pugui. Amb els dits arriben moltes mides seguides: només es fa l'última. */
  mou(zoom: number): Promise<void> {
    this.volguda = Math.min(zoom, this.optic)
    return (this.movent ??= this.vesHi().finally(() => { this.movent = null }))
  }

  private async vesHi() {
    while (this.volguda !== this.posada) {
      const cap = this.volguda
      try {
        await this.aplica(cap, this.llum)
        this.posada = cap
      } catch { this.optic = this.volguda = this.posada } // no es deixa: la resta, retallant
      this.onCanvi()
    }
  }

  /** La càmera s'ha tornat a posar en marxa, i pot haver oblidat on era. */
  torna() { return this.optic > 1 ? this.aplica(this.posada, this.llum) : Promise.resolve() }

  async encen(llum: boolean) {
    await this.aplica(this.posada, llum)
    this.llum = llum
  }

  /** Sempre tot junt: el que no es torna a demanar es pot perdre, i el zoom apagaria el llum. */
  private aplica(zoom: number, llum: boolean) {
    const vol = { ...(this.optic > 1 && { zoom: this.base * zoom }), ...(this.teLlum && { torch: llum }) }
    return this.pista.applyConstraints({ advanced: [vol as MediaTrackConstraintSet] })
  }
}

/** Els salts de zoom que s'ofereixen. Si el màxim queda lluny de l'últim, també hi és. */
export function fites(maxim: number): number[] {
  const dins = SALTS.filter((s) => s <= maxim), ultim = dins.at(-1) ?? 1
  return maxim / ultim >= 1.5 ? [...dins, Math.floor(maxim * 10) / 10] : dins
}

export const limita = (zoom: number, maxim: number) => (zoom < 1.05 ? 1 : Math.min(zoom, maxim))
/** Quant s'ha de retallar perquè, amb l'objectiu on és ara, es vegi el zoom que es vol. */
export const retall = (zoom: number, posada: number) => Math.max(1, zoom / posada)
/** Una caixa trobada amb un zoom, on cau quan el zoom és `cops` més gran: s'eixampla des del mig. */
export const acosta = (caixa: Quadre, cops: number) => caixa.map((n) => 0.5 + (n - 0.5) * cops) as Quadre
