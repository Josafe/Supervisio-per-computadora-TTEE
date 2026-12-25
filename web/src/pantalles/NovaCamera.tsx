import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { demana, fotoCamera, missatge, type Camera, type Filtres, type Lloc, type ObjecteProvat, type Regla, type Tipus } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { TriaLloc } from '../configurador/PanellRegles.tsx'
import { useDades } from '../dades.ts'
import { PAGINA } from '../marc.tsx'
import { NOMS_TIPUS, quants, sIdentifica } from '../text.ts'
import { Avis, Boto } from '../ui.tsx'

/** Un botó per triar una foto. */
export function TriaFoto({ text, tria, disabled = false }: { text: string; tria: (foto: File) => void; disabled?: boolean }) {
  const entrada = useRef<HTMLInputElement>(null)
  return <>
    <Boto icona="puja" disabled={disabled} onClick={() => entrada.current?.click()}>{text}</Boto>
    <input ref={entrada} type="file" hidden accept=".jpg,.jpeg,.png" onChange={(e) => { const foto = e.target.files?.[0]; if (foto) tria(foto); e.target.value = '' }} />
  </>
}

const PLANTILLES: { tipus: Tipus; accio: Regla['accio']; nom: string; text: string; frase: string }[] = [
  { tipus: 'ocell', accio: 'identifica', nom: 'Espècies noves i invasores', text: "Diu l'espècie de cada ocell i avisa si és inesperada o vigilada.", frase: "Ocells: diu l'espècie i avisa si és inesperada o vigilada" },
  { tipus: 'animal', accio: 'identifica', nom: 'Tots els animals', text: 'Ocells, amfibis, rèptils, mamífers, peixos, crancs i cargols. Només amb fotos, i amb més casos per confirmar.', frase: "Tots els animals: diu l'espècie i avisa si és vigilada o un ocell inesperat" },
  { tipus: 'gos', accio: 'avisa', nom: 'Gossos on no han de ser', text: 'Avisa quan surt un gos. Després tries la zona i els mesos.', frase: 'Gossos: avisa' },
  { tipus: 'barca', accio: 'avisa', nom: 'Barques massa a prop', text: 'Avisa quan surt una barca. Després dibuixes la zona on no ha d\'entrar.', frase: 'Barques: avisa' },
  { tipus: 'persona', accio: 'registra', nom: 'Quanta gent hi passa', text: 'Compta persones, sempre tapades. No genera avisos.', frase: 'Persones: només les compta' },
]
const ORIGENS = [
  { connectada: false, nom: 'Fotos i vídeos que puges', text: "De la targeta d'una càmera de camp, per exemple." },
  { connectada: true, nom: 'Càmera connectada en directe', text: "Una càmera de la xarxa, que es va mirant sola. Aquest ordinador ha d'estar engegat." },
]
const PASSOS = ['Imatge', 'Què vols vigilar', 'Comprova-ho']

export function NovaCamera() {
  const { regla } = useCataleg(), navega = useNavigate()
  const [pas, setPas] = useState(1), [nom, setNom] = useState(''), [tria, setTria] = useState<Tipus[]>(['ocell'])
  const [lloc, setLloc] = useState<Lloc>('ebre')
  const [connectada, setConnectada] = useState(false), [adreca, setAdreca] = useState('')
  const [foto, setFoto] = useState<File | null>(null), [mostra, setMostra] = useState('')
  const [id, setId] = useState<number | null>(null) // un cop creada
  const pujada = useRef<File | null>(null)
  const [error, setError] = useState(''), [ocupat, setOcupat] = useState(false)

  useEffect(() => {
    if (!foto) return
    const adreca = URL.createObjectURL(foto)
    setMostra(adreca)
    return () => URL.revokeObjectURL(adreca)
  }, [foto])

  // Tots els animals ja inclou els ocells: es tria l'un o l'altre.
  const canviaTria = (tipus: Tipus) => setTria(tria.includes(tipus) ? tria.filter((t) => t !== tipus)
    : [...tria.filter((t) => !(sIdentifica(t) && sIdentifica(tipus))), tipus])
  const filtres = (): Partial<Filtres> => ({
    lloc,
    mira: tria.includes('animal') ? 'animals' : 'ocells',
    objectes: Object.fromEntries(PLANTILLES.filter((p) => tria.includes(p.tipus) || p.tipus === 'ocell').map((p) => [p.tipus, {
      ...regla, accio: tria.includes(p.tipus) ? p.accio : 'ignora', confianca: sIdentifica(p.tipus) ? 0.3 : regla.confianca,
    }])),
  })
  const fes = async (que: () => Promise<void>) => {
    setOcupat(true)
    setError('')
    try { await que() } catch (e) { setError(`${missatge(e)}.`) } finally { setOcupat(false) }
  }
  // La càmera es crea en sortir del primer pas: així, mentre es tria què vigilar, ja es mira la foto. Una de connectada
  // no s'engega fins al segon: abans analitzaria amb unes regles que encara no s'han triat. La foto la fa ella.
  const continua = () => fes(async () => {
    if (pas === 1) {
      let quina = id
      if (quina === null) setId(quina = (await demana<Camera>('/cameres', { metode: 'POST', dades: { nom } })).id)
      await demana(`/cameres/${quina}`, { metode: 'PATCH', dades: { nom, font: connectada ? adreca.trim() : '' } })
      if (!connectada && foto && pujada.current !== foto) {
        await demana(`/cameres/${quina}/foto`, { metode: 'PUT', cos: foto })
        pujada.current = foto
      }
    } else await demana(`/cameres/${id}`, { metode: 'PATCH', dades: { filtres: filtres(), directe: connectada } })
    setPas(pas + 1)
  })
  const cancella = () => fes(async () => {
    if (id !== null) await demana(`/cameres/${id}`, { metode: 'DELETE' })
    void navega('/cameres')
  })

  return (
    <div className={PAGINA}>
      <title>Afegeix una càmera · Fauna del Delta</title>
      <div className="mx-auto flex w-full max-w-205 flex-col gap-6.5">
        <h1 className="text-[26px] leading-tight">Afegeix una càmera</h1>
        <ol className="flex flex-wrap gap-x-6.5 gap-y-2.5">{PASSOS.map((text, k) => (
          <li key={text} aria-current={pas === k + 1 ? 'step' : undefined} className="flex items-center gap-2">
            <span className={`flex size-7 items-center justify-center rounded-full text-sm font-semibold ${pas > k ? 'bg-accent text-white' : 'bg-linia text-gris'}`}>{k + 1}</span>
            <span className={pas === k + 1 ? 'font-semibold' : 'text-gris'}>{text}</span></li>))}</ol>
        {pas === 1 && (
          <section className="caixa flex flex-col gap-5.5 p-5 md:p-6">
            <label className="max-w-95 font-semibold">Nom de la càmera<input type="text" maxLength={60} value={nom} onChange={(e) => setNom(e.target.value)} placeholder="Llacuna nord" className="camp mt-1.5 font-normal" /></label>
            <div className="max-w-95"><p className="mb-1.5 font-semibold">On és</p><TriaLloc lloc={lloc} tria={setLloc} />
              <p className="mt-1.5 text-gris">Diu quines espècies hi són normals i quines no.</p></div>
            <fieldset><legend className="font-semibold">D'on venen les imatges</legend>
              <div className="mt-2.5 grid grid-cols-[repeat(auto-fit,minmax(min(100%,240px),1fr))] gap-3">
                {ORIGENS.map((o) => (
                  <label key={o.nom} className={`flex cursor-pointer gap-3 rounded-xl p-4 ${connectada === o.connectada ? 'bg-accent-clar ring-2 ring-accent' : 'bg-white ring-1 ring-vora'}`}>
                    <input type="radio" name="origen" checked={connectada === o.connectada} onChange={() => { setConnectada(o.connectada); if (o.connectada && tria.includes('animal')) setTria(['ocell', ...tria.filter((t) => !sIdentifica(t))]); setError('') }} className="mt-0.5 size-5 flex-none accent-accent" />
                    <span><b className="font-semibold">{o.nom}</b><br /><span className="text-gris">{o.text}</span></span></label>))}
              </div></fieldset>
            {connectada ? (
              <div className="flex flex-col gap-2.5">
                <label className="font-semibold">Adreça de la càmera<input type="text" inputMode="url" autoComplete="off" autoCapitalize="none" spellCheck={false} maxLength={500} value={adreca}
                  placeholder="rtsp://usuari:contrasenya@192.168.1.50:554/…" onChange={(e) => setAdreca(e.target.value)} className="camp mt-1.5 font-normal placeholder:text-gris" /></label>
                <p className="text-gris">És al manual de la càmera, a l'apartat RTSP. Es desa en aquest ordinador, i la contrasenya no es torna a ensenyar. La foto del lloc la farà la mateixa càmera.</p>
                <p className="text-gris">Per fer servir la càmera d'aquest telèfon o ordinador no cal cap adreça: ves a <Link to="/viu" className="font-semibold text-accent underline">Prova en viu</Link>.</p>
              </div>
            ) : <div><h2 className="mb-2 text-[15px] tracking-normal">Una foto del lloc</h2>
              <div className="flex flex-wrap items-center gap-4">
                {mostra && <img src={mostra} alt="La foto triada" className="aspect-3/2 w-60 rounded-lg object-cover" />}
                <div className="flex-[1_1_220px]"><p className="mb-2.5 text-gris">Serveix per dibuixar-hi les zones i provar les regles. Si hi surt algú, es tapa.</p>
                  <TriaFoto text={foto ? 'Canvia la foto' : 'Tria una foto'} tria={setFoto} /></div>
              </div></div>}
          </section>
        )}
        {pas === 2 && (
          <section className="flex flex-col gap-3.5"><p className="text-gris">Tria'n tantes com vulguis. Després ho podràs ajustar tot.</p>
            <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,300px),1fr))] gap-3.5">{PLANTILLES.filter((p) => !(connectada && p.tipus === 'animal')).map((p) => {
              const on = tria.includes(p.tipus)
              return (
                <label key={p.tipus} className={`flex cursor-pointer gap-3.5 rounded-xl p-4.5 ${on ? 'bg-accent-clar ring-2 ring-accent' : 'bg-white ring-1 ring-vora'}`}>
                  <input type="checkbox" checked={on} onChange={() => canviaTria(p.tipus)} className="mt-0.5 size-5 flex-none accent-accent" />
                  <span><b className="text-base font-semibold">{p.nom}</b><br /><span className="text-gris">{p.text}</span></span></label>
              )
            })}</div></section>
        )}
        {pas === 3 && id !== null && <Comprova id={id} frases={PLANTILLES.filter((p) => tria.includes(p.tipus)).map((p) => p.frase)} />}
        {error && <Avis>{error}</Avis>}
        <div className="flex flex-wrap gap-2.5">
          {pas > 1 && <Boto className="min-h-12 px-5" disabled={ocupat} onClick={() => { setPas(pas - 1); setError('') }}>Enrere</Boto>}
          {pas < 3 ? <Boto estil="ple" className="min-h-12 px-7" disabled={ocupat || !nom.trim() || !(connectada ? adreca.trim() : foto)} onClick={continua}>{ocupat ? 'Un moment…' : 'Continua'}</Boto>
            : <Boto estil="ple" className="min-h-12" onClick={() => navega(`/cameres/${id}`)}>Acaba i dibuixa les zones</Boto>}
          <Boto className="ml-auto min-h-12" disabled={ocupat} onClick={cancella}>Cancel·la</Boto>
        </div>
      </div>
    </div>
  )
}

/** L'últim pas: què trobaria a la foto del lloc. */
function Comprova({ id, frases }: { id: number; frases: string[] }) {
  const { nom } = useCataleg()
  const { dades: camera, error } = useDades<Camera>(`/cameres/${id}`, (c) => (!c || c.foto.estat === 'pendent' || (c.directe && c.foto.estat === 'cap') ? 1000 : null))
  const [objectes, setObjectes] = useState<ObjecteProvat[] | null>(null), [falla, setFalla] = useState('')
  useEffect(() => {
    if (camera?.foto.estat !== 'feta') return
    demana<{ objectes: ObjecteProvat[] }>(`/cameres/${id}/prova`, { metode: 'POST', dades: camera.filtres })
      .then((r) => setObjectes(r.objectes.filter((o) => o.ara.grup !== 'descartat')), (e) => setFalla(`${missatge(e)}.`))
  }, [camera, id])

  if (error || falla || camera?.foto.estat === 'fallada') return <Avis>{falla || (error ? `${error.message}.` : `La foto no serveix: ${camera?.foto.error}. Torna enrere i tria'n una altra.`)}</Avis>
  const src = camera && fotoCamera(camera)
  if (camera?.directe && camera.foto.estat === 'cap') return <>
    {camera.connexio?.error && <Avis>{camera.connexio.error[0]!.toUpperCase() + camera.connexio.error.slice(1)}. Es torna a provar sol; si l'adreça no és bona, torna enrere i canvia-la.</Avis>}
    <p role="status" className="caixa p-7">{camera.connexio?.estat === 'connectada' ? "Connectada. S'està esperant la primera imatge: triga prop de mig minut." : "S'està connectant amb la càmera…"} Pots acabar ara i dibuixar les zones quan arribi.</p>
  </>
  if (!src || !objectes || !camera.foto.mida) return <p role="status" className="caixa p-7">S'està mirant la foto. El primer cop triga més, perquè s'han de carregar els models.</p>
  return (
    <section className="caixa overflow-hidden">
      <div className="relative" style={{ aspectRatio: `${camera.foto.mida[0]} / ${camera.foto.mida[1]}` }}>
        <img src={src} alt="Prova amb la foto del lloc" className="absolute inset-0 h-full w-full" />
        {objectes.map(({ caixa: [x1, y1, x2, y2] }, k) => <span key={k} className="absolute rounded-[3px] border-2 border-white shadow-[0_0_0_1.5px_#0B58C2]"
          style={{ left: `${x1 * 100}%`, top: `${y1 * 100}%`, width: `${(x2 - x1) * 100}%`, height: `${(y2 - y1) * 100}%` }} />)}
      </div>
      <div className="flex flex-col gap-2.5 px-6 py-5">
        <h2 className="text-xl">{resum(objectes, nom)}</h2>
        {frases.length ? <ul className="list-disc pl-5 text-gris">{frases.map((f) => <li key={f}>{f}</li>)}</ul> : <p className="text-cua">No has triat res: aquesta càmera no miraria res.</p>}
      </div>
    </section>
  )
}

function resum(objectes: ObjecteProvat[], nom: (e: string) => string): string {
  if (!objectes.length) return 'En aquesta foto no troba res del que has triat'
  const comptes = new Map<string, number>()
  for (const o of objectes) { const que = o.especie ? nom(o.especie) : NOMS_TIPUS[o.tipus].un; comptes.set(que, (comptes.get(que) ?? 0) + 1) }
  const avisen = objectes.filter((o) => o.ara.grup === 'avis').length
  const que = new Intl.ListFormat('ca').format([...comptes].map(([text, n]) => `${text}${n > 1 ? ` (${n})` : ''}`))
  return `En aquesta foto troba ${que}. ${avisen ? `${quants(avisen, 'avisaria', 'avisarien')}` : 'No avisaria'}`
}
