import { useEffect, useRef, useState, type ReactNode, type Ref } from 'react'
import { Icona, type NomIcona } from '../icones.tsx'
import { fites } from '../zoom.ts'

const MIDA = new Intl.NumberFormat('ca', { maximumFractionDigits: 1 })
const ARROSSEGA = 8, DOBLE = 70 // píxels: a partir de quants ja no és un toc, i quants fan el doble de zoom
const RODO = 'flex size-11 flex-none items-center justify-center rounded-full active:scale-95 disabled:opacity-40'

/** Amb els dits, la càmera s'obre a pantalla completa, com la del telèfon. */
export const ambDits = () => matchMedia('(pointer: coarse)').matches

export interface Xip { nom: string; quant: number; avisa: boolean; toca: () => void }

/** La càmera, amb els botons on els té l'aplicació de càmera d'un telèfon (RF-54). És un diàleg perquè, a pantalla completa, la tecla d'enrere en surti. */
export function Visor({ obert, ple, onPle, marc, proporcio, zoom, maxim, onZoom, llum, onLlum, objectiu, onObjectiu, onGira, onAtura, apunt, fent, onFoto, darrera, onDarrera, onTelefon, avis, xips, children }: {
  obert: boolean; ple: boolean; onPle: (ple: boolean) => void; marc: Ref<HTMLDivElement>; proporcio: number; children: ReactNode
  zoom: number; maxim: number; onZoom: (zoom: number) => void; llum: boolean | null; onLlum: () => void
  objectiu: { numero: number; total: number; nom: string } | null; onObjectiu: () => void; onGira: () => void; onAtura: () => void
  apunt: boolean; fent: boolean; onFoto: () => void; darrera: Blob | null; onDarrera: () => void; onTelefon: () => void; avis: string; xips: Xip[]
}) {
  // El navegador diu que s'ha tancat una mica després. Si ja s'ha tornat a obrir, aquell avís no ha de treure la pantalla completa.
  const dialeg = useRef<HTMLDialogElement>(null), elTanquem = useRef(0)
  useEffect(() => {
    const d = dialeg.current!
    if (obert && ple) { if (!d.open) d.showModal() } else if (d.open) { elTanquem.current++; d.close() }
  }, [obert, ple])
  const boto = (nom: string, icona: NomIcona, onClick: () => void, premut?: boolean) => (
    <button type="button" aria-label={nom} title={nom} aria-pressed={premut} onClick={onClick} className={`${RODO} ${premut ? 'bg-white text-tinta' : 'bg-white/15'}`}><Icona nom={icona} mida={22} /></button>)
  const amplada = ple ? `min(100cqw, ${100 * proporcio}cqh)` : `min(100%, ${58 * proporcio}dvh)`
  return (
    <dialog ref={dialeg} aria-label="Càmera" onClose={() => { if (elTanquem.current) elTanquem.current--; else onPle(false) }}
      className={`m-0 flex flex-col overflow-hidden bg-black p-0 text-white ${ple
        ? 'fixed inset-0 h-dvh max-h-none w-full max-w-none touch-none pt-[env(safe-area-inset-top)] pr-[env(safe-area-inset-right)] pb-[env(safe-area-inset-bottom)] pl-[env(safe-area-inset-left)] landscape:flex-row'
        : 'static w-auto max-w-none max-sm:-mx-4 sm:rounded-xl lg:flex-[2]'}`}>
      <div className={`flex flex-none items-center gap-2 p-1.5 ${ple ? 'landscape:flex-col' : ''}`}>
        {boto('Atura la càmera', 'treu', onAtura)}
        {llum !== null && boto(llum ? 'Apaga el llum' : 'Encén el llum', 'llum', onLlum, llum)}
        {objectiu && <button type="button" onClick={onObjectiu} aria-label={`Objectiu ${objectiu.numero} de ${objectiu.total}. Canvia'l`} title={objectiu.nom} className={`${RODO} bg-white/15 text-sm font-semibold tabular-nums`}>{objectiu.numero}/{objectiu.total}</button>}
        <span className="flex-1" />
        {boto(ple ? 'Surt de la pantalla completa' : 'Pantalla completa', ple ? 'redueix' : 'amplia', () => onPle(!ple))}
      </div>
      <div className={`flex min-h-0 min-w-0 items-center justify-center ${ple ? 'flex-1 [container-type:size]' : ''}`}>
        <div ref={marc} className={`relative flex-none overflow-hidden bg-tinta ${ple ? '' : 'touch-pan-y'}`} style={{ aspectRatio: proporcio, width: amplada }}>
          {children}
          {fent && <div aria-hidden className="absolute inset-0 bg-black/60" />}
          {ple && avis && <p role="status" className="absolute inset-x-2 top-2 mx-auto w-fit rounded-xl bg-tinta/85 px-3 py-2 text-sm">{avis}</p>}
          <div className="absolute inset-x-0 bottom-2 flex flex-col items-center gap-1">
            {ple && xips.length > 0 && <ul aria-label="El que es veu" className="flex max-w-full touch-pan-x gap-1.5 overflow-x-auto px-2 [scrollbar-width:none]">{xips.map((x, i) => (
              <li key={i} className="flex-none"><button type="button" onClick={x.toca} className="flex min-h-11 items-center"><span className={`rounded-full px-3 py-1.5 text-sm font-semibold ${x.avisa ? 'bg-avis text-white' : 'bg-white/90 text-tinta'}`}>{x.nom} <span className="font-normal tabular-nums">{x.quant} %</span></span></button></li>))}</ul>}
            {apunt && <Zoom zoom={zoom} maxim={maxim} onZoom={onZoom} />}
          </div>
        </div>
      </div>
      <div className={`grid flex-none grid-cols-5 items-center justify-items-center py-3 ${ple ? 'landscape:flex landscape:flex-col-reverse landscape:justify-evenly landscape:px-3 landscape:py-0' : ''}`}>
        {darrera ? <Darrera foto={darrera} onClick={onDarrera} /> : <span className="size-12" />}
        <span className={ple ? 'landscape:hidden' : ''} />
        <button type="button" aria-label="Fes una foto" title="Fes una foto" disabled={!apunt || fent} onClick={onFoto}
          className="group size-18 rounded-full border-4 border-white p-1 disabled:opacity-40"><span className="block size-full rounded-full bg-white transition-transform group-active:scale-85" /></button>
        <button type="button" aria-label="Fes la foto amb l'aplicació de càmera del telèfon" title="Amb l'aplicació de càmera del telèfon" disabled={fent} onClick={onTelefon} className={`${RODO} size-12 bg-white/15`}><Icona nom="telefon" mida={24} /></button>
        <button type="button" aria-label="Canvia entre la càmera de davant i la de darrere" title="Canvia de càmera" onClick={onGira} className={`${RODO} size-12 bg-white/15`}><Icona nom="gira" mida={24} /></button>
      </div>
    </dialog>
  )
}

/** Els salts de zoom. Tocant-ne un s'hi va; arrossegant el dit de costat, el zoom es mou a poc a poc. */
function Zoom({ zoom, maxim, onZoom }: { zoom: number; maxim: number; onZoom: (zoom: number) => void }) {
  const dit = useRef<{ x: number; zoom: number; baixat: boolean; mogut: boolean } | null>(null)
  const salts = fites(maxim), ara = salts.findLastIndex((s) => s <= zoom + 0.01)
  if (salts.length < 2) return null
  const deixa = () => { if (dit.current) dit.current.baixat = false }
  return (
    <div role="group" aria-label="Zoom" className="flex w-fit touch-none items-center rounded-full bg-black/55 px-0.5 select-none"
      onPointerDown={(e) => { dit.current = { x: e.clientX, zoom, baixat: true, mogut: false } }}
      onPointerMove={(e) => {
        const d = dit.current, lluny = d ? e.clientX - d.x : 0
        if (!d?.baixat || (!d.mogut && Math.abs(lluny) < ARROSSEGA)) return
        if (!d.mogut) { d.mogut = true; e.currentTarget.setPointerCapture(e.pointerId) }
        onZoom(d.zoom * 2 ** (lluny / DOBLE))
      }}
      onPointerUp={deixa} onPointerCancel={deixa}
      onClickCapture={(e) => { if (dit.current?.mogut && e.detail) e.stopPropagation() }}>
      {salts.map((s, i) => (
        <button key={s} type="button" aria-label={i === ara ? `Zoom de ${MIDA.format(zoom)}. Torna a ${MIDA.format(s)}` : `Zoom de ${MIDA.format(s)}`} aria-pressed={i === ara} onClick={() => onZoom(s)} className="flex size-11 items-center justify-center">
          <span className={`flex items-center justify-center rounded-full font-semibold tabular-nums ${i === ara ? 'h-9 min-w-9 bg-white px-1 text-sm text-tinta' : 'size-8 bg-black/40 text-[13px]'}`}>{MIDA.format(i === ara ? zoom : s)}{i === ara && '×'}</span></button>))}
    </div>
  )
}

/** L'última foto, per tornar-la a obrir. */
function Darrera({ foto, onClick }: { foto: Blob; onClick: () => void }) {
  const [url, setUrl] = useState('')
  useEffect(() => { const u = URL.createObjectURL(foto); setUrl(u); return () => URL.revokeObjectURL(u) }, [foto])
  return <button type="button" aria-label="Torna a obrir l'última foto" title="L'última foto" onClick={onClick} className="size-12 overflow-hidden rounded-xl border-2 border-white/80 active:scale-95">{url && <img src={url} alt="" className="size-full object-cover" />}</button>
}
