import { useState } from 'react'
import { demana, fotoVist, missatge, type Especie, type Lloc, type VistMeu } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { fotosDe, perBuscar, progres } from '../colleccio.ts'
import { useDades } from '../dades.ts'
import { descriu, grupDe } from '../grups.ts'
import { PAGINA } from '../marc.tsx'
import { useSessio } from '../sessio.ts'
import { deMes, dia, LLOCS, quants } from '../text.ts'
import { Avis, Barra, Boto, Capcalera, Carregant, Dialeg, Enllac, ErrorServidor, Miniatura, Punt } from '../ui.tsx'
import { enviaTros, type Presa } from './AfegeixPropi.tsx'
import { FinestraFitxa } from './Fitxa.tsx'

const MOLTS: Record<string, string> = { ocell: 'Ocells', mamífer: 'Mamífers', rèptil: 'Rèptils', amfibi: 'Amfibis', peix: 'Peixos', crustaci: 'Crustacis', cargol: 'Cargols', bivalve: 'Musclos i cloïsses', medusa: 'Meduses i coralls', altres: 'Altres animals', planta: 'Plantes', alga: 'Algues' }
const DE_COP = 12, TOTA = '*'
export const cami = (especie: string) => `/colleccio/${encodeURIComponent(especie)}`

/** Els animals i les plantes que ha vist qui ha entrat, i què pot buscar ara (RF-37). */
export function Colleccio() {
  const { dades, error, refresca } = useDades<VistMeu[]>('/colleccio'), { especies, nom, fitxa } = useCataleg()
  const [lloc, setLloc] = useState<Lloc>('ebre'), [grup, setGrup] = useState(''), [mostra, setMostra] = useState(DE_COP)
  const [oberta, setOberta] = useState<string | null>(null), [treu, setTreu] = useState<string | null>(null), [falla, setFalla] = useState('')
  const convidat = useSessio()?.convidat
  const mes = new Date().getMonth() + 1, tinc = new Set(dades?.map((v) => v.especie))
  const seves = dades?.filter((v) => !grup || fitxa(v.especie)?.grup === grup) ?? [], busca = perBuscar(especies, tinc, lloc, mes, grup)
  const obert = dades?.find((v) => v.especie === oberta)
  const esborra = async (especie: string) => {
    setTreu(null)
    setFalla('')
    try { await demana(especie === TOTA ? '/colleccio' : cami(especie), { metode: 'DELETE' }); refresca() } catch (e) { setFalla(`No s'ha pogut esborrar: ${missatge(e)}.`) }
  }
  return (
    <div className={PAGINA}>
      <title>La meva col·lecció · Fauna del Delta</title>
      <Capcalera titol="La meva col·lecció" sota="Els animals que has descobert a la prova en viu, i les plantes que hi has desat. Només la veus tu, i no s'hi guarda on eren."><Enllac a="/viu" estil="ple">Prova en viu</Enllac></Capcalera>
      {falla && <Avis>{falla}</Avis>}
      {!dades ? (error ? <ErrorServidor error={error} torna={refresca} /> : <Carregant que="la teva col·lecció" />) : <>
        <section aria-labelledby="quants" className="caixa flex flex-col gap-3 p-5">
          <div className="flex flex-wrap items-center justify-between gap-3"><h2 id="quants" className="text-lg">{quants(dades.length, 'espècie', 'espècies')}</h2>
            <label className="flex items-center gap-2 text-sm whitespace-nowrap text-gris">Compara amb el<select value={lloc} onChange={(e) => setLloc(e.target.value as Lloc)} className="camp w-auto!">{(Object.keys(LLOCS) as Lloc[]).map((l) => <option key={l} value={l}>{LLOCS[l]}</option>)}</select></label></div>
          <div className="grid grid-cols-[repeat(auto-fill,minmax(150px,1fr))] gap-3">{[...progres(especies, tinc, lloc)].map(([g, { tinc: fets, total }]) => (
            <button key={g} type="button" aria-pressed={grup === g} onClick={() => { setGrup(grup === g ? '' : g); setMostra(DE_COP) }} className={`flex flex-col gap-1.5 rounded-lg border p-3 text-left ${grup === g ? 'border-accent bg-accent-clar' : 'border-vora'}`}>
              <span className="font-semibold">{MOLTS[g] ?? g}</span><Barra fet={fets} total={total} nom={MOLTS[g] ?? g} /><span className="text-sm text-gris tabular-nums">{fets} de {total}</span></button>))}</div>
          <p className="text-sm text-gris">El total són les espècies que s'hi han observat des del 2016, segons GBIF. Toca un grup per veure'l sol.</p>
        </section>
        {seves.length > 0 ? <Graella>{seves.map((v) => (
          <Targeta key={v.especie} especie={v.especie} lloc={lloc} fotos={fotosDe(v.especie, fitxa(v.especie), v.versio ? fotoVist(v) : null)} obre={() => setOberta(v.especie)}
            sota={`${dia(v.ultima)}${v.dies > 1 ? `, ${v.dies} dies` : ''}`} nota={v.versio ? 'Amb foto teva' : ''} />))}</Graella>
          : <p className="caixa p-6 text-gris">{dades.length ? "D'aquest grup encara no en tens cap." : 'Encara és buida. A la prova en viu, els animals que descobreixis s\'hi desen sols. Les plantes, tocant-les.'}</p>}
        <section aria-labelledby="busca" className="flex flex-col gap-3">
          <div><h2 id="busca" className="text-lg">Què pots buscar ara</h2><p className="text-gris">El que més s'observa al {LLOCS[lloc]} al mes {deMes(mes)} i encara no tens. Mira'ls de lluny, que no hagin de fugir, i no arrenquis res.</p></div>
          {busca.length ? <Graella>{busca.slice(0, mostra).map((e) => (
            <Targeta key={e.especie} especie={e.especie} lloc={lloc} fotos={fotosDe(e.especie, e, null)} obre={() => setOberta(e.especie)} sota={descriu(e, lloc)} falta />))}</Graella>
            : <p className="caixa p-6 text-gris">Aquest mes no hi ha res més per buscar.</p>}
          {busca.length > mostra && <Boto className="self-center" onClick={() => setMostra(mostra + DE_COP)}>Ensenya'n més</Boto>}
        </section>
        {convidat && dades.length > 0 && <section aria-label="On es guarda" className="caixa flex flex-col items-start gap-3 p-5">
          <p>La teva col·lecció és a l'ordinador de qui t'ha convidat, i només s'obre des d'aquest navegador. Si et tornen a convidar abans de 90 dies, la trobaràs igual. Després s'esborra.</p>
          <Boto estil="perill" onClick={() => setTreu(TOTA)}>Esborra-la tota</Boto></section>}
      </>}
      {oberta && <FinestraFitxa especie={oberta} lloc={lloc} onTanca={() => setOberta(null)}>
        {obert && <div className="flex flex-col gap-3 border-b border-linia pb-4">
          {obert.versio > 0 && <figure className="flex flex-col gap-1"><img src={fotoVist(obert)} alt={`La teva foto: ${nom(oberta)}`} className="max-h-48 w-full rounded-lg bg-tinta object-contain" /><figcaption className="text-[13px] text-gris">La teva foto</figcaption></figure>}
          <div className="flex flex-wrap items-center justify-between gap-2"><span className="text-gris">{obert.dies > 1 ? `El tens des del ${dia(obert.primera)}. L'has vist ${obert.dies} dies.` : `El tens des del ${dia(obert.primera)}.`}</span>
            <Boto estil="perill" onClick={() => { setOberta(null); setTreu(oberta) }}>Treu-lo</Boto></div></div>}
      </FinestraFitxa>}
      {treu === TOTA && <Dialeg titol="Vols esborrar tota la col·lecció?" perill accio="Esborra-la" onTanca={() => setTreu(null)} onAccio={() => void esborra(TOTA)}>S'esborra tot el que hi tens i les teves fotos. No es pot desfer.</Dialeg>}
      {treu && treu !== TOTA && <Dialeg titol={`Vols treure «${nom(treu)}»?`} perill accio="Treu-lo" onTanca={() => setTreu(null)} onAccio={() => void esborra(treu)}>S'esborra de la teva col·lecció, i també la teva foto.</Dialeg>}
    </div>
  )
}

const Graella = ({ children }: { children: React.ReactNode }) => <ul className="grid grid-cols-[repeat(auto-fill,minmax(150px,1fr))] gap-3">{children}</ul>

function Targeta({ especie, lloc, fotos, sota, nota = '', falta = false, obre }: { especie: string; lloc: Lloc; fotos: string[]; sota: string; nota?: string; falta?: boolean; obre: () => void }) {
  const { nom, fitxa } = useCataleg()
  return (
    <li className="caixa relative flex flex-col overflow-hidden">
      <Foto fotos={fotos} apagada={falta} />
      <div className="flex flex-col gap-0.5 p-3">
        <span className="flex items-baseline gap-1.5"><Punt grup={grupDe(fitxa(especie), lloc)} /><button type="button" onClick={obre} className="min-w-0 text-left font-semibold wrap-anywhere text-accent underline-offset-2 after:absolute after:inset-0 hover:underline">{nom(especie)}</button></span>
        <span className="line-clamp-2 text-sm text-gris">{sota}</span>{nota && <span className="text-sm text-gris">{nota}</span>}
      </div>
    </li>
  )
}

/** No totes les fitxes tenen foto: si una no hi és, la següent, i si no en queda cap, el dibuix. */
function Foto({ fotos, apagada }: { fotos: string[]; apagada: boolean }) {
  const [fallen, setFallen] = useState<string[]>([]), src = fotos.find((f) => !fallen.includes(f))
  if (!src) return <Miniatura src={null} className="aspect-4/3 w-full rounded-none!" />
  return <img src={src} alt="" loading="lazy" onError={() => setFallen([...fallen, src])} className={`aspect-4/3 w-full bg-tinta object-cover ${apagada ? 'opacity-60 grayscale' : ''}`} />
}

/** Desar a la col·lecció l'animal que s'ha tocat a la prova en viu. */
export function DesaVist({ especie, presa }: { especie: Especie['especie']; presa: Presa | null }) {
  const { dades, error, refresca } = useDades<VistMeu[]>('/colleccio'), { nom } = useCataleg()
  const [amb, setAmb] = useState<boolean | null>(null), [ocupat, setOcupat] = useState(false), [fet, setFet] = useState(false), [falla, setFalla] = useState('')
  const ja = dades?.find((v) => v.especie === especie), ambFoto = !!presa && (amb ?? !ja?.versio) // la que ja té no es canvia si no ho demana
  const desa = async () => {
    setOcupat(true)
    setFalla('')
    let apuntat = false
    try {
      await demana(cami(especie), { metode: 'PUT' })
      apuntat = true
      if (ambFoto) await enviaTros(`${cami(especie)}/foto`, 'PUT', presa)
      setFet(true)
    } catch (e) { setFalla(`${apuntat ? 'Ja és a la teva col·lecció, però la foto no s\'ha desat: ' : ''}${missatge(e)}.`) } finally { setOcupat(false); refresca() }
  }
  if (error && !dades) return <p className="text-avis">No s'ha pogut mirar la teva col·lecció: {missatge(error)}.</p>
  if (!dades) return null
  return (
    <div className="flex flex-col gap-2.5 border-b border-linia pb-4">
      <h3 className="text-base">La meva col·lecció</h3>
      {fet ? <p role="status" className="rounded-lg bg-be-clar px-3.5 py-2.5 text-be">Desat: {nom(especie)}. Ja en tens {dades.length}.</p> : <>
        <p className="text-gris">{ja ? `Ja el tens, des del ${dia(ja.primera)}.` : 'Encara no el tens.'}</p>
        {presa && <label className="flex items-center gap-2.5"><input type="checkbox" checked={ambFoto} onChange={(e) => setAmb(e.target.checked)} className="size-5 accent-accent" />{ja?.versio ? "Canvia la foto que hi tens per la d'ara." : "Desa'n també la foto."} Les persones es tapen.</label>}
        <Boto estil="ple" className="self-start" disabled={ocupat} onClick={desa}>{ocupat ? 'Desant…' : ja ? "L'he tornat a veure" : 'Desa\'l'}</Boto></>}
      {falla && <Avis>{falla}</Avis>}
    </div>
  )
}
