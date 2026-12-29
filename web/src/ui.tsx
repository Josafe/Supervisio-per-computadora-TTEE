import { useEffect, useRef, useState, type ButtonHTMLAttributes, type ReactNode } from 'react'
import { Link } from 'react-router'
import type { ErrorApi, Lloc, Mida } from './api.ts'
import { GRUPS, HABITS, MIDES, type Grup, type Habit } from './grups.ts'
import { Icona, type NomIcona } from './icones.tsx'
import { LLOCS, MESOS } from './text.ts'

type Estil = 'ple' | 'buit' | 'fosc' | 'perill'
const ESTILS: Record<Estil, string> = {
  ple: 'border-accent bg-accent text-white hover:bg-[#094aa4]',
  buit: 'border-vora bg-white text-tinta hover:bg-[#f0f4f7]',
  fosc: 'border-[#5b6e7a] bg-transparent text-white hover:bg-white/10',
  perill: 'border-vora bg-white text-avis hover:bg-avis-clar',
}
const boto = (estil: Estil, extra: string) =>
  `inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border px-4 font-semibold no-underline disabled:opacity-50 ${ESTILS[estil]} ${extra}`

export function Boto({ estil = 'buit', icona, className = '', children, ...resta }:
  ButtonHTMLAttributes<HTMLButtonElement> & { estil?: Estil; icona?: NomIcona }) {
  return <button type="button" className={boto(estil, className)} {...resta}>{children}{icona && <Icona nom={icona} mida={18} />}</button>
}

export function Enllac({ a, estil = 'buit', icona, className = '', children }:
  { a: string; estil?: Estil; icona?: NomIcona; className?: string; children: ReactNode }) {
  return <Link to={a} className={boto(estil, className)}>{children}{icona && <Icona nom={icona} mida={18} />}</Link>
}

export type To = 'avis' | 'cua' | 'ok' | 'neutre'
const TONS: Record<To, string> = {
  avis: 'bg-avis-clar text-avis', cua: 'bg-cua-clar text-cua', ok: 'bg-be-clar text-be', neutre: 'bg-[#e7ecef] text-tinta',
}

/** El color sol no diu mai res: cada to té també la seva forma. */
function Marca({ to }: { to: To }) {
  return (
    <svg aria-hidden width="11" height="11" viewBox="0 0 16 16" className="flex-none">
      {to === 'avis' && <path d="M8 1.500 15 14H1z" fill="currentColor" />}
      {to === 'cua' && <path d="M8 1.200 14.800 8 8 14.800 1.200 8z" fill="none" stroke="currentColor" strokeWidth="2" />}
      {to === 'ok' && <circle cx="8" cy="8" r="6.500" fill="currentColor" />}
    </svg>
  )
}

export function Etiqueta({ to, children }: { to: To; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center gap-1.5 self-start rounded-full py-[3px] pr-2.5 pl-2 text-[13px] font-semibold whitespace-nowrap ${TONS[to]}`}>
      {to !== 'neutre' && <Marca to={to} />}{children}
    </span>
  )
}

/** El color d'un grup d'animals. Al costat sempre s'hi ha de llegir quin és. */
export function Punt({ grup }: { grup: Grup }) {
  return <span aria-hidden className="h-3 w-3 shrink-0 rounded-full border border-tinta/30" style={{ background: GRUPS[grup][1] }} />
}

const VIU: Record<'avis' | 'cua' | 'ok', [string, string]> = {
  avis: ['bg-[#fad6e0]', 'bg-avis'], cua: ['bg-[#f6e3bc]', 'bg-cua'], ok: ['bg-[#c6e6df]', 'bg-be'],
}

/** Triar per mida. Només se sap dels ocells: si se'n tria una, la resta d'animals no surt. */
export function TriaMida({ mida, canvia, className = '' }: { mida: Mida | ''; canvia: (mida: Mida | '') => void; className?: string }) {
  return (
    <label className={`etiqueta-camp max-w-full ${className}`}>Mida de l'au
      <select className="camp mt-1" value={mida} onChange={(e) => canvia(e.target.value as Mida | '')}>
        <option value="">Tant és</option>{Object.entries(MIDES).map(([m, text]) => <option key={m} value={m}>{text}</option>)}
      </select></label>
  )
}

/** Triar per hàbits. També només d'ocells. */
export function TriaHabit({ habit, canvia, className = '' }: { habit: Habit | ''; canvia: (habit: Habit | '') => void; className?: string }) {
  return (
    <label className={`etiqueta-camp max-w-full ${className}`}>Hàbits de l'au
      <select className="camp mt-1" value={habit} onChange={(e) => canvia(e.target.value as Habit | '')}>
        <option value="">Tant és</option>{Object.entries(HABITS).map(([h, text]) => <option key={h} value={h}>{text}</option>)}
      </select></label>
  )
}

/** Les observacions de cada mes en un lloc. ara: el mes que es destaca, d'1 a 12. */
export function TiraMesos({ lloc, mesos, ara, to = 'ok', alt = 26 }:
  { lloc: Lloc; mesos: number[]; ara: number | null; to?: 'avis' | 'cua' | 'ok'; alt?: number }) {
  const maxim = Math.max(1, ...mesos), total = mesos.reduce((a, b) => a + b, 0)
  const [fons, barra] = VIU[to]
  const text = `Observacions al ${LLOCS[lloc]}: ${total} en total${ara ? `, ${mesos[ara - 1]} al mes ${ara === 4 || ara === 8 || ara === 10 ? "d'" : 'de '}${MESOS[ara - 1]}` : ''}`
  return (
    <div role="img" aria-label={text} className="grid grid-cols-12 gap-0.5">
      {mesos.map((n, i) => {
        const viu = ara === i + 1
        return (
          <div key={i} title={`${MESOS[i]}: ${n}`}>
            <div className={`flex items-end ${viu ? fons : 'bg-[#ecf0f3]'}`} style={{ height: alt }}>
              <div className={`w-full ${viu ? barra : 'bg-[#9fb0bb]'}`} style={{ height: n ? Math.max(3, Math.round((alt * n) / maxim)) : 0 }} />
            </div>
            <span className={`mt-[3px] block text-center text-[11px] leading-[14px] ${viu ? 'font-bold' : 'text-gris'}`}>{MESOS[i]?.[0]?.toUpperCase()}</span>
          </div>
        )
      })}
    </div>
  )
}

/** Una imatge de l'ocell o, si no n'hi ha cap, un dibuix. Si se'n diuen unes quantes, la primera que es pugui obrir. */
export function Miniatura({ src: fotos, className = '' }: { src: string | string[] | null; className?: string }) {
  const [fallen, setFallen] = useState<string[]>([]), src = [fotos ?? []].flat().find((f) => !fallen.includes(f))
  if (src) return <img src={src} alt="" loading="lazy" onError={() => setFallen([...fallen, src])} className={`flex-none rounded-md bg-tinta object-cover ${className}`} />
  return <span className={`flex flex-none items-center justify-center rounded-md bg-[#e7ecef] text-gris ${className}`}><Icona nom="especies" /></span>
}

/** Els 3 segons on se sent més clar. Es repeteix sol, perquè un cant curt s'ha de sentir més d'un cop. */
export function Reproductor({ src, nom, className = '', prepara = false }: { src: string; nom: string; className?: string; prepara?: boolean }) {
  return <audio controls loop preload={prepara ? 'metadata' : 'none'} src={src} aria-label={`So: ${nom}`} className={`h-11 max-w-full ${className}`} />
}

export function Barra({ fet, total, nom, fosc = false }: { fet: number; total: number; nom: string; fosc?: boolean }) {
  return (
    <div role="progressbar" aria-label={nom} aria-valuemin={0} aria-valuemax={total} aria-valuenow={fet}
      className={`h-2 overflow-hidden rounded ${fosc ? 'bg-[#2b3c47]' : 'bg-linia'}`}>
      <div className={`h-full transition-[width] ${fosc ? 'bg-[#6fa8f5]' : 'bg-accent'}`} style={{ width: `${total ? Math.min(100, (100 * fet) / total) : 0}%` }} />
    </div>
  )
}

export function Carregant({ que }: { que: string }) {
  return (
    <div className="caixa flex flex-col gap-4 p-7">
      <span role="status" className="text-gris">Carregant {que}…</span>
      {[0, 1, 2].map((i) => (
        <div key={i} aria-hidden className="flex items-center gap-3.5">
          <div className="h-16 w-22 flex-none rounded bg-[#e9edf0]" />
          <div className="flex flex-1 flex-col gap-2"><div className="h-4 w-[70%] rounded bg-[#e9edf0]" /><div className="h-3 w-[45%] rounded bg-[#e9edf0]" /></div>
        </div>
      ))}
    </div>
  )
}

export function ErrorServidor({ error, torna }: { error: ErrorApi; torna: () => void }) {
  const sense = error.codi === 0
  return (
    <div role="alert" className="caixa flex flex-col items-start gap-3 p-7">
      <Etiqueta to="avis">{sense ? 'Sense connexió' : 'Error'}</Etiqueta>
      <h2 className="text-2xl leading-tight">{error.message}</h2>
      {sense && <p>Comprova que l'ordinador que fa les anàlisis estigui engegat. El que ja havies desat no s'ha perdut.</p>}
      <Boto estil="ple" onClick={torna}>Torna-ho a provar</Boto>
    </div>
  )
}

/** Un avís d'una sola línia: una acció que ha fallat, o que les dades de la pantalla ja no s'actualitzen. */
export function Avis({ children }: { children: ReactNode }) {
  return <p role="alert" className="rounded-lg bg-avis-clar px-4 py-3 font-medium text-avis">{children}</p>
}

export function Capcalera({ titol, sota, children }: { titol: string; sota?: ReactNode; children?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3.5">
      <div className="min-w-0 flex-[1_1_300px]"><h1 className="text-[26px] leading-tight">{titol}</h1>{sota && <p className="mt-1 text-gris">{sota}</p>}</div>
      {children}
    </div>
  )
}

/** Una finestra amb el que calgui a dins. Al mòbil ocupa gairebé tota la pantalla. */
export function Finestra({ titol, onTanca, children }: { titol: string; onTanca: () => void; children: ReactNode }) {
  const dialeg = useRef<HTMLDialogElement>(null)
  useEffect(() => { dialeg.current?.showModal() }, [])
  return (
    <dialog ref={dialeg} aria-label={titol} onCancel={(e) => { e.preventDefault(); onTanca() }}
      className="m-auto max-h-[92dvh] w-[min(560px,calc(100vw-20px))] overflow-y-auto rounded-xl text-tinta shadow-xl backdrop:bg-tinta/50">
      <div className="sticky top-0 z-1 flex items-center justify-between gap-3 border-b border-linia bg-white py-2 pr-2 pl-5"><h2 className="min-w-0 text-xl wrap-anywhere">{titol}</h2>
        <button type="button" aria-label="Tanca" onClick={onTanca} className="flex size-11 flex-none items-center justify-center rounded-lg text-gris hover:bg-[#f0f4f7]"><Icona nom="treu" /></button></div>
      <div className="p-5">{children}</div>
    </dialog>
  )
}

/** Una pregunta que s'ha de respondre abans de continuar. Esc és el mateix que tanca, i no tanca la finestra on s'ha obert. */
export function Dialeg({ titol, children, accio, onAccio, onTanca, perill = false, tanca = 'Cancel·la' }: {
  titol: string; children: ReactNode; accio: string; onAccio: () => void; onTanca: () => void; perill?: boolean; tanca?: string
}) {
  const dialeg = useRef<HTMLDialogElement>(null)
  useEffect(() => { dialeg.current?.showModal() }, [])
  return (
    <dialog ref={dialeg} aria-label={titol} onCancel={(e) => { e.preventDefault(); e.stopPropagation(); onTanca() }}
      className="m-auto w-[min(440px,calc(100vw-32px))] rounded-xl p-6 text-tinta shadow-xl backdrop:bg-tinta/50">
      <h2 className="text-xl">{titol}</h2>
      <div className="mt-2 text-gris">{children}</div>
      <div className="mt-5 flex flex-wrap justify-end gap-2">
        <Boto onClick={onTanca}>{tanca}</Boto>
        <Boto estil={perill ? 'perill' : 'ple'} onClick={onAccio}>{accio}</Boto>
      </div>
    </dialog>
  )
}
