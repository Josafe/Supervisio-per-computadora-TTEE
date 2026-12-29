import { useEffect, useLayoutEffect, useRef, type RefObject } from 'react'
import type { Vist } from '../api.ts'
import { GRUPS, type Grup } from '../grups.ts'
import { hiEs, type Rastre } from '../rastre.ts'
import { acosta, type Quadre } from '../zoom.ts'
import type { Presa } from './AfegeixPropi.tsx'

/** Una cosa vista i la imatge on es va trobar: el seu tros és el d'aquella imatge, i «caixa», on era quan va arribar la resposta. */
export interface VistAqui extends Vist { presa: Presa }

export const avisa = (o: Vist) => (o.regla ? o.regla.grup === 'avis' : o.vigilada && o.seguretat! >= 0.7)

function posa(e: HTMLElement, [x1, y1, x2, y2]: Quadre) {
  const p = (n: number) => `${(100 * n).toFixed(2)}%`
  Object.assign(e.style, { left: p(x1), top: p(y1), width: p(x2 - x1), height: p(y2 - y1), visibility: hiEs([x1, y1, x2, y2]) ? '' : 'hidden' })
  e.toggleAttribute('data-dalt', y1 <= 0.06) // el nom, a dins: a sobre no hi cap
}

/** Els requadres sobre la imatge. Amb rastre es mouen a cada imatge de la càmera, sense tornar a dibuixar tota la pantalla. */
export function Requadres<V extends Vist>({ vistos, nom, grup, segueix }: {
  vistos: V[]; nom: (o: V) => string; grup: (o: V) => Grup; segueix?: { rastre: RefObject<Rastre<Presa>>; zoom: RefObject<number>; clau: (o: V) => Presa }
}) {
  const caixes = useRef<HTMLDivElement>(null)
  const mou = () => vistos.forEach((o, i) => {
    const e = caixes.current?.children[i] as HTMLElement | undefined, r = segueix?.rastre.current, ara = r && r.on(segueix.clau(o))
    if (e) posa(e, ara ? acosta(ara, segueix.zoom.current / r.zoom) : o.caixa)
  })
  const ultim = useRef(mou)
  useLayoutEffect(() => { ultim.current = mou; mou() })
  useEffect(() => {
    if (!segueix) return
    let id = requestAnimationFrame(function pinta() { ultim.current(); id = requestAnimationFrame(pinta) })
    return () => cancelAnimationFrame(id)
  }, [!segueix])
  return <div ref={caixes} aria-hidden className="pointer-events-none absolute inset-0">{vistos.map((o, i) => <Caixa key={i} vist={o} nom={nom(o)} grup={grup(o)} />)}</div>
}

/** El color diu de quin grup és. Si avisaria, la vora és doble; si les regles no el compten, discontínua. */
function Caixa({ vist, nom, grup }: { vist: Vist; nom: string; grup: Grup }) {
  const [, color, lletra] = GRUPS[grup]
  const vora = avisa(vist) ? 'border-[6px] border-double' : vist.regla?.grup === 'descartat' ? 'border-2 border-dashed' : 'border-3'
  return (
    <div aria-hidden className={`group absolute rounded ${vora}`} style={{ borderColor: color, boxShadow: '0 0 0 1px rgb(0 0 0 / .5)' }}>
      <span className="absolute -top-6 left-0 max-w-60 truncate rounded px-1.5 py-0.5 text-[13px] font-semibold group-data-dalt:top-0" style={{ background: color, color: lletra }}>{nom}</span>
    </div>
  )
}
