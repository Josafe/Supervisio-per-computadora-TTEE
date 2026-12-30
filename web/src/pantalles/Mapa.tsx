import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react'
import { useSearchParams } from 'react-router'
import { demana, fotoFitxa, missatge, type AlMapa, type Camera } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { useDades } from '../dades.ts'
import { grupDe, GRUPS } from '../grups.ts'
import { aDibuix, aGraus, delta, dinsDelMapa, mou, RADI_ZONA, type Lloc2D } from '../mapa.ts'
import { PAGINA } from '../marc.tsx'
import { CONNEXIO, dia, quants } from '../text.ts'
import { Avis, Boto, Capcalera, Carregant, Enllac, ErrorServidor, Etiqueta, Miniatura, Punt } from '../ui.tsx'
import { FinestraFitxa } from './Fitxa.tsx'

const PERIODES: [number, string][] = [[1, 'Avui'], [7, 'Els últims 7 dies'], [30, 'Els últims 30 dies']]
interface Posant { id: number; nom: string; lloc: Lloc2D; zona: boolean }

/** Els punts amb càmera i què s'hi ha vist (RF-50). */
export function Mapa() {
  const [params, setParams] = useSearchParams()
  const [dies, setDies] = useState(7), [posant, setPosant] = useState<Posant | null>(null), [error, setError] = useState(''), [desant, setDesant] = useState(false)
  const punts = useDades<AlMapa[]>(`/mapa?dies=${dies}`, () => 15_000), cameres = useDades<Camera[]>('/cameres')
  const triat = punts.dades?.find((p) => String(p.id) === params.get('punt')) ?? (punts.dades?.length === 1 ? punts.dades[0] : undefined)
  // El mapa és del delta de l'Ebre: una càmera d'un altre lloc no hi cap.
  const sense = (cameres.dades ?? []).filter((c) => !c.punt && (c.filtres.lloc ?? 'ebre') === 'ebre')
  const tria = (id: number) => setParams({ punt: String(id) }, { replace: true })

  const fes = async (id: number, metode: 'PUT' | 'DELETE', dades?: object) => {
    setDesant(true)
    setError('')
    try {
      await demana(`/cameres/${id}/punt`, { metode, dades })
      setPosant(null)
      punts.refresca()
      cameres.refresca()
      if (metode === 'PUT') tria(id)
    } catch (e) { setError(`No s'ha desat. ${missatge(e)}.`) } finally { setDesant(false) }
  }

  return (
    <div className={PAGINA}>
      <title>Mapa · Fauna del Delta</title>
      <Capcalera titol="Mapa" sota="Els punts amb càmera i els animals que s'hi han trobat.">
        <label className="etiqueta-camp">Període<select value={dies} onChange={(e) => setDies(Number(e.target.value))} className="camp mt-1">
          {PERIODES.map(([n, nom]) => <option key={n} value={n}>{nom}</option>)}</select></label>
      </Capcalera>
      {punts.error && punts.dades && <Avis>El mapa no s'actualitza: {punts.error.message.toLowerCase()}.</Avis>}
      {error && <Avis>{error}</Avis>}
      {!punts.dades ? (punts.error ? <ErrorServidor error={punts.error} torna={punts.refresca} /> : <Carregant que="el mapa" />) : (
        <div className="flex flex-col gap-5 min-[1000px]:flex-row min-[1000px]:items-start">
          <Dibuix punts={punts.dades} triat={triat?.id} tria={tria} posant={posant} canvia={(lloc) => setPosant((p) => p && { ...p, lloc })} />
          <div className="flex min-w-0 flex-1 flex-col gap-5">
            {posant ? (
              <section className="caixa flex flex-col gap-3.5 p-5" aria-labelledby="posant">
                <h2 id="posant" className="text-lg wrap-anywhere">On és {posant.nom}?</h2>
                <p>Toca el lloc al mapa. També pots moure el punt amb les fletxes del teclat.</p>
                <fieldset className="flex flex-col gap-1"><legend className="sr-only">Què se n'ensenya</legend>
                  {([[true, 'Només la zona', "Surt un cercle d'uns 5 quilòmetres. El lloc exacte no es desa. Tria això si és a casa teva."], [false, 'El punt exacte', 'Per a un mirador públic.']] as const).map(([zona, titol, text]) => (
                    <label key={titol} className="flex min-h-11 cursor-pointer items-start gap-3 py-1.5"><input type="radio" name="zona" checked={posant.zona === zona} onChange={() => setPosant({ ...posant, zona })} className="mt-1 size-5 flex-none accent-accent" />
                      <span><b className="font-semibold">{titol}</b><span className="block text-sm text-gris">{text}</span></span></label>))}
                </fieldset>
                <div className="flex flex-wrap gap-2"><Boto estil="ple" disabled={desant} onClick={() => fes(posant.id, 'PUT', { ...aGraus(posant.lloc), zona: posant.zona })}>Desa</Boto><Boto disabled={desant} onClick={() => setPosant(null)}>Cancel·la</Boto></div>
              </section>
            ) : triat ? (
              <UnPunt key={triat.id} punt={triat} dies={dies} desant={desant} treu={() => fes(triat.id, 'DELETE')}
                mou={() => setPosant({ id: triat.id, nom: triat.nom, lloc: aDibuix(triat.punt), zona: triat.punt.zona })} />
            ) : punts.dades.length > 0 && <p className="caixa p-5 text-gris">Toca un punt per veure què s'hi ha trobat.</p>}
            {!posant && sense.length > 0 && (
              <section className="caixa flex flex-col gap-2 p-5"><h2 className="text-lg">Encara no són al mapa</h2>
                {sense.map((c) => <div key={c.id} className="flex flex-wrap items-center justify-between gap-2"><span className="min-w-0 wrap-anywhere">{c.nom}</span>
                  <Boto onClick={() => { setError(''); setPosant({ id: c.id, nom: c.nom, lloc: { x: delta.ample / 2, y: delta.alt / 2 }, zona: true }) }}>Posa-la al mapa<span className="sr-only">: {c.nom}</span></Boto></div>)}
              </section>
            )}
            {!posant && !punts.dades.length && cameres.dades && !sense.length && (
              <section className="caixa flex flex-col items-start gap-2 p-5"><h2 className="text-lg">Encara no hi ha cap punt</h2>
                <p className="text-gris">Per posar un punt al mapa, primer cal una càmera del delta de l'Ebre.</p><Enllac a="/cameres/nova" icona="mes">Afegeix una càmera</Enllac></section>
            )}
          </div>
        </div>
      )}
      <p className="max-w-190 text-sm text-gris">Els animals que avisen, com els invasors, només surten aquí quan algú els ha confirmat a Repàs. De les espècies amenaçades, i de les que no sabem si ho són, no es diu el dia:
        per això, si tries «Avui», no hi surten. Els convidats no veuen el mapa.</p>
    </div>
  )
}

const perCent = ({ x, y }: Lloc2D) => ({ left: `${(100 * x) / delta.ample}%`, top: `${(100 * y) / delta.alt}%` })

function Dibuix({ punts, triat, tria, posant, canvia }: { punts: AlMapa[]; triat?: number; tria: (id: number) => void; posant: Posant | null; canvia: (lloc: Lloc2D) => void }) {
  const caixa = useRef<HTMLDivElement>(null), quin = posant?.id
  useEffect(() => { if (quin !== undefined) caixa.current?.focus() }, [quin]) // al telèfon, el botó és més avall que el mapa
  const toca = (e: PointerEvent) => {
    if (!posant) return
    const r = caixa.current!.getBoundingClientRect()
    canvia(dinsDelMapa({ x: ((e.clientX - r.left) / r.width) * delta.ample, y: ((e.clientY - r.top) / r.height) * delta.alt }))
  }
  const tecla = (e: KeyboardEvent) => {
    const lloc = posant && mou(posant.lloc, e.key)
    if (lloc) { e.preventDefault(); canvia(lloc) }
  }
  const altres = punts.filter((p) => p.id !== posant?.id).map((p) => ({ ...p, lloc: aDibuix(p.punt) }))
  const zones = [...altres.filter((p) => p.punt.zona).map((p) => p.lloc), ...(posant?.zona ? [posant.lloc] : [])]
  return (
    <figure className="w-full max-w-170 flex-none min-[1000px]:w-[56%]">
      <div ref={caixa} onPointerDown={toca} onKeyDown={tecla} tabIndex={posant ? 0 : undefined} role={posant ? 'application' : undefined} aria-label={posant ? `Mapa del delta de l'Ebre. Mou el punt de ${posant.nom} amb les fletxes` : undefined}
        className={`relative overflow-hidden rounded-xl border border-linia bg-[#d3e5ed] select-none ${posant ? 'cursor-crosshair' : ''}`} style={{ aspectRatio: `${delta.ample} / ${delta.alt}` }}>
        <svg aria-hidden viewBox={`0 0 ${delta.ample} ${delta.alt}`} className="absolute inset-0 h-full w-full">
          <path d={delta.terra} fill="#f4f2ea" stroke="#b9cdd6" strokeWidth="1" vectorEffect="non-scaling-stroke" />
          <path d={delta.aigua} fill="#b3d0dc" /><path d={delta.riu} fill="none" stroke="#b3d0dc" strokeWidth="6" strokeLinejoin="round" />
          {zones.map((z, i) => <circle key={i} cx={z.x} cy={z.y} r={RADI_ZONA} className="fill-accent/15 stroke-accent" strokeWidth="1.5" strokeDasharray="5 4" vectorEffect="non-scaling-stroke" />)}
        </svg>
        {delta.pobles.map((p) => (
          <span key={p.nom} aria-hidden className={`pointer-events-none absolute text-xs leading-none text-[#4d5c66] ${p.gran ? '' : 'max-sm:hidden'}`} style={perCent(p)}>
            <span className="absolute -top-[3px] -left-[3px] size-1.5 rounded-full bg-[#6b7a84]" /><span className="absolute top-[-6px] left-2 whitespace-nowrap">{p.nom}</span></span>))}
        {altres.map((p) => (
          <button key={p.id} type="button" disabled={!!posant} aria-pressed={p.id === triat} onClick={() => tria(p.id)} style={perCent(p.lloc)}
            className="absolute flex size-11 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full">
            <span aria-hidden className={`flex items-center justify-center rounded-full border-2 border-white bg-accent text-xs font-semibold text-white shadow ${p.id === triat ? 'size-9 ring-3 ring-accent/40' : 'size-7'}`}>{p.especies.length || ''}</span>
            <span className="sr-only">{p.nom}, {quants(p.especies.length, 'espècie', 'espècies')}</span></button>))}
        {posant && <span aria-hidden className="pointer-events-none absolute size-6 -translate-x-1/2 -translate-y-1/2 rounded-full border-3 border-white bg-avis shadow" style={perCent(posant.lloc)} />}
      </div>
      <figcaption className="pt-1.5 text-[13px] text-gris">Dibuix simplificat, no serveix per orientar-se. © els col·laboradors d'<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer" className="underline">OpenStreetMap</a></figcaption>
    </figure>
  )
}

function UnPunt({ punt: p, dies, desant, mou: mouHi, treu }: { punt: AlMapa; dies: number; desant: boolean; mou: () => void; treu: () => void }) {
  const { nom, fitxa } = useCataleg(), [oberta, setOberta] = useState<string | null>(null)
  return (
    <section className="caixa flex flex-col gap-3 p-5" aria-labelledby="punt">
      <div className="flex flex-wrap items-center justify-between gap-2"><h2 id="punt" className="min-w-0 text-lg wrap-anywhere">{p.nom}</h2>{p.connexio && <Etiqueta to={CONNEXIO[p.connexio][1]}>{CONNEXIO[p.connexio][0]}</Etiqueta>}</div>
      {p.punt.zona && <p className="text-sm text-gris">Només se n'ensenya la zona.</p>}
      {!p.especies.length ? <p className="text-gris">{dies === 1 ? "Avui encara no s'hi ha trobat cap animal." : `Cap animal en els últims ${dies} dies.`}</p> : (
        <ul className="flex flex-col">{p.especies.map((e) => {
          const f = fitxa(e.especie), grup = grupDe(f, 'ebre')
          return (
            <li key={e.especie} className="flex items-center gap-3.5 border-t border-linia py-2.5 first:border-t-0"><Miniatura src={f?.fitxa ? fotoFitxa(e.especie) : null} className="h-13.5 w-18 flex-none" />
              <div className="flex min-w-0 flex-col gap-0.5"><button type="button" onClick={() => setOberta(e.especie)} className="min-h-6 text-left font-semibold text-accent underline-offset-2 hover:underline">{nom(e.especie)}</button>
                <span className="flex items-center gap-1.5 text-sm"><Punt grup={grup} />{GRUPS[grup][0]}</span>
                <span className="text-sm text-gris">{quants(e.vegades, 'vegada', 'vegades')}{e.sentides > 0 && (e.sentides === e.vegades ? ', només pel so' : `, ${e.sentides} pel so`)}. {e.ultima ? `Última: ${dia(e.ultima)}` : 'El dia no es diu'}</span></div></li>
          )
        })}</ul>
      )}
      <div className="flex flex-wrap gap-2 border-t border-linia pt-3.5"><Enllac a={`/cameres/${p.id}`}>Configura la càmera</Enllac><Boto icona="mou" disabled={desant} onClick={mouHi}>Mou el punt</Boto><Boto disabled={desant} onClick={treu}>Treu-lo del mapa</Boto></div>
      {oberta && <FinestraFitxa especie={oberta} lloc="ebre" onTanca={() => setOberta(null)} />}
    </section>
  )
}
