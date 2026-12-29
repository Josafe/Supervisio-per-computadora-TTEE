import { useEffect, useRef, useState, type DragEvent, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import { demana, missatge, type Analisi, type Camera, type EstatAnalisi } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { useDades } from '../dades.ts'
import { PAGINA } from '../marc.tsx'
import { cancellaPujada, oblidaPujada, puja, usePujada } from '../pujades.ts'
import { escolta } from '../configurador/model.ts'
import { avui, dia, esSo, esVideo, quants } from '../text.ts'
import { Avis, Barra, Boto, Capcalera, Carregant, ErrorServidor, Etiqueta, type To } from '../ui.tsx'
import { progres } from './Inici.tsx'

export const ESTATS: Record<EstatAnalisi, [string, To]> = {
  preparant: ['Rebent fitxers', 'neutre'], pendent: ['Espera el seu torn', 'neutre'], en_marxa: ['En marxa', 'neutre'],
  feta: ['Feta', 'ok'], fallada: ['Fallada', 'avis'], cancellada: ['Cancel·lada', 'neutre'],
}
export const VIVES: EstatAnalisi[] = ['preparant', 'pendent', 'en_marxa']

/** «10 fotos, 1 vídeo i 2 gravacions» */
export const queHiHa = (a: Analisi) => {
  const fotos = a.fitxers_total - a.videos - a.sons
  return new Intl.ListFormat('ca').format([fotos && quants(fotos, 'foto', 'fotos'), a.videos && quants(a.videos, 'vídeo', 'vídeos'),
    a.sons && quants(a.sons, 'gravació', 'gravacions')].filter((t) => !!t) as string[]) || 'Cap fitxer'
}

export function Analisis() {
  const [limit, setLimit] = useState(50), [params, setParams] = useSearchParams(), directe = params.has('directe')
  const { dades, error, refresca } = useDades<{ total: number; analisis: Analisi[] }>(`/analisis?limit=${limit}${directe ? '&directe=true' : ''}`,
    (d) => (d?.analisis.some((a) => VIVES.includes(a.estat)) ? 1500 : 15_000))
  const [avis, setAvis] = useState('')
  const [torna, setTorna] = useState<Analisi | null>(null)
  const pujada = usePujada()
  // La que s'està pujant ja té el seu lloc: a la llista sortiria repetida.
  const vives = dades?.analisis.filter((a) => VIVES.includes(a.estat) && !(a.estat === 'preparant' && pujada)).reverse() ?? []
  const fetes = dades?.analisis.filter((a) => !VIVES.includes(a.estat)) ?? []

  const cancella = async (a: Analisi) => {
    setAvis('')
    try { await demana(`/analisis/${a.id}/cancella`, { metode: 'POST' }) } catch (e) { setAvis(`No s'ha pogut cancel·lar. ${missatge(e)}.`) }
    refresca()
  }

  return (
    <div className={PAGINA}>
      <title>Anàlisis · Fauna del Delta</title>
      <Capcalera titol="Anàlisis" sota="Es fan d'una en una. Els originals que puges s'esborren d'aquí quan acaben: guarda'ls tu." />
      <div className="grid items-start gap-7 lg:grid-cols-[3fr_2fr]">
        <Formulari key={torna?.id ?? 0} torna={torna} fet={refresca} />
        <section className="flex min-w-0 flex-col gap-3.5">
          <h2 className="text-[17px]">Ara mateix</h2>
          {avis && <Avis>{avis}</Avis>}
          {pujada?.estat === 'pujant' && (
            <div className="flex flex-col gap-3 rounded-xl bg-accent-clar p-5">
              <b className="text-lg font-semibold wrap-anywhere">Pujant {pujada.nom}</b>
              <Barra fet={pujada.fets + pujada.part} total={pujada.quants} nom="Progrés de la pujada" />
              <div className="flex flex-wrap items-center justify-between gap-2.5">
                <span>{pujada.quants === 1 ? percent(pujada.part) : `Fitxer ${Math.min(pujada.fets + 1, pujada.quants)} de ${pujada.quants}`}. No tanquis la finestra.</span>
                <Boto onClick={cancellaPujada}>Cancel·la</Boto>
              </div>
            </div>
          )}
          {vives.map((a) => a.estat === 'en_marxa' ? (
            <div key={a.id} className="flex flex-col gap-3 rounded-xl bg-tinta p-5 text-white">
              <b className="text-xl font-semibold tracking-[-0.02em] wrap-anywhere">{a.nom}</b>
              <Barra fet={a.fet} total={a.total} nom="Progrés de l'anàlisi" fosc />
              <div className="flex flex-wrap items-center justify-between gap-2.5"><span role="status">{progres(a)}</span><Boto estil="fosc" onClick={() => cancella(a)}>Cancel·la</Boto></div>
            </div>
          ) : (
            <div key={a.id} className="flex flex-wrap items-center justify-between gap-2.5 py-1">
              <span className="min-w-0 wrap-anywhere"><b className="font-semibold">{a.nom}</b><br /><span className="text-gris">{ESTATS[a.estat][0]} · {queHiHa(a)}</span></span>
              <Boto onClick={() => cancella(a)}>Treu-la</Boto>
            </div>
          ))}
          {!vives.length && pujada?.estat !== 'pujant' && <p className="text-gris">No s'està analitzant res.</p>}
        </section>
      </div>
      <section className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="text-[17px]">Acabades</h2>
          <div role="group" aria-label="Quines anàlisis" className="flex gap-2">{([['Pujades', false], ['Càmeres en directe', true]] as const).map(([text, si]) => (
            <button key={text} type="button" aria-pressed={directe === si} onClick={() => { setLimit(50); setParams(si ? { directe: '' } : {}, { replace: true }) }}
              className={`inline-flex min-h-11 items-center rounded-lg border px-3.5 text-sm font-semibold ${directe === si ? 'border-accent bg-accent-clar' : 'border-vora bg-white'}`}>{text}</button>))}</div></div>
        {directe && <p className="text-sm text-gris">Dels trossos on no surt res no se'n guarda res. El vídeo es guarda 30 dies, i només si hi ha un avís o alguna cosa per confirmar.</p>}
        {error && dades && <Avis>La llista no s'actualitza: {missatge(error).toLowerCase()}.</Avis>}
        {!dades ? (error ? <ErrorServidor error={error} torna={refresca} /> : <Carregant que="les anàlisis" />)
          : fetes.length === 0 ? <p className="caixa p-6 text-gris">{directe ? 'Les càmeres en directe encara no han trobat res.' : "Encara no n'hi ha cap. Quan n'acabi una, sortirà aquí."}</p> : (
            <div className="caixa relative overflow-x-auto px-5 pt-3.5 pb-1">
              <table className="w-full min-w-[720px] text-left">
                <thead><tr className="text-sm text-gris [&>th]:pr-3.5 [&>th]:pb-2 [&>th]:font-semibold">
                  <th scope="col" className="w-[34%]">Anàlisi</th><th scope="col">Estat</th><th scope="col">Càmera</th><th scope="col">Trobat</th><th scope="col"><span className="sr-only">Acció</span></th></tr></thead>
                <tbody>
                  {fetes.map((a) => (
                    <tr key={a.id} className="border-t border-linia [&>*]:py-3 [&>*]:pr-3.5">
                      <th scope="row" className="font-normal wrap-anywhere"><Link to={`/analisis/${a.id}`} className="font-semibold hover:underline">{a.nom}</Link>
                        <div className="text-sm text-gris">{dia(a.data ?? a.creada)} · {queHiHa(a)}</div></th>
                      <td><Etiqueta to={ESTATS[a.estat][1]}>{ESTATS[a.estat][0]}</Etiqueta></td>
                      <td>{a.camera_nom ?? (a.filtres_nom && a.filtres_nom !== 'general' ? a.filtres_nom : 'Cap')}</td>
                      <td>{a.estat === 'feta' ? trobat(a) : a.estat === 'fallada' ? a.error : "No s'ha desat res"}</td>
                      <td className="font-semibold text-accent">
                        {a.estat === 'fallada' ? <button type="button" className="inline-flex min-h-11 items-center" onClick={() => { setTorna(a); scrollTo({ top: 0, behavior: 'smooth' }) }}>Torna-la a pujar</button>
                          : a.estat === 'feta' && <Link className="inline-flex min-h-11 items-center" to={a.per_repassar ? `/repas?analisi=${a.id}` : `/analisis/${a.id}`}>{a.per_repassar ? 'Repassa-la' : a.videos && !a.directe ? 'Mira el vídeo' : 'Mira-la'}</Link>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {dades.total > dades.analisis.length && limit < 200 && <div className="border-t border-linia py-3"><Boto onClick={() => setLimit(200)}>Mostra'n més</Boto></div>}
            </div>
          )}
      </section>
    </div>
  )
}

const percent = (v: number) => `${Math.round(100 * v)} %`
export const trobat = (a: Analisi) =>
  [a.avisos ? quants(a.avisos, 'avís', 'avisos') : 'Cap avís', a.cua ? `${a.cua} per confirmar` : ''].filter(Boolean).join(', ')

function Formulari({ torna, fet }: { torna: Analisi | null; fet: () => void }) {
  const { extensions } = useCataleg(), [params] = useSearchParams(), pujada = usePujada()
  const { dades: cameres } = useDades<Camera[]>('/cameres')
  const [fitxers, setFitxers] = useState<File[]>([])
  const [rebutjats, setRebutjats] = useState(0)
  const [nom, setNom] = useState(torna?.nom ?? '')
  const [camera, setCamera] = useState(String(torna ? torna.camera ?? '' : params.get('camera') ?? ''))
  const [data, setData] = useState(torna?.data ?? '')
  const [sobre, setSobre] = useState(false)
  const tria = useRef<HTMLInputElement>(null)
  const quina = cameres?.find((c) => String(c.id) === camera)
  const proposat = `${quina?.nom ?? 'Anàlisi'}, ${dia(data || avui())}`
  // Sense cap càmera triada a l'adreça, la primera: és el més habitual.
  useEffect(() => { if (cameres?.[0] && !camera && !torna) setCamera(String(cameres[0].id)) }, [cameres]) // eslint-disable-line

  const afegeix = (llista: FileList | null) => {
    const tots = [...(llista ?? [])]
    const bons = tots.filter((f) => extensions.some((e) => f.name.toLowerCase().endsWith(e)) && f.size > 0)
    setRebutjats(tots.length - bons.length)
    setFitxers((abans) => [...abans, ...bons])
  }
  const deixa = (e: DragEvent) => { e.preventDefault(); setSobre(false); afegeix(e.dataTransfer.files) }
  const envia = async (e: FormEvent) => {
    e.preventDefault()
    const promesa = puja({ nom: nom.trim() || proposat, camera: quina?.id ?? null, data: data || null }, fitxers)
    fet()
    if (await promesa) { setFitxers([]); setNom(''); setRebutjats(0) }
    fet()
  }
  // El que el servidor rebutjaria a mitja pujada: el detector de tots els animals és massa lent per al vídeo.
  const noVal = (nomFitxer: string) => !!quina && ((quina.filtres.mira === 'animals' && esVideo(nomFitxer)) || (esSo(nomFitxer) && !escolta(quina.filtres)))
  const videos = fitxers.filter((f) => noVal(f.name) && esVideo(f.name)).length, sons = fitxers.filter((f) => noVal(f.name) && esSo(f.name)).length
  const pujant = pujada?.estat === 'pujant', mida = fitxers.reduce((t, f) => t + f.size, 0)

  return (
    <form onSubmit={envia} className="caixa flex min-w-0 flex-col gap-4.5 p-5 md:p-6">
      <h2 className="text-[17px]">{torna ? `Torna a pujar els fitxers de ${torna.nom}` : 'Analitza fotos, vídeos o gravacions'}</h2>
      <div onDragOver={(e) => { e.preventDefault(); setSobre(true) }} onDragLeave={() => setSobre(false)} onDrop={deixa}
        className={`flex min-h-38 flex-col items-center justify-center gap-3 rounded-lg border-2 border-dashed p-5 text-center ${sobre ? 'border-accent bg-accent-clar' : 'border-camp'}`}>
        {fitxers.length ? (
          <span role="status"><b className="font-semibold">{quants(fitxers.length, 'fitxer triat', 'fitxers triats')}</b> · {(mida / 1e6).toLocaleString('ca', { maximumFractionDigits: mida < 1e7 ? 1 : 0 })} MB</span>
        ) : <span className="text-gris">Arrossega aquí els fitxers. Fotos JPG o PNG, vídeos MP4, MOV, AVI o MKV, i gravacions de so WAV, MP3, M4A, AAC, OGG, OPUS o FLAC. De 4 GB com a màxim.</span>}
        {rebutjats > 0 && <span className="text-sm text-avis">{quants(rebutjats, "fitxer no s'ha pogut afegir", "fitxers no s'han pogut afegir")}: són buits o d'un altre tipus.</span>}
        <div className="flex flex-wrap justify-center gap-2">
          <Boto icona="puja" onClick={() => tria.current?.click()}>{fitxers.length ? "Afegeix-n'hi més" : 'Tria fitxers'}</Boto>
          {fitxers.length > 0 && <Boto onClick={() => { setFitxers([]); setRebutjats(0) }}>Treu-los</Boto>}
        </div>
        <input ref={tria} type="file" multiple hidden accept={extensions.join(',')} onChange={(e) => { afegeix(e.target.files); e.target.value = '' }} />
      </div>
      <div className="grid grid-cols-[repeat(auto-fit,minmax(170px,1fr))] gap-3.5">
        <label className="etiqueta-camp">Nom<input type="text" maxLength={100} value={nom} placeholder={proposat} onChange={(e) => setNom(e.target.value)} className="camp mt-1 placeholder:text-gris" /></label>
        <label className="etiqueta-camp">Càmera
          <select value={camera} onChange={(e) => setCamera(e.target.value)} className="camp mt-1">
            {cameres?.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
            <option value="">Cap</option>
          </select></label>
        <label className="etiqueta-camp">Quan es va gravar<input type="date" max={avui()} value={data} onChange={(e) => setData(e.target.value)} className="camp mt-1" /></label>
      </div>
      <p className="text-sm text-gris">Si una foto porta la seva data, es fa servir aquella. Sense cap data no es pot saber si l'espècie toca en aquella època.</p>
      {videos + sons > 0 && <div className="flex flex-wrap items-center gap-2"><div className="flex-1"><Avis>
        {videos > 0 && `${quina!.nom} mira tots els animals, i això no es pot fer amb vídeos. Hi ha ${quants(videos, 'vídeo triat', 'vídeos triats')}. `}
        {sons > 0 && `${quina!.nom} no escolta el so. Hi ha ${quants(sons, 'gravació triada', 'gravacions triades')}.`}</Avis></div>
        <Boto onClick={() => setFitxers(fitxers.filter((f) => !noVal(f.name)))}>Treu-los</Boto></div>}
      {pujada?.estat === 'fallada' && <div className="flex flex-wrap items-center gap-2"><div className="flex-1"><Avis>No s'ha pogut pujar {pujada.nom}. {pujada.error}.</Avis></div><Boto onClick={oblidaPujada}>D'acord</Boto></div>}
      <div><Boto type="submit" estil="ple" disabled={!fitxers.length || pujant || videos + sons > 0}>{pujant ? "S'està pujant…" : "Comença l'anàlisi"}</Boto></div>
    </form>
  )
}
