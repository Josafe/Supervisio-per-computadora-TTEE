import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'
import { demana, missatge, retall, type Objecte, type Veredicte } from '../api.ts'
import { LlistaNoms, useCataleg } from '../cataleg.tsx'
import { useDades } from '../dades.ts'
import { Icona } from '../icones.tsx'
import { PAGINA, useRefrescaPendents } from '../marc.tsx'
import { dia, ETIQUETES, MESOS, percentatge, perQue } from '../text.ts'
import { Avis, Barra, Boto, Capcalera, Carregant, Enllac, ErrorServidor, Etiqueta, TiraMesos } from '../ui.tsx'

const LIMIT = 200

export function Repas() {
  const [params] = useSearchParams()
  const filtre = new URLSearchParams({ grup: 'repas', repassat: 'false', limit: String(LIMIT) })
  for (const clau of ['analisi', 'camera']) if (params.get(clau)) filtre.set(clau, params.get(clau)!)
  const { dades, error, refresca } = useDades<{ total: number; objectes: Objecte[] }>(`/objectes?${filtre}`)
  const [tanda, setTanda] = useState(0)
  return (
    <div className={PAGINA}>
      <title>Repàs · Fauna del Delta</title>
      {!dades ? <><h1 className="text-[26px]">Repàs</h1>{error ? <ErrorServidor error={error} torna={refresca} /> : <Carregant que="els casos" />}</>
        : dades.objectes.length === 0 ? (
          <Capcalera titol="Tot repassat" sota="No queda cap avís ni cap dubte pendent."><Enllac a="/analisis" estil="ple">Analitza més fotos</Enllac></Capcalera>
        ) : <Casos key={`${filtre}#${tanda}`} casos={dades.objectes} mes={dades.total > dades.objectes.length}
          primer={Number(params.get('objecte'))} torna={() => { refresca(); setTanda((t) => t + 1) }} />}
    </div>
  )
}

const TECLA = 'hidden rounded-[3px] border border-current px-1.5 text-xs font-semibold opacity-85 md:inline'

function Casos({ casos, primer, mes, torna }: { casos: Objecte[]; primer: number; mes: boolean; torna: () => void }) {
  const { nom, info, troba } = useCataleg(), refrescaPendents = useRefrescaPendents()
  const [i, setI] = useState(() => Math.max(0, casos.findIndex((o) => o.id === primer)))
  const [fets, setFets] = useState<Record<number, string>>({})
  const [altra, setAltra] = useState('')
  const [desant, setDesant] = useState(false)
  const [error, setError] = useState('')
  const n = casos.length, o = casos[i]!, resposta = fets[o.id], especie = info(o.proposada)
  const quants = Object.keys(fets).length, acabat = quants === n, etiqueta = ETIQUETES[o.resultat]

  const origen = [o.camera_nom ? `Càmera ${o.camera_nom}` : o.analisi_nom, dia(o.data) || (o.mes && MESOS[o.mes - 1]), o.fitxer].filter(Boolean).join(' · ')

  const ves = useCallback((k: number) => { setI((k + n) % n); setAltra(''); setError('') }, [n])

  const respon = useCallback(async (veredicte: Veredicte, text: string, quina = '') => {
    if (desant) return
    setDesant(true)
    setError('')
    try {
      await demana(`/objectes/${o.id}/repas`, { metode: 'PUT', dades: { veredicte, especie: quina } })
      const nous = { ...fets, [o.id]: text }
      setFets(nous)
      refrescaPendents()
      const seguent = Array.from({ length: n }, (_, k) => (i + 1 + k) % n).find((k) => !nous[casos[k]!.id])
      if (seguent !== undefined) ves(seguent)
      setAltra('')
    } catch (e) {
      setError(`No s'ha desat la resposta. ${missatge(e)}.`)
    } finally {
      setDesant(false)
    }
  }, [casos, desant, fets, i, n, o.id, refrescaPendents, ves])

  const desfes = async () => {
    setError('')
    try {
      await demana(`/objectes/${o.id}/repas`, { metode: 'DELETE' })
      setFets(({ [o.id]: _treta, ...resta }) => resta)
      refrescaPendents()
    } catch (e) {
      setError(`No s'ha pogut desfer. ${missatge(e)}.`)
    }
  }
  const si = () => respon('confirmada', nom(o.proposada))
  const no = () => respon('no_ocell', o.tipus === 'ocell' ? 'No és cap ocell' : 'No hi és')
  const noSe = () => respon('no_se', 'No se sap')
  const corregeix = (quina: string) => respon('corregida', nom(quina), quina)

  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.repeat || (e.target instanceof HTMLElement && e.target.closest('input, select'))) return
      const accio = { s: si, n: no, x: noSe, arrowleft: () => ves(i - 1), arrowright: () => ves(i + 1) }[e.key.toLowerCase()]
      if (accio) { e.preventDefault(); void accio() }
    }
    addEventListener('keydown', tecla)
    return () => removeEventListener('keydown', tecla)
  })
  useEffect(() => { new Image().src = retall(casos[(i + 1) % n]!.id) }, [casos, i, n])

  return <>
    <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
      <h1 className="text-[26px] leading-tight">Repàs</h1>
      <div className="flex flex-[1_1_180px] items-center gap-3">
        <div className="max-w-80 flex-1"><Barra fet={quants} total={n} nom="Casos repassats" /></div>
        <span className="whitespace-nowrap text-gris">En queden {n - quants}</span>
      </div>
      <div className="hidden gap-2 md:flex">
        <Boto onClick={() => ves(i - 1)}>Anterior<kbd className={TECLA}>←</kbd></Boto><Boto onClick={() => ves(i + 1)}>Següent<kbd className={TECLA}>→</kbd></Boto>
      </div>
    </div>
    {acabat && (
      <div role="status" className="flex flex-wrap items-center gap-3.5 rounded-lg bg-tinta px-5 py-4 text-white">
        <span className="flex-[1_1_200px] font-semibold">{mes ? 'Has acabat aquesta tanda, però en queden més.' : 'Ja no queda res per repassar.'}</span>
        {mes ? <Boto estil="fosc" onClick={torna}>Continua</Boto> : <Enllac a="/" estil="fosc">Ves a l'inici</Enllac>}
      </div>
    )}
    <div className="grid gap-4 md:gap-7 lg:grid-cols-[3fr_2fr]">
      <div className="flex min-w-0 flex-col gap-3.5">
        <img key={o.id} src={retall(o.id)} alt={`Retall per repassar: ${nom(o.proposada)}`} className="-mx-4 aspect-square w-[calc(100%+32px)] max-w-none bg-tinta object-contain md:mx-0 md:aspect-4/3 md:w-full md:rounded-xl" />
        <div className="hidden flex-wrap justify-between gap-x-5 gap-y-1 text-gris md:flex">
          <span className="wrap-anywhere">{origen}</span>
          <span>Seguretat del model: <b className="text-tinta">{percentatge(o.confianca)}</b></span>
        </div>
        <div className="hidden gap-1.5 overflow-x-auto p-1 md:flex">
          {casos.map((c, k) => (
            <button key={c.id} type="button" aria-label={`${nom(c.proposada)}, ${fets[c.id] ? 'repassat' : 'pendent'}`} aria-current={k === i} onClick={() => ves(k)}
              className={`relative flex-none rounded-lg border-3 ${k === i ? 'border-tinta' : 'border-transparent'}`}>
              <img src={retall(c.id)} alt="" loading="lazy" className="h-15 w-20 rounded-[4px] bg-tinta object-cover" />
              {fets[c.id] && <span className="absolute right-0.5 bottom-0.5 rounded-[3px] bg-accent p-[3px] text-white"><Icona nom="fet" mida={14} /></span>}
            </button>
          ))}
        </div>
      </div>
      <div className="flex min-w-0 flex-col gap-4.5">
        <div className="flex flex-col gap-2.5">
          {etiqueta && <Etiqueta to={etiqueta.to}>{etiqueta.llarga}</Etiqueta>}
          <div><h2 className="text-[28px] leading-tight">{nom(o.proposada)}</h2>{o.tipus === 'ocell' && <i className="text-[17px] text-gris">{o.proposada}</i>}
            <span className="text-gris md:hidden"> · {percentatge(o.confianca)}</span></div>
          <p className="hidden md:block">{perQue(o, especie)}</p>
        </div>
        {especie && <div className="max-md:order-2"><TiraMesos mesos={especie.mesos} ara={o.mes} to={etiqueta?.to ?? 'cua'} alt={48} /><p className="mt-[3px] text-[13px] text-gris">Observacions al Delta per mes</p></div>}
        {error && <Avis>{error}</Avis>}
        {resposta && (
          <div role="status" className="flex flex-wrap items-center gap-x-3.5 gap-y-1.5 rounded-lg bg-accent-clar py-2 pr-2 pl-3.5">
            <span className="flex-[1_1_140px]">Resposta: <b>{resposta}</b></span><Boto onClick={desfes}>Desfés</Boto>
          </div>
        )}
        <div className="grid grid-cols-2 gap-2">
          <Boto estil="ple" className="col-span-2 min-h-12" disabled={desant} onClick={si}>Sí, ho és<kbd className={TECLA}>S</kbd></Boto>
          <Boto className="min-h-12" disabled={desant} onClick={no}>{o.tipus === 'ocell' ? 'No és cap ocell' : 'No hi és'}<kbd className={TECLA}>N</kbd></Boto>
          <Boto className="min-h-12" disabled={desant} onClick={noSe}>No ho sé<kbd className={TECLA}>X</kbd></Boto>
        </div>
        <div className="flex flex-col gap-2">
          <h3 className="text-base tracking-normal">O potser és una altra cosa</h3>
          {o.altres.length > 0 && (
            <div className="grid grid-cols-2 gap-2">
              {o.altres.map((a) => (
                <button key={a} type="button" disabled={desant} onClick={() => corregeix(a)}
                  className="min-h-14 rounded-lg border border-vora bg-white px-3 py-1.5 text-left leading-tight wrap-anywhere hover:bg-[#f0f4f7]">
                  <b className="block font-semibold">{nom(a)}</b>{nom(a) !== a && <i className="text-sm text-gris">{a}</i>}
                </button>
              ))}
            </div>
          )}
          <form className="flex items-end gap-2" onSubmit={(e) => { e.preventDefault(); if (altra.trim()) void corregeix(troba(altra) ?? altra.trim()) }}>
            <label className="etiqueta-camp min-w-0 flex-1">Escriu-ne el nom, català o científic
              <input type="text" list="noms" value={altra} onChange={(e) => setAltra(e.target.value)} className="camp mt-1" /></label>
            <Boto type="submit" disabled={desant || !altra.trim()}>Corregeix</Boto>
          </form>
          <LlistaNoms id="noms" tipus />
        </div>
        <div className="order-1 md:hidden"><p>{perQue(o, especie)}</p><p className="mt-1.5 text-sm text-gris wrap-anywhere">{origen}</p></div>
      </div>
    </div>
  </>
}
