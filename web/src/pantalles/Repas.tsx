import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { useSearchParams } from 'react-router'
import { demana, missatge, retall, so, type Objecte, type PerRepassar, type Veredicte } from '../api.ts'
import { LlistaNoms, useCataleg } from '../cataleg.tsx'
import { useDades } from '../dades.ts'
import { Icona } from '../icones.tsx'
import { PAGINA, useRefrescaPendents } from '../marc.tsx'
import { dia, encaraHiEra, ETIQUETES, MESOS, noHoEs, percentatge, perQue, propostes, quantsAlhora, queHiFaElSo, sIdentifica, LLOCS } from '../text.ts'
import { Encerts } from './Encerts.tsx'
import { Avis, Barra, Boto, Capcalera, Carregant, Enllac, ErrorServidor, Etiqueta, Reproductor, TiraMesos } from '../ui.tsx'

const LIMIT = 200
const POQUES = 12 // imatges d'un grup que es veuen d'entrada

export function Repas() {
  const [params] = useSearchParams()
  const filtre = new URLSearchParams({ limit: String(LIMIT) })
  for (const clau of ['analisi', 'camera']) if (params.get(clau)) filtre.set(clau, params.get(clau)!)
  const { dades, error, refresca } = useDades<PerRepassar>(`/repas?${filtre}`)
  const [tanda, setTanda] = useState(0)
  return (
    <div className={PAGINA}>
      <title>Repàs · Fauna del Delta</title>
      {!dades ? <><h1 className="text-[26px]">Repàs</h1>{error ? <ErrorServidor error={error} torna={refresca} /> : <Carregant que="els casos" />}</>
        : dades.casos.length === 0 ? (
          <Capcalera titol="Tot repassat" sota="No queda cap avís ni cap dubte pendent."><Enllac a="/analisis" estil="ple">Analitza més fotos</Enllac></Capcalera>
        ) : <Casos key={`${filtre}#${tanda}`} inicials={dades.casos} mes={dades.total > dades.casos.length}
          primer={Number(params.get('objecte'))} torna={() => { refresca(); setTanda((t) => t + 1) }} />}
      <Encerts filtre={filtre.toString()} />
    </div>
  )
}

const TECLA = 'hidden rounded-[3px] border border-current px-1.5 text-xs font-semibold opacity-85 md:inline'

/** Un cas és un animal sol o un grup de dubtosos: la resposta val per a tots els que no se'n treuen. */
function Casos({ inicials, primer, mes, torna }: { inicials: Objecte[][]; primer: number; mes: boolean; torna: () => void }) {
  const { nom, info, troba } = useCataleg(), refrescaPendents = useRefrescaPendents()
  const [casos, setCasos] = useState(inicials)
  const [i, setI] = useState(() => Math.max(0, casos.findIndex((cas) => cas.some((o) => o.id === primer))))
  const [triat, setTriat] = useState(0) // de quin del grup es veu la imatge gran
  const [fora, setFora] = useState<ReadonlySet<number>>(new Set())
  const [fets, setFets] = useState<Record<number, string>>({})
  const [altra, setAltra] = useState('')
  const [desant, setDesant] = useState(false)
  const [error, setError] = useState('')
  // «clau» no canvia mentre no es respon: és el primer del cas.
  const n = casos.length, cas = casos[i]!, clau = cas[0]!.id, o = cas[triat] ?? cas[0]!, grup = cas.length > 1
  const resposta = fets[clau], especie = info(o.proposada, o.lloc), dins = cas.filter((c) => !fora.has(c.id))
  const quants = Object.keys(fets).length, acabat = quants === n, etiqueta = ETIQUETES[o.resultat]

  const opcions: [string, number][] = grup ? propostes(dins) : o.altres.map((a) => [a, 1])
  const repetit = encaraHiEra(cas)
  const origen = [o.camera_nom ? `Càmera ${o.camera_nom}` : o.analisi_nom, dia(o.data) || (o.mes && MESOS[o.mes - 1]), o.fitxer].filter(Boolean).join(' · ')

  const ves = useCallback((k: number) => { setI((k + n) % n); setTriat(0); setFora(new Set()); setAltra(''); setError('') }, [n])

  const respon = async (veredicte: Veredicte, text: string, quina = '') => {
    if (desant || !dins.length) return
    setDesant(true)
    setError('')
    try {
      await demana('/repas', { metode: 'PUT', dades: { objectes: dins.map((c) => c.id), veredicte, especie: quina } })
      // Els que s'han tret del grup queden per repassar, un per un, just després.
      const ara = [...casos.slice(0, i), dins, ...cas.filter((c) => fora.has(c.id)).map((c) => [c]), ...casos.slice(i + 1)]
      const nous = { ...fets, [dins[0]!.id]: text }
      setCasos(ara)
      setFets(nous)
      refrescaPendents()
      const seguent = ara.map((_, k) => (i + 1 + k) % ara.length).find((k) => !nous[ara[k]![0]!.id])
      setI(seguent ?? i)
      setTriat(0)
      setFora(new Set())
      setAltra('')
    } catch (e) {
      setError(`No s'ha desat la resposta. ${missatge(e)}.`)
    } finally {
      setDesant(false)
    }
  }

  const desfes = async () => {
    setError('')
    try {
      await demana('/repas', { metode: 'PUT', dades: { objectes: cas.map((c) => c.id), veredicte: null } })
      setFets(({ [clau]: _treta, ...resta }) => resta)
      refrescaPendents()
    } catch (e) {
      setError(`No s'ha pogut desfer. ${missatge(e)}.`)
    }
  }
  const si = () => respon('confirmada', nom(o.proposada))
  const no = () => respon('no_ocell', noHoEs(o.tipus, grup))
  const noSe = () => respon('no_se', 'No se sap')
  const corregeix = (quina: string) => respon('corregida', nom(quina), quina)
  const separa = () => { setCasos([...casos.slice(0, i), ...cas.map((c) => [c]), ...casos.slice(i + 1)]); ves(i) }
  const treuOTorna = () => setFora((abans) => { const nou = new Set(abans); if (!nou.delete(o.id)) nou.add(o.id); return nou })

  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.repeat || (e.target instanceof HTMLElement && e.target.closest('input, select, audio'))) return
      const mou = { arrowleft: () => ves(i - 1), arrowright: () => ves(i + 1) }
      // En un grup, una lletra premuda sense voler respondria per a tots alhora.
      const accio = (grup ? mou : { s: si, n: no, x: noSe, ...mou } as Record<string, () => void>)[e.key.toLowerCase() as keyof typeof mou]
      if (accio) { e.preventDefault(); void accio() }
    }
    addEventListener('keydown', tecla)
    return () => removeEventListener('keydown', tecla)
  })
  useEffect(() => { new Image().src = retall(casos[(i + 1) % n]![0]!.id) }, [casos, i, n])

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
        <img key={o.id} src={retall(o.id)} alt={`${o.tipus === 'cant' ? 'Dibuix del so' : 'Retall'} per repassar: ${nom(o.proposada)}`} className={`${fora.has(o.id) ? 'opacity-50 ' : ''}-mx-4 aspect-square w-[calc(100%+32px)] max-w-none bg-tinta object-contain md:mx-0 md:aspect-4/3 md:w-full md:rounded-xl`} />
        {o.te_so && <Reproductor key={`so ${o.id}`} src={so(o.id)} nom={nom(o.proposada)} className="w-full" prepara />}
        {o.tipus === 'cant' && <p className="text-sm text-gris">El dibuix és el so: el temps va d'esquerra a dreta, i els sons aguts són a dalt.</p>}
        <div className="hidden flex-wrap justify-between gap-x-5 gap-y-1 text-gris md:flex">
          <span className="wrap-anywhere">{origen}</span>
          <span>Seguretat del model: <b className="text-tinta">{percentatge(o.confianca)}</b></span>
        </div>
        {grup && <Grup key={`grup ${clau}`} cas={cas} triat={triat} tria={setTriat} fora={fora}
          treu={resposta ? undefined : <Boto onClick={treuOTorna}>{fora.has(o.id) ? 'Torna-la al grup' : 'Treu-la del grup'}</Boto>} />}
        <div className="hidden gap-1.5 overflow-x-auto p-1 md:flex">
          {casos.map(([c, ...resta], k) => (
            <button key={c!.id} type="button" aria-label={`${resta.length ? `Grup de ${resta.length + 1}` : nom(c!.proposada)}, ${fets[c!.id] ? 'repassat' : 'pendent'}`} aria-current={k === i} onClick={() => ves(k)}
              className={`relative flex-none rounded-lg border-3 ${k === i ? 'border-tinta' : 'border-transparent'}`}>
              <img src={retall(c!.id)} alt="" loading="lazy" className="h-15 w-20 rounded-[4px] bg-tinta object-cover" />
              {resta.length > 0 && <span className="absolute top-0.5 left-0.5 rounded-[3px] bg-tinta px-1.5 text-xs leading-5 font-semibold text-white">{resta.length + 1}</span>}
              {fets[c!.id] && <span className="absolute right-0.5 bottom-0.5 rounded-[3px] bg-accent p-[3px] text-white"><Icona nom="fet" mida={14} /></span>}
            </button>
          ))}
        </div>
      </div>
      <div className="flex min-w-0 flex-col gap-4.5">
        <div className="flex flex-col gap-2.5">
          {etiqueta && <Etiqueta to={etiqueta.to}>{grup ? 'Per confirmar: grup dubtós' : etiqueta.llarga}</Etiqueta>}
          {grup ? <>
            <h2 className="text-[28px] leading-tight">{cas.length} deteccions {o.tipus === 'animal' ? 'dubtoses' : 'alhora'}</h2>
            <p>El model no està prou segur de cap. La resposta val per a totes les del grup. {o.tipus === 'animal' ? 'Moltes poden no ser res: si hi veus algun animal, treu-lo del grup abans de respondre.' : "Un mateix ocell hi pot sortir més d'un cop."}</p>
          </> : <>
          <div><h2 className="text-[28px] leading-tight">{nom(o.proposada)}</h2>{sIdentifica(o.tipus) && <i className="text-[17px] text-gris">{o.proposada}</i>}
            <span className="text-gris md:hidden"> · {percentatge(o.confianca)}</span></div>
          <p className="hidden md:block">{perQue(o, especie)}</p>
          {o.ajuda && <p>{queHiFaElSo(o, nom)}</p>}
          {quantsAlhora(o.alhora) && <p>{quantsAlhora(o.alhora)}, de la mateixa espècie.</p>}
          </>}
          {repetit && <p>{repetit}</p>}
        </div>
        {!grup && especie && <div className="max-md:order-2"><TiraMesos lloc={o.lloc} mesos={especie.mesos} ara={o.mes} to={etiqueta?.to ?? 'cua'} alt={48} /><p className="mt-[3px] text-[13px] text-gris">Observacions al {LLOCS[o.lloc]} per mes</p></div>}
        {error && <Avis>{error}</Avis>}
        {resposta && (
          <div role="status" className="flex flex-wrap items-center gap-x-3.5 gap-y-1.5 rounded-lg bg-accent-clar py-2 pr-2 pl-3.5">
            <span className="flex-[1_1_140px]">Resposta: <b>{resposta}</b></span><Boto onClick={desfes}>Desfés</Boto>
          </div>
        )}
        <div className="grid grid-cols-2 gap-2">
          {!grup && <Boto estil="ple" className="col-span-2 min-h-12" disabled={desant} onClick={si}>Sí, ho és<kbd className={TECLA}>S</kbd></Boto>}
          <Boto className="min-h-12" disabled={desant || !dins.length} onClick={no}>{noHoEs(o.tipus, grup)}{!grup && <kbd className={TECLA}>N</kbd>}</Boto>
          <Boto className="min-h-12" disabled={desant || !dins.length} onClick={noSe}>No ho sé{!grup && <kbd className={TECLA}>X</kbd>}</Boto>
          {grup && !resposta && <Boto className="col-span-2 min-h-12" disabled={desant} onClick={separa}>Repassa-les una per una</Boto>}
        </div>
        <div className="flex flex-col gap-2">
          <h3 className="text-base tracking-normal">{grup ? `${dins.length === cas.length ? 'Totes són' : `Les ${dins.length} que queden són`} de la mateixa espècie` : 'O potser és una altra cosa'}</h3>
          {opcions.length > 0 && (
            <div className="grid grid-cols-2 gap-2">
              {opcions.map(([a, vegades]) => (
                <button key={a} type="button" disabled={desant || !dins.length} onClick={() => corregeix(a)}
                  className="min-h-14 rounded-lg border border-vora bg-white px-3 py-1.5 text-left leading-tight wrap-anywhere hover:bg-[#f0f4f7]">
                  <b className="block font-semibold">{nom(a)}</b>{grup ? <span className="text-sm text-gris">El model ho diu en {vegades}</span> : nom(a) !== a && <i className="text-sm text-gris">{a}</i>}
                </button>
              ))}
            </div>
          )}
          <form className="flex items-end gap-2" onSubmit={(e) => { e.preventDefault(); if (altra.trim()) void corregeix(troba(altra) ?? altra.trim()) }}>
            <label className="etiqueta-camp min-w-0 flex-1">Escriu-ne el nom, català o científic
              <input type="text" list="noms" value={altra} onChange={(e) => setAltra(e.target.value)} className="camp mt-1" /></label>
            <Boto type="submit" disabled={desant || !altra.trim() || !dins.length}>{grup ? 'Aplica' : 'Corregeix'}</Boto>
          </form>
          <LlistaNoms id="noms" tipus />
        </div>
        <div className="order-1 md:hidden">{!grup && <p>{perQue(o, especie)}</p>}<p className="mt-1.5 text-sm text-gris wrap-anywhere">{origen}</p></div>
      </div>
    </div>
  </>
}

/** Les imatges d'un grup, de la més clara a la menys. */
function Grup({ cas, triat, tria, fora, treu }: {
  cas: Objecte[]; triat: number; tria: (k: number) => void; fora: ReadonlySet<number>; treu: ReactNode
}) {
  const [totes, setTotes] = useState(false)
  return (
    <section aria-label="Imatges del grup" className="flex flex-col gap-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-gris">Imatge {triat + 1} de {cas.length}{fora.size > 0 && ` · ${fora.size} fora del grup`}</span>{treu}
      </div>
      <div className="grid grid-cols-[repeat(auto-fill,minmax(72px,1fr))] gap-1.5">
        {(totes ? cas : cas.slice(0, POQUES)).map((c, k) => (
          <button key={c.id} type="button" aria-label={`Imatge ${k + 1}${fora.has(c.id) ? ', fora del grup' : ''}`} aria-current={k === triat} onClick={() => tria(k)}
            className={`rounded-lg border-3 ${k === triat ? 'border-tinta' : 'border-transparent'}`}>
            <img src={retall(c.id)} alt="" loading="lazy" className={`aspect-square w-full rounded-[4px] bg-tinta object-cover ${fora.has(c.id) ? 'opacity-30' : ''}`} />
          </button>
        ))}
      </div>
      {cas.length > POQUES && <Boto onClick={() => setTotes(!totes)}>{totes ? 'Mostra\'n menys' : `Mostra les ${cas.length}`}</Boto>}
    </section>
  )
}
