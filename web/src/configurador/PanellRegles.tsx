import { useState, type ReactNode } from 'react'
import type { Accio, Lloc, Mira, Tipus } from '../api.ts'
import { LlistaNoms, useCataleg } from '../cataleg.tsx'
import { Icona, ICONA_TIPUS } from '../icones.tsx'
import { LLOCS, majuscula, menaDe, MESOS, NOMS_TIPUS, sIdentifica } from '../text.ts'
import { Boto } from '../ui.tsx'
import { dinsHorari, esTria, frase, posaMira, principal, reglaNova, type Edicio, type ReglaEdicio, type Us } from './model.ts'
import { COLOR } from './Zones.tsx'

interface Props {
  edicio: Edicio
  canvia: (fes: (e: Edicio) => Edicio) => void
  tipus: Tipus
  obre: (tipus: Tipus) => void
  tria: (zona: string) => void
}

const TITOL = 'text-sm tracking-normal'
const A_PART = [['animal', 'Animals'], ['objecte', 'Objectes'], ['persona', 'Persones']] as const
const MIRADES: [Mira, string][] = [['ocells', 'Ocells'], ['animals', 'Tots els animals']]
const QUE_CANVIA: Record<Lloc, string> = {
  ebre: "Avisa de les espècies que no són habituals al delta de l'Ebre, i de totes les invasores.",
  llobregat: 'Avisa de les espècies que no són habituals al delta del Llobregat, i de les invasores. El bec de corall senegalès, la cotorreta de pit gris i la cotorra de Kramer ja hi són comunes: només es registren.',
}

/** On és la càmera (RF-33). */
export function TriaLloc({ lloc, tria }: { lloc: Lloc; tria: (lloc: Lloc) => void }) {
  return (
    <div role="group" aria-label="On és la càmera" className="segment">{(Object.keys(LLOCS) as Lloc[]).map((l) => (
      <button key={l} type="button" aria-pressed={lloc === l} onClick={() => tria(l)}>{majuscula(LLOCS[l])}</button>))}</div>
  )
}

const USOS: [Us | undefined, string][] = [['dins', 'Només aquí'], ['fora', 'Mai aquí'], [undefined, 'Tant és']]

export function PanellRegles({ edicio, canvia, tipus, obre, tria }: Props) {
  const { regla: base } = useCataleg()
  const tots = (Object.keys(NOMS_TIPUS) as Tipus[]).filter((t) => esTria(t, edicio.mira))
  const hiSon = tots.filter((t) => edicio.regles[t]), falten = tots.filter((t) => !edicio.regles[t])
  const posa = (t: Tipus, canvi: Partial<ReglaEdicio>) => canvia((e) => ({ ...e, regles: { ...e.regles, [t]: { ...e.regles[t]!, ...canvi } } }))
  return (
    <section aria-label="Regles" className="flex flex-col gap-3">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-[17px]">Què vols que miri</h2>
        {falten.length > 0 && (
          <select aria-label="Afegeix un tipus" value="" className="min-h-11 rounded-lg border border-vora bg-white px-2.5 font-semibold"
            onChange={(e) => { const t = e.target.value as Tipus; canvia((x) => ({ ...x, regles: { ...x.regles, [t]: reglaNova(t, base) } })); obre(t) }}>
            <option value="" disabled>Afegeix…</option>{A_PART.map(([mena, titol]) => falten.some((t) => menaDe(t) === mena) && (
              <optgroup key={mena} label={titol}>{falten.filter((t) => menaDe(t) === mena).map((t) => <option key={t} value={t}>{NOMS_TIPUS[t].molts}</option>)}</optgroup>))}
          </select>
        )}
      </div>
      <div>
        <TriaLloc lloc={edicio.lloc} tria={(lloc) => canvia((e) => ({ ...e, lloc }))} />
        <p className="mt-1.5 text-sm text-gris">{QUE_CANVIA[edicio.lloc]}</p>
      </div>
      <div>
        <div role="group" aria-label="Quins animals mira" className="segment">{MIRADES.map(([mira, text]) => (
          <button key={mira} type="button" aria-pressed={edicio.mira === mira} onClick={() => { canvia((e) => posaMira(e, mira, base)); obre(principal(mira)) }}>{text}</button>))}</div>
        <p className="mt-1.5 text-sm text-gris">{edicio.mira === 'ocells' ? 'A les fotos i als vídeos. Una granota o una tortuga pot sortir amb un nom d\'ocell.'
          : 'Ocells, amfibis, rèptils, mamífers, peixos, crancs i cargols. Només a les fotos, i amb més casos per confirmar.'}</p>
      </div>
      <label className="caixa flex cursor-pointer items-start gap-3 px-4 py-3">
        <input type="checkbox" checked={edicio.so} onChange={(e) => { const so = e.target.checked; canvia((x) => ({ ...x, so })) }} className="mt-0.5 size-5 flex-none accent-accent" />
        <span><b className="block font-semibold">Escolta el so</b><span className="block text-[13px] leading-snug text-gris">A les gravacions i als vídeos. Reconeix ocells, granotes i altres animals, i ajuda quan un ocell es veu malament.
          {!edicio.regles[principal(edicio.mira)]?.activa && ' Ara no escolta, perquè la regla dels animals està apagada.'}</span></span>
      </label>
      {A_PART.map(([mena, titol]) => hiSon.some((t) => menaDe(t) === mena) && <div key={mena} role="group" aria-label={titol}>
        <h3 className="mb-1.5 text-sm tracking-normal text-gris">{titol}</h3>
        <div className="caixa divide-y divide-linia overflow-hidden">
        {hiSon.filter((t) => menaDe(t) === mena).map((t) => {
          const regla = edicio.regles[t]!, obert = t === tipus
          return (
            <div key={t}>
              <div className={`flex items-center gap-1 pr-3.5 pl-1 ${obert ? 'bg-accent-clar' : ''}`}>
                <button type="button" aria-expanded={obert} onClick={() => obre(t)} className="flex min-h-16 min-w-0 flex-1 items-center gap-3 px-2.5 py-2 text-left">
                  <span className={`flex size-9 flex-none items-center justify-center rounded-lg ${!regla.activa ? 'bg-[#f0f3f5] text-gris' : obert ? 'bg-accent text-white' : 'bg-[#e7ecef]'}`}><Icona nom={ICONA_TIPUS[t]} /></span>
                  <span className="min-w-0"><b className="block font-semibold">{NOMS_TIPUS[t].molts}</b><span className="block text-[13px] leading-snug text-gris wrap-anywhere">{frase(t, regla, edicio.zones)}</span></span>
                </button>
                <label className="relative flex size-11 flex-none cursor-pointer items-center justify-center">
                  <input type="checkbox" role="switch" aria-label={`Mira ${NOMS_TIPUS[t].molts.toLowerCase()}`} checked={regla.activa} onChange={(e) => posa(t, { activa: e.target.checked })} className="peer absolute inset-0 m-0 h-full w-full opacity-0" />
                  <span className="relative h-6 w-10.5 rounded-full bg-camp transition-colors peer-checked:bg-accent peer-focus-visible:outline-3 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-[#7fb0f7] after:absolute after:top-[3px] after:left-[3px] after:size-4.5 after:rounded-full after:bg-white after:transition-transform peer-checked:after:translate-x-4.5" />
                </label>
              </div>
              {obert && <Regla tipus={t} regla={regla} edicio={edicio} canvia={canvia} posa={(canvi) => posa(t, canvi)} tria={tria} />}
            </div>
          )
        })}
        </div>
      </div>)}
      <p className="text-sm text-gris">Les anàlisis ja fetes no canvien quan deses.</p>
    </section>
  )
}

function Regla({ tipus, regla: r, edicio, canvia, posa, tria }: {
  tipus: Tipus; regla: ReglaEdicio; edicio: Edicio; canvia: Props['canvia']; posa: (canvi: Partial<ReglaEdicio>) => void; tria: (zona: string) => void
}) {
  const hores = (quina: 'des' | 'fins', text: string) => (
    <label className="etiqueta-camp text-[13px]">{text}
      <select value={r[quina] ?? ''} onChange={(e) => posa({ [quina]: e.target.value === '' ? null : Number(e.target.value) })} className="camp mt-[3px]">
        <option value="">Tot el dia</option>{Array.from({ length: 24 }, (_, h) => <option key={h} value={h}>{h} h</option>)}
      </select></label>
  )
  const percent = Math.round(100 * r.confianca)
  return (
    <div className="flex flex-col gap-5 px-4 pt-4 pb-5">
      <div>
        <h3 className={TITOL}>Què fa</h3>
        {sIdentifica(tipus) ? <p className="mt-1 text-gris">{tipus === 'ocell' ? "Diu l'espècie i avisa si és inesperada o vigilada."
          : "Diu l'espècie. Avisa si és vigilada o si és un ocell inesperat. La resta d'animals poc vistos van a confirmar."}</p>
          : tipus === 'persona' ? <p className="mt-1 text-gris">Només les compta. Surten sempre tapades i no poden generar avisos.</p> : (
            <div className="segment mt-2">{([['avisa', 'Avisa'], ['registra', 'Només compta']] as [Accio, string][]).map(([v, text]) =>
              <button key={v} type="button" aria-pressed={r.accio === v} onClick={() => posa({ accio: v })}>{text}</button>)}</div>
          )}
      </div>
      <div>
        <h3 className={TITOL}>On mira</h3>
        {!edicio.zones.length && <p className="mt-1 text-gris">A tota la imatge. Per limitar-ho, dibuixa-hi una zona.</p>}
        {edicio.zones.map((z) => (
          <div key={z.id} className="mt-2.5">
            <span className="mb-1.5 flex items-center gap-2 text-sm"><span className="size-3 rounded-[3px] border border-tinta/35" style={{ background: COLOR[r.us[z.id] ?? 'res'] }} />{z.nom}</span>
            <div role="group" aria-label={z.nom} className="segment">{USOS.map(([v, text]) => (
              <button key={text} type="button" aria-pressed={r.us[z.id] === v} onClick={() => { const { [z.id]: _abans, ...us } = r.us; posa({ us: v ? { ...us, [z.id]: v } : us }); tria(z.id) }}>{text}</button>))}</div>
          </div>
        ))}
      </div>
      <Lliscador nom="Com de segur n'ha d'estar" text={`${percent} %`} min={5} max={95} valor={percent} canvia={(v) => posa({ confianca: v / 100 })}>
        {percent < 25 ? 'Molt sensible: més falses alarmes' : percent <= 55 ? 'Equilibrat' : "Exigent: se'n poden perdre"}
      </Lliscador>
      <div>
        <h3 className={TITOL}>Mesos</h3>
        <div className="mt-2 grid grid-cols-12 gap-[3px]">
          {MESOS.map((nom, k) => {
            const on = r.mesos.includes(k + 1)
            return <button key={nom} type="button" aria-label={nom} title={nom} aria-pressed={on} onClick={() => posa({ mesos: on ? r.mesos.filter((m) => m !== k + 1) : [...r.mesos, k + 1].sort((a, b) => a - b) })}
              className={`min-h-11 rounded-md border text-sm font-semibold ${on ? 'border-accent bg-accent text-white' : 'border-vora bg-white text-gris'}`}>{nom[0]!.toUpperCase()}</button>
          })}
        </div>
        {!r.mesos.length && <p className="mt-1.5 text-sm text-gris">Cap de triat: es mira tot l'any</p>}
      </div>
      <div>
        <h3 className={TITOL}>Horari</h3>
        <div aria-hidden className="my-2.5 grid grid-cols-[repeat(24,minmax(0,1fr))] gap-px overflow-hidden rounded-[5px]">
          {Array.from({ length: 24 }, (_, h) => <span key={h} className={`h-2.5 ${dinsHorari(h, r.des, r.fins) ? 'bg-accent' : 'bg-linia'}`} />)}
        </div>
        <div className="grid grid-cols-2 gap-2.5">{hores('des', 'Des de')}{hores('fins', 'Fins a')}</div>
        {(r.des === null) !== (r.fins === null) && <p className="mt-1.5 text-sm text-cua">Tria també l'altra hora: si no, es mira tot el dia.</p>}
      </div>
      <details>
        <summary className="flex min-h-11 items-center text-sm font-semibold text-accent">Més opcions</summary>
        <div className="flex flex-col gap-4 pt-1">
          <Lliscador nom="Mida mínima" text={`${(100 * r.mida_minima).toLocaleString('ca')} % de la imatge`} min={0} max={10} step={0.1} valor={100 * r.mida_minima}
            canvia={(v) => posa({ mida_minima: Math.min(r.mida_maxima, Math.round(v * 10) / 1000) })} />
          <Lliscador nom="Mida màxima" text={`${Math.round(100 * r.mida_maxima)} % de la imatge`} min={1} max={100} valor={100 * r.mida_maxima}
            canvia={(v) => posa({ mida_maxima: Math.max(r.mida_minima, v / 100) })} />
          {tipus !== 'animal' && <label className="block text-sm font-semibold">En vídeo, segons mínims que s'ha de veure
            <input type="number" min={0} max={3600} step={0.5} value={r.segons_minims} onChange={(e) => posa({ segons_minims: Math.min(3600, Math.max(0, Number(e.target.value) || 0)) })} className="camp mt-1.5 font-normal" /></label>}
          {sIdentifica(tipus) && <OpcionsEspecie edicio={edicio} canvia={canvia} />}
        </div>
      </details>
    </div>
  )
}

function Lliscador({ nom, text, min, max, step = 1, valor, canvia, children }:
  { nom: string; text: string; min: number; max: number; step?: number; valor: number; canvia: (v: number) => void; children?: ReactNode }) {
  return (
    <label className="block text-sm font-semibold">
      <span className="flex justify-between gap-2.5"><span>{nom}</span><span>{text}</span></span>
      <input type="range" min={min} max={max} step={step} value={valor} onChange={(e) => canvia(Number(e.target.value))} className="m-0 block h-9 w-full accent-accent" />
      {children && <span className="font-normal text-gris">{children}</span>}
    </label>
  )
}

function OpcionsEspecie({ edicio, canvia }: Pick<Props, 'edicio' | 'canvia'>) {
  const percent = Math.round(100 * edicio.confianca_minima)
  return <>
    <Lliscador nom="Com de segura ha de ser l'espècie" text={`${percent} %`} min={5} max={95} valor={percent} canvia={(v) => canvia((e) => ({ ...e, confianca_minima: v / 100 }))}>
      Per sota, va a confirmar i no avisa</Lliscador>
    <label className="block text-sm font-semibold">Observacions recents al {LLOCS[edicio.lloc]} per ser habitual
      <input type="number" min={0} value={edicio.minim_recents} onChange={(e) => canvia((x) => ({ ...x, minim_recents: Math.max(0, Math.round(Number(e.target.value) || 0)) }))} className="camp mt-1.5 font-normal" /></label>
    <LlistaEspecies titol="Avisen sempre" nota={`A més de les del catàleg d'espècies invasores i del cranc blau${edicio.lloc === 'llobregat' ? ', sense les tres que ja hi són comunes' : ''}.`} valor={edicio.vigilades} altra={edicio.ignorades} canvia={(vigilades) => canvia((e) => ({ ...e, vigilades }))} />
    <LlistaEspecies titol="No interessen" nota="No avisen mai, ni que siguin invasores." valor={edicio.ignorades} altra={edicio.vigilades} canvia={(ignorades) => canvia((e) => ({ ...e, ignorades }))} />
    <LlistaNoms id="especies" />
  </>
}

function LlistaEspecies({ titol, nota, valor, altra, canvia }: { titol: string; nota: string; valor: string[]; altra: string[]; canvia: (v: string[]) => void }) {
  const { nom, troba, info } = useCataleg()
  const [text, setText] = useState(''), [error, setError] = useState('')
  const afegeix = () => {
    const especie = troba(text)
    if (!especie || !info(especie, 'ebre')) return setError('No és a la llista: tria un dels noms que surten en escriure.')
    if (altra.includes(especie)) return setError("Ja és a l'altra llista.")
    setError('')
    setText('')
    if (!valor.includes(especie)) canvia([...valor, especie])
  }
  return (
    <div>
      <h3 className={TITOL}>{titol}</h3><p className="text-sm text-gris">{nota}</p>
      {valor.length > 0 && <ul className="mt-2 flex flex-wrap gap-1.5">{valor.map((e) => (
        <li key={e} className="inline-flex items-center rounded-lg bg-[#e7ecef] pl-3 text-sm font-semibold">{nom(e)}
          <button type="button" aria-label={`Treu ${nom(e)}`} onClick={() => canvia(valor.filter((x) => x !== e))} className="flex size-10 items-center justify-center text-gris"><Icona nom="treu" mida={16} /></button></li>))}</ul>}
      <div className="mt-2 flex gap-2">
        <input type="text" aria-label={`Espècie per a «${titol}»`} list="especies" value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); afegeix() } }} className="camp min-w-0 flex-1" />
        <Boto disabled={!text.trim()} onClick={afegeix}>Afegeix</Boto>
      </div>
      {error && <p role="alert" className="mt-1.5 text-sm text-avis">{error}</p>}
    </div>
  )
}
