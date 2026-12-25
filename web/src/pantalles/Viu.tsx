import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router'
import { demana, missatge, type Camera, type Mena, type Vist } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { ZonesDe } from '../configurador/Zones.tsx'
import { useDades } from '../dades.ts'
import { descriu, grupDeVist, GRUPS, GRUPS_ANIMALS, type Grup } from '../grups.ts'
import { PAGINA } from '../marc.tsx'
import { useSessio } from '../sessio.ts'
import { MENES, queEnFan, queEs, segurQue as segur } from '../text.ts'
import { Avis, Boto, Capcalera, Enllac, Etiqueta, Punt } from '../ui.tsx'
import { AfegeixPropi, type Presa } from './AfegeixPropi.tsx'
import { Detall } from './Detall.tsx'

const COSTAT = 1280 // més gran només faria anar més a poc a poc
const espera = (ms: number) => new Promise((r) => setTimeout(r, ms))

function perQueNo(e: unknown): string {
  const nom = e instanceof DOMException ? e.name : ''
  if (nom === 'NotAllowedError') return "El navegador no té permís per fer servir la càmera. Dona-l'hi a la configuració d'aquest lloc web."
  if (nom === 'NotFoundError' || nom === 'OverconstrainedError') return 'Aquest aparell no té cap càmera.'
  if (nom === 'NotReadableError') return "Una altra aplicació fa servir la càmera. Tanca-la i torna-ho a provar."
  return `No s'ha pogut obrir la càmera: ${missatge(e)}.`
}

/** Reconèixer el que té al davant la càmera d'aquest aparell (RF-29). Només se'n desa la foto del que s'afegeix (RF-36) o es posa a la col·lecció (RF-37). */
export function Viu() {
  const video = useRef<HTMLVideoElement>(null)
  const [mirant, setMirant] = useState(false), [davant, setDavant] = useState(false), [busca, setBusca] = useState('')
  const [vistos, setVistos] = useState<Vist[] | null>(null), [mida, setMida] = useState<[number, number]>([4, 3])
  const [error, setError] = useState(''), [ritme, setRitme] = useState(0), [llum, setLlum] = useState<boolean | null>(null) // null: no en té
  const [parametres, setParametres] = useSearchParams(), convidat = useSessio()?.convidat, { dades: cameres, refresca: refrescaCameres } = useDades<Camera[]>(convidat ? null : '/cameres')
  const camera = cameres?.find((c) => String(c.id) === parametres.get('camera'))
  const que = camera ? `camera=${camera.id}` : busca, pista = useRef<MediaStreamTrack | null>(null), demanat = useRef(que)
  const { nom: anomena, fitxa } = useCataleg(), lloc = camera?.filtres.lloc ?? 'ebre'
  const [amagats, setAmagats] = useState<ReadonlySet<Grup>>(new Set()), [viuen, setViuen] = useState('')
  const [mena, setMena] = useState<MenaVista | ''>(''), [tocat, setTocat] = useState<Vist | null>(null), [nova, setNova] = useState<{ presa: Presa; mena: Mena } | null>(null), [fet, setFet] = useState('')
  // Mentre es mira o s'afegeix una cosa, la imatge s'atura: la que s'ha tocat no ha de fugir.
  const imatge = useRef<Blob | null>(null), aturada = useRef(false)
  aturada.current = !!tocat || !!nova
  const grup = (o: Vist): Grup => grupDeVist(o, segur(o), o.especie ? fitxa(o.especie) : undefined, lloc)
  const quants = new Map<Grup, number>()
  for (const o of vistos ?? []) quants.set(grup(o), (quants.get(grup(o)) ?? 0) + 1)
  const compta = (m: MenaVista) => vistos?.filter((o) => o.mena === m).length ?? 0
  const veu = vistos?.filter((o) => (!mena || o.mena === mena) && (o.mena !== 'animal' || (!amagats.has(grup(o)) && (!viuen || (segur(o) && fitxa(o.especie!)?.social === viuen)))))
  const afegeix = (o?: Vist) => {
    if (!imatge.current) return
    setTocat(null)
    setNova({ presa: { imatge: imatge.current, tros: o?.caixa ?? [0, 0, 1, 1] }, mena: o && o.mena !== 'persona' ? o.mena : 'objecte' })
  }
  const canviaGrup = (g: Grup) => setAmagats((abans) => { const ara = new Set(abans); if (!ara.delete(g)) ara.add(g); return ara })
  useEffect(() => { demanat.current = que }, [que])

  useEffect(() => {
    if (!mirant) return
    const talla = new AbortController(), plega = () => talla.signal.aborted
    let flux: MediaStream | null = null, pantalla: { release: () => Promise<void> } | null = null
    const mira = async () => {
      const v = video.current!, llenc = document.createElement('canvas'), pinzell = llenc.getContext('2d')!
      while (!plega()) {
        if (document.hidden || aturada.current || v.readyState < 2) { await espera(300); continue }
        const abans = performance.now(), demano = demanat.current, escala = Math.min(1, COSTAT / Math.max(v.videoWidth, v.videoHeight))
        llenc.width = Math.round(v.videoWidth * escala)
        llenc.height = Math.round(v.videoHeight * escala)
        pinzell.drawImage(v, 0, 0, llenc.width, llenc.height)
        const cos = await new Promise<Blob | null>((r) => llenc.toBlob(r, 'image/jpeg', 0.8))
        try {
          const { objectes } = await demana<{ objectes: Vist[] }>(`/viu?${demano}`, { metode: 'POST', cos: cos!, senyal: talla.signal })
          if (demano !== demanat.current || aturada.current) continue // mentrestant s'han canviat les regles, o s'ha tocat alguna cosa
          imatge.current = cos
          setMida([llenc.width, llenc.height])
          setVistos(objectes)
          setRitme((r) => r * 0.7 + 0.3 * 1000 / (performance.now() - abans))
          setError('')
        } catch (e) {
          if (plega()) return
          setError(`${missatge(e)}. Es torna a provar sol.`)
          await espera(2000)
        }
      }
    }
    void (async () => {
      try {
        if (!navigator.mediaDevices) throw new Error("cal entrar per l'adreça que comença per https://")
        flux = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: davant ? 'user' : 'environment', width: { ideal: 1920 }, height: { ideal: 1080 } } })
        if (plega()) { flux.getTracks().forEach((t) => t.stop()); return }
        pista.current = flux.getVideoTracks()[0]!
        setLlum('torch' in (pista.current.getCapabilities?.() ?? {}) ? false : null)
        pista.current.onended = () => { setError('La càmera s\'ha aturat.'); setMirant(false) }
        video.current!.srcObject = flux
        await video.current!.play()
        pantalla = await navigator.wakeLock?.request('screen').catch(() => null) ?? null // que no s'apagui sola
        if (plega()) { void pantalla?.release(); return }
        await mira()
      } catch (e) {
        if (!plega()) { setError(perQueNo(e)); setMirant(false) }
      }
    })()
    return () => {
      talla.abort()
      flux?.getTracks().forEach((t) => { t.onended = null; t.stop() })
      void pantalla?.release()
      setVistos(null)
      setRitme(0)
      imatge.current = null
    }
  }, [mirant, davant])

  const canviaLlum = async () => {
    try { await pista.current!.applyConstraints({ advanced: [{ torch: !llum } as MediaTrackConstraintSet] }); setLlum(!llum) } catch { setLlum(null) }
  }
  return (
    <div className={PAGINA}>
      <title>Prova en viu · Fauna del Delta</title>
      <Capcalera titol="Prova en viu" sota="Reconeix el que té al davant la càmera d'aquest aparell. No s'avisa ningú, i només es desa la foto d'una cosa si ho demanes." />
      {error && <Avis>{error}</Avis>}
      {fet && <p role="status" className="rounded-lg bg-be-clar px-4 py-3 text-be">{fet}</p>}
      <div className="flex flex-wrap items-center gap-2">
        <Boto estil={mirant ? 'buit' : 'ple'} onClick={() => { setError(''); setMirant(!mirant) }}>{mirant ? 'Atura' : 'Engega la càmera'}</Boto>
        {mirant && <Boto onClick={() => setDavant(!davant)}>Canvia de càmera</Boto>}
        {mirant && llum !== null && <Boto aria-pressed={llum} onClick={canviaLlum}>{llum ? 'Apaga el llum' : 'Encén el llum'}</Boto>}
        {mirant && vistos && <Boto icona="mes" onClick={() => afegeix()}>Afegeix una cosa nova</Boto>}
        {!mirant && <Enllac a="/colleccio">La meva col·lecció</Enllac>}
        {!mirant && !convidat && <Enllac a="/afegits">El que heu afegit</Enllac>}
      </div>
      <div className={mirant ? 'flex flex-col gap-4 lg:flex-row' : 'hidden'}>
        <div className="relative self-center overflow-hidden rounded-xl bg-tinta lg:flex-[2]" style={{ aspectRatio: mida.join('/'), maxHeight: '68dvh', maxWidth: '100%' }}>
          <video ref={video} muted playsInline className="h-full w-full" onResize={(e) => { const v = e.currentTarget; if (v.videoWidth) setMida([v.videoWidth, v.videoHeight]) }} />
          {camera && <ZonesDe filtres={camera.filtres} />}
          {veu?.map((o, i) => <Caixa key={i} vist={o} nom={queEs(o, anomena)} grup={grup(o)} />)}
          {!vistos && <p role="status" className="absolute inset-x-3 bottom-3 rounded-lg bg-tinta/85 px-3 py-2 text-sm text-white">Engegant. El primer cop triga prop de mig minut, perquè es carreguen els models…</p>}
        </div>
        <section aria-label="El que es veu" className="caixa flex flex-col gap-2 px-5 py-4 lg:flex-1">
          <div className="flex items-baseline justify-between gap-2"><h2 className="text-base font-semibold">El que es veu</h2>{ritme > 0 && <span className="text-sm text-gris">{ritme < 1 ? 'Menys d\'una imatge' : `${Math.round(ritme)} ${Math.round(ritme) === 1 ? 'imatge' : 'imatges'}`} per segon</span>}</div>
          {veu?.length ? A_PART.map(([m, titol]) => veu.some((o) => o.mena === m) && <div key={m}><h3 className="mt-1 text-sm tracking-normal text-gris">{titol}</h3><ul>{veu.filter((o) => o.mena === m).map((o, i) => (
            <li key={i} className="relative flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-linia py-1.5 first:border-t-0"><Punt grup={grup(o)} />
              <button type="button" onClick={() => setTocat(o)} className={`min-h-9 flex-1 text-left underline-offset-2 after:absolute after:inset-0 hover:underline ${avisa(o) ? 'font-semibold text-avis' : 'text-accent'}`}>{queEs(o, anomena)}</button>
              <span className="text-gris tabular-nums">{Math.round(100 * (o.seguretat ?? o.confianca))} %</span>
              {o.especie && <span className="w-full text-sm text-gris">{segur(o) ? descriu(fitxa(o.especie), lloc) || 'No en sabem res més.' : 'No es veu prou bé per dir de quin grup és.'}</span>}
              {!camera && o.descripcio && <span className="w-full text-sm text-gris">{o.descripcio}</span>}
              {camera && <span className="w-full text-sm"><Regla vist={o} /></span>}</li>))}</ul></div>) : vistos && <p className="text-gris">{vistos.length ? 'El que es veu és d\'una mena o d\'un grup que has amagat.' : 'Res que conegui.'}</p>}
          {!!veu?.length && <p className="text-sm text-gris">Toca un nom per veure'n la fitxa o dir que no és això.</p>}
        </section>
      </div>
      {mirant && (
        <div className="flex flex-col gap-3">
          <div role="group" aria-label="Què s'ensenya" className="segment self-start max-w-full flex-wrap">{([['', 'Tot'], ...A_PART] as [MenaVista | '', string][]).map(([m, text]) => (
            <button key={m} type="button" aria-pressed={mena === m} onClick={() => setMena(m)} className="px-3!">{text}{m && compta(m) > 0 && <b className="ml-1.5 tabular-nums">{compta(m)}</b>}</button>))}</div>
          {(mena === '' || mena === 'animal') && <>
          <div role="group" aria-label="Quins grups d'animals s'ensenyen" className="flex flex-wrap gap-2">
            {GRUPS_ANIMALS.map((g) => (
              <button key={g} type="button" aria-pressed={!amagats.has(g)} onClick={() => canviaGrup(g)}
                className={`inline-flex min-h-9 items-center gap-2 rounded-full border px-3 text-sm ${amagats.has(g) ? 'border-dashed border-camp text-gris line-through' : 'border-camp bg-white'}`}>
                <Punt grup={g} />{GRUPS[g][0]}{!!quants.get(g) && <b className="tabular-nums">{quants.get(g)}</b>}</button>))}
          </div>
          <p className="text-sm text-gris">Toca un grup d'animals per amagar-lo o tornar-lo a ensenyar. {lloc === 'ebre' ? "Les èpoques són les del delta de l'Ebre." : 'Les èpoques només les sabem del delta de l\'Ebre: aquí es diu si és autòctona o no.'}</p>
          <label className="etiqueta-camp self-start">Com viu
            <select className="camp mt-1" value={viuen} onChange={(e) => setViuen(e.target.value)}>
              <option value="">Tant és</option><option value="gregària">Gregàries: van en grup</option><option value="en parella">En parella</option><option value="solitària">Solitàries</option>
            </select></label></>}
        </div>
      )}
      {!!cameres?.length && (
        <div className="flex flex-wrap items-end gap-2">
          <label className="etiqueta-camp max-w-full">Regles
            <select className="camp mt-1" value={camera?.id ?? ''} onChange={(e) => { setVistos(mirant ? [] : null); setParametres(e.target.value ? { camera: e.target.value } : {}, { replace: true }) }}>
              <option value="">Cap: digues tot el que vegis</option>
              {cameres.map((c) => <option key={c.id} value={c.id}>Les de {c.nom}</option>)}
            </select></label>
          {camera && <Enllac a={`/cameres/${camera.id}`}>Canvia les regles</Enllac>}
        </div>
      )}
      {!camera && (
        <label className="etiqueta-camp self-start max-w-full">Què busca
          <select className="camp mt-1" value={busca} onChange={(e) => { setVistos(mirant ? [] : null); setBusca(e.target.value) }}>
            <option value="">El més corrent, ràpid</option>
            <optgroup label="Animals"><option value="animals=true">També qualsevol animal</option></optgroup>
            <optgroup label="Objectes i plantes">
              <option value="coses=propis">També els objectes que heu afegit</option>
              <option value="coses=roba">També roba i complements</option>
              <option value="coses=eines">També eines</option>
              <option value="coses=cuina">També coses de la cuina</option>
              <option value="coses=casa">També coses de casa</option>
              <option value="coses=taula">També coses d'escriptori i aparells</option>
              <option value="coses=exterior">També plantes i coses del carrer</option>
              {!convidat && <option value="coses=tot">Totes les coses, molt més lent</option>}
            </optgroup>
          </select></label>
      )}
      {camera && <p className="max-w-150 text-sm text-gris">Es veu què en faria {camera.nom} ara mateix, sense avisar ningú. Les zones es posen sobre la imatge d'aquest aparell. {comprova(camera)}</p>}
      {!mirant && !camera && <p className="max-w-150 text-gris">Coneix persones, vehicles, mobles i altres coses corrents. Dels ocells en diu l'espècie, entre les del Delta. Per a granotes, tortugues o rates, tria «També qualsevol animal».</p>}
      {tocat && <Detall vist={tocat} presa={imatge.current && { imatge: imatge.current, tros: tocat.caixa }} lloc={lloc} cameres={cameres} camera={camera} onCanvi={refrescaCameres} onNoHoEs={() => afegeix(tocat)} onTanca={() => setTocat(null)} />}
      {nova && <AfegeixPropi {...nova} convidat={!!convidat} onTanca={() => setNova(null)} onFet={(p) => {
        setNova(null)
        setFet(!p.acceptat ? `Gràcies. «${p.nom}» es buscarà quan l'acceptin.` : `«${p.nom}» ja està afegit. ${SEGUENT(p, !!camera)}`)
        if (p.acceptat && p.mena === 'objecte' && p.cerca && !camera) setBusca('coses=propis')
      }} />}
    </div>
  )
}

type MenaVista = Vist['mena']
const A_PART: [MenaVista, string][] = [['animal', MENES.animal.molts], ['planta', MENES.planta.molts], ['objecte', MENES.objecte.molts], ['persona', 'Persones']]
/** Què falta perquè es reconegui el que s'acaba d'afegir. */
const SEGUENT = ({ mena, cerca }: { mena: Mena; cerca: string }, ambCamera: boolean) => mena === 'planta' ? 'Queda apuntada: de moment les plantes no es reconeixen.'
  : !cerca ? `Perquè es busqui, falta el nom ${mena === 'animal' ? 'científic' : 'en anglès'}: es pot posar a «El que heu afegit».`
    : mena === 'animal' ? "A partir d'ara es pot reconèixer. Si no és un ocell, tria «També qualsevol animal»." : ambCamera ? 'Es busca quan no hi ha cap càmera triada: les regles de les càmeres encara no el miren.' : "A partir d'ara es busca."
const avisa = (o: Vist) => (o.regla ? o.regla.grup === 'avis' : o.vigilada && o.seguretat! >= 0.7)

/** El que no es pot comprovar d'una imatge sola. */
function comprova({ filtres: { objectes, linia } }: Camera): string {
  const falta = [Object.values(objectes).some((r) => r.segons_minims > 0) && 'els segons mínims', linia.length > 0 && 'la línia'].filter(Boolean)
  return falta.length ? `No s'hi comprova ${falta.join(' ni ')}: cal un vídeo.` : ''
}

function Regla({ vist }: { vist: Vist }) {
  const { text, to } = queEnFan(vist.regla)
  return to === 'neutre' ? <span className="text-gris">{text}</span> : <Etiqueta to={to}>{text}</Etiqueta>
}

/** El color diu de quin grup és. Si avisaria, la vora és doble; si les regles no el compten, discontínua. */
function Caixa({ vist, nom, grup }: { vist: Vist; nom: string; grup: Grup }) {
  const { caixa: [x1, y1, x2, y2], regla } = vist, p = (n: number) => `${100 * n}%`, [, color, lletra] = GRUPS[grup]
  const vora = avisa(vist) ? 'border-[6px] border-double' : regla?.grup === 'descartat' ? 'border-2 border-dashed' : 'border-3'
  return (
    <div aria-hidden className={`absolute rounded ${vora}`} style={{ borderColor: color, left: p(x1), top: p(y1), width: p(x2 - x1), height: p(y2 - y1), boxShadow: '0 0 0 1px rgb(0 0 0 / .5)' }}>
      <span className={`absolute left-0 max-w-60 truncate rounded px-1.5 py-0.5 text-[13px] font-semibold ${y1 > 0.06 ? '-top-6' : 'top-0'}`} style={{ background: color, color: lletra }}>{nom}</span>
    </div>
  )
}
