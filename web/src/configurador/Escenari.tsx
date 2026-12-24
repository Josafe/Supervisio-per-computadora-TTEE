import { useState, type KeyboardEvent, type MouseEvent, type PointerEvent } from 'react'
import type { ObjecteProvat, Punt, Tipus } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { Icona, type NomIcona } from '../icones.tsx'
import { NOMS_TIPUS } from '../text.ts'
import { Boto } from '../ui.tsx'
import { afegeixZona, mouPunt, punt, type Edicio } from './model.ts'
import { COLOR, DibuixZones } from './Zones.tsx'

export type Eina = 'mou' | 'zona' | 'linia'
const EINES: [Eina, string, NomIcona][] = [['mou', 'Mou', 'mou'], ['zona', 'Zona', 'zona'], ['linia', 'Línia', 'linia']]
const FLETXES: Record<string, Punt> = { ArrowLeft: [-0.01, 0], ArrowRight: [0.01, 0], ArrowUp: [0, -0.01], ArrowDown: [0, 0.01] }
const SEGUR = 0.4 // un descartat amb menys seguretat que això només es veu si abans comptava

interface Props {
  foto: string
  mida: [number, number]
  edicio: Edicio
  canvia: (fes: (e: Edicio) => Edicio) => void
  tipus: Tipus
  triada: string | null
  tria: (id: string | null) => void
  objectes: ObjecteProvat[] | null
}

/** La imatge de la càmera, amb les zones que es dibuixen a sobre i el que es troba amb les regles d'ara. */
export function Escenari({ foto, mida, edicio, canvia, tipus, triada, tria, objectes }: Props) {
  const { nom } = useCataleg()
  const [eina, setEina] = useState<Eina>('mou')
  const [punts, setPunts] = useState<Punt[]>([])
  const [descartats, setDescartats] = useState(true)
  const us = edicio.regles[tipus]?.us ?? {}, zona = edicio.zones.find((z) => z.id === triada)

  const posaEina = (nova: Eina) => { setEina(nova); setPunts([]); if (nova !== 'mou') tria(null) }
  const fesZona = (llista: Punt[]) => {
    const nova = afegeixZona(edicio, tipus, llista)
    canvia(() => nova.edicio)
    posaEina('mou')
    tria(nova.id)
  }
  const clica = (e: MouseEvent<HTMLDivElement>) => {
    if (eina === 'mou') return
    const caixa = e.currentTarget.getBoundingClientRect()
    const nou = punt((e.clientX - caixa.left) / caixa.width, (e.clientY - caixa.top) / caixa.height)
    if (eina === 'linia' && punts[0]) {
      const linia = [...punts[0], ...nou]
      canvia((x) => ({ ...x, linia }))
      posaEina('mou')
    } else setPunts([...punts, nou])
  }
  const arrossega = (id: string, k: number) => (e: PointerEvent<HTMLButtonElement>) => {
    if (!e.currentTarget.hasPointerCapture(e.pointerId)) return
    const caixa = e.currentTarget.parentElement!.getBoundingClientRect()
    canvia((x) => mouPunt(x, id, k, punt((e.clientX - caixa.left) / caixa.width, (e.clientY - caixa.top) / caixa.height)))
  }
  const tecla = (id: string, k: number, p: Punt, quants: number) => (e: KeyboardEvent) => {
    const pas = FLETXES[e.key]
    if (pas) canvia((x) => mouPunt(x, id, k, punt(p[0] + pas[0], p[1] + pas[1])))
    else if ((e.key === 'Delete' || e.key === 'Backspace') && quants > 3) canvia((x) => ({ ...x, zones: x.zones.map((z) => (z.id === id ? { ...z, punts: z.punts.filter((_, i) => i !== k) } : z)) }))
    else return
    e.preventDefault()
  }

  const compta = (o: ObjecteProvat, quan: 'abans' | 'ara') => o[quan].grup !== 'descartat'
  const seus = objectes?.filter((o) => o.tipus === tipus) ?? []
  const abans = seus.filter((o) => compta(o, 'abans')).length, ara = seus.filter((o) => compta(o, 'ara')).length
  const motius = new Map<string, number>()
  for (const o of seus) if (compta(o, 'abans') && !compta(o, 'ara')) motius.set(o.ara.motiu ?? '', (motius.get(o.ara.motiu ?? '') ?? 0) + 1)
  const avisen = seus.filter((o) => o.ara.grup === 'avis').length
  const resum = motius.size ? [...motius].map(([m, n]) => `${n} ${m}`).join(' · ')
    : ara > abans ? `${ara - abans} de més: mira si són repetits o falsos` : 'En aquesta foto no canvia res'
  const visibles = objectes?.filter((o) => compta(o, 'ara') || (descartats && o.tipus === tipus && (compta(o, 'abans') || o.confianca >= SEGUR))) ?? []
  const ajuda = eina === 'linia' ? (punts.length ? "Toca on s'acaba la línia" : 'Toca on comença la línia. Compta el que la creua, només als vídeos')
    : punts.length < 3 ? 'Toca la imatge per posar els punts de la zona' : 'Afegeix més punts o tanca la zona'

  return (
    <div className="overflow-hidden rounded-xl bg-tinta" onKeyDown={(e) => { if (e.key === 'Escape' && eina !== 'mou') posaEina('mou') }}>
      <div className="flex flex-wrap items-center gap-1 p-2">
        {EINES.map(([clau, text, icona]) => (
          <button key={clau} type="button" aria-pressed={eina === clau} onClick={() => posaEina(clau)}
            className={`inline-flex min-h-10 items-center gap-1.5 rounded-[7px] px-3 text-sm font-semibold ${eina === clau ? 'bg-white text-tinta' : 'text-[#dce5eb] hover:bg-white/10'}`}>
            <span className="hidden sm:inline"><Icona nom={icona} mida={18} /></span>{text}
          </button>
        ))}
        <label className="ml-auto inline-flex min-h-10 cursor-pointer items-center gap-2 px-2 text-sm text-[#dce5eb]">
          <input type="checkbox" checked={descartats} onChange={(e) => setDescartats(e.target.checked)} className="size-4.5 accent-[#5ca0f5]" />Descartats
        </label>
      </div>
      <div onClick={clica} className={`relative overflow-hidden ${eina === 'mou' ? '' : 'cursor-crosshair'}`} style={{ aspectRatio: `${mida[0]} / ${mida[1]}` }} data-escenari>
        <img src={foto} alt="Imatge de la càmera" draggable={false} className="absolute inset-0 h-full w-full select-none" />
        <DibuixZones linia={edicio.linia} esborrany={punts} zones={edicio.zones.map((z) => ({ ...z, us: us[z.id], triada: z.id === triada }))} />
        {visibles.map((o, k) => {
          const fora = !compta(o, 'ara'), [x1, y1, x2, y2] = o.caixa
          const fons = fora ? 'bg-tinta/80' : o.ara.grup === 'avis' ? 'bg-avis' : o.ara.grup === 'cua' ? 'bg-cua' : 'bg-accent'
          return (
            <div key={k} data-caixa={fora ? 'descartat' : o.ara.grup} style={{ left: `${x1 * 100}%`, top: `${y1 * 100}%`, width: `${(x2 - x1) * 100}%`, height: `${(y2 - y1) * 100}%` }}
              className={`pointer-events-none absolute rounded-[3px] border-2 ${fora ? 'border-dashed border-white/85' : 'border-white shadow-[0_0_0_1.5px_#0B58C2]'}`}>
              <span className={`absolute ${y1 < 0.06 ? 'top-0' : 'bottom-full mb-[3px]'} ${x2 > 0.85 ? '-right-0.5' : '-left-0.5'} rounded px-1.5 text-xs leading-[18px] font-semibold whitespace-nowrap text-white ${fons} ${fora ? '' : 'hidden sm:block'}`}>
                {fora ? o.ara.motiu : o.especie ? nom(o.especie) : NOMS_TIPUS[o.tipus].un}
              </span>
            </div>
          )
        })}
        {edicio.zones.map((z) => (
          <button key={z.id} type="button" disabled={eina !== 'mou'} onClick={() => tria(z.id)}
            className={`absolute mt-1.5 ml-1.5 min-h-6.5 rounded-[5px] px-2 text-[13px] font-semibold text-tinta ${eina === 'mou' ? '' : 'pointer-events-none'}`}
            style={{ left: `${Math.min(...z.punts.map((p) => p[0])) * 100}%`, top: `${Math.min(...z.punts.map((p) => p[1])) * 100}%`, background: COLOR[us[z.id] ?? 'res'] }}>{z.nom || '?'}</button>
        ))}
        {eina === 'mou' && zona?.punts.map((p, k) => (
          <button key={k} type="button" aria-label={`Punt ${k + 1} de ${zona.nom}. Es mou amb les fletxes i s'esborra amb Supr`}
            onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)} onPointerMove={arrossega(zona.id, k)} onKeyDown={tecla(zona.id, k, p, zona.punts.length)}
            style={{ left: `${p[0] * 100}%`, top: `${p[1] * 100}%` }} className="absolute -mt-5 -ml-5 flex size-10 cursor-grab touch-none items-center justify-center rounded-full active:cursor-grabbing">
            <span className="size-3.5 rounded-full bg-white shadow-[0_0_0_3px_#0B58C2]" />
          </button>
        ))}
        {punts.map((p, k) => <span key={k} style={{ left: `${p[0] * 100}%`, top: `${p[1] * 100}%` }} className="pointer-events-none absolute -mt-1.5 -ml-1.5 size-3 rounded-full bg-white shadow-[0_0_0_2px_#0B58C2]" />)}
      </div>
      {eina !== 'mou' && (
        <div className="flex flex-wrap items-center gap-2 bg-accent px-4 py-2 text-white">
          <span role="status" className="flex-[1_1_200px] font-semibold">{ajuda}</span>
          {eina === 'zona' && punts.length === 0 && <Boto estil="fosc" onClick={() => fesZona([[0.25, 0.25], [0.75, 0.25], [0.75, 0.75], [0.25, 0.75]])}>Posa un requadre</Boto>}
          {eina === 'zona' && punts.length > 2 && <Boto onClick={() => fesZona(punts)}>Tanca la zona</Boto>}
          <Boto estil="fosc" onClick={() => posaEina('mou')}>Cancel·la</Boto>
        </div>
      )}
      <div role="status" className="flex flex-wrap items-center gap-x-5.5 gap-y-1.5 px-4.5 py-3.5 text-white">
        {objectes ? <>
          <span className="inline-flex items-baseline gap-1.5 text-[#b8c7d0]">Abans <b className="text-2xl font-semibold">{abans}</b></span>
          <span className="inline-flex items-baseline gap-1.5">Ara <b className="text-2xl font-semibold">{ara}</b> {tipus === 'animal' ? (ara === 1 ? 'animal' : 'animals') : NOMS_TIPUS[tipus][ara === 1 ? 'un' : 'molts'].toLowerCase()}</span>
          <span className="flex-[1_1_200px] text-sm text-[#b8c7d0]">{resum}{avisen > 0 && ` · ${avisen === 1 ? '1 avisaria' : `${avisen} avisarien`}`}</span>
        </> : <span className="text-[#b8c7d0]">Provant les regles…</span>}
      </div>
    </div>
  )
}
