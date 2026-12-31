import { useEffect, useRef, useState, type ChangeEvent } from 'react'
import { useSearchParams } from 'react-router'
import { demana, ErrorApi, missatge, type Camera, type Mena, type Mida as MidaAu, type Vist, type VistMeu } from '../api.ts'
import { deDarrere, menysPixels, obre, type Objectiu } from '../camera.ts'
import { useCataleg } from '../cataleg.tsx'
import { ZonesDe } from '../configurador/Zones.tsx'
import { useDades } from '../dades.ts'
import { Descobriments, massaPetit, senseFons, type Mida } from '../descobriments.ts'
import { descriu, grupDeVist, GRUPS, GRUPS_ANIMALS, teHabit, type Grup, type Habit } from '../grups.ts'
import { PAGINA } from '../marc.tsx'
import { Noms } from '../noms.ts'
import { curt, frase, Plomatges } from '../plomatge.ts'
import { fesRafega, onMira } from '../rafega.ts'
import { AMPLADA, hiEs, Rastre } from '../rastre.ts'
import { useSessio } from '../sessio.ts'
import { entreQuines, queEnFan, queEs, quiCanta, segurQue as segur } from '../text.ts'
import { ajunta, ALT, AMPLE, grisos, haCanviat, type Passada } from '../torns.ts'
import { canvia, classeDe, CLASSES, D_ENTRADA, TOTES, TOTS, tornsDe, type Classe } from '../tria.ts'
import { Lent, limita, PAS, retall } from '../zoom.ts'
import { Avis, Boto, Capcalera, Enllac, Etiqueta, Punt, TriaHabit, TriaMida } from '../ui.tsx'
import { CADA, comprimeix, enMB, LENTA as XARXA_LENTA, Paciencia } from '../xarxa.ts'
import { AfegeixPropi, enviaTros, type Presa } from './AfegeixPropi.tsx'
import { cami } from './Colleccio.tsx'
import { Detall } from './Detall.tsx'
import { FotoTelefon, type Fotos } from './FotoTelefon.tsx'
import { Orella } from './Orella.tsx'
import { avisa, Requadres, type VistAqui } from './Requadres.tsx'

const DESA_SOL = 'desa-descobriments', ESTALVI = 'estalvia-dades', ENSENYA = 2 // dels nous, els últims: que no empenyin massa la imatge
const COSTAT = 1280 // més gran només faria anar més a poc a poc
const MIDA = new Intl.NumberFormat('ca', { maximumFractionDigits: 1 })
const LENTA = 20, PROVA = 3 // si en aquests segons no arriba a tantes imatges, es demanen menys píxels
/** Es reconeixen dues imatges alhora: mentre una es mira, l'altra viatja. Els convidats, una, que es reparteixen el lloc. */
const ALHORA = 2
const espera = (ms: number) => new Promise((r) => setTimeout(r, ms))

function perQueNo(e: unknown): string {
  const nom = e instanceof DOMException ? e.name : ''
  if (nom === 'NotAllowedError') return "El navegador no té permís per fer servir la càmera. Dona-l'hi a la configuració d'aquest lloc web."
  if (nom === 'NotFoundError' || nom === 'OverconstrainedError') return 'Aquest aparell no té cap càmera.'
  if (nom === 'NotReadableError') return "Una altra aplicació fa servir la càmera. Tanca-la i torna-ho a provar."
  return `No s'ha pogut obrir la càmera: ${missatge(e)}.`
}

/** Reconèixer el que té al davant la càmera d'aquest aparell (RF-29). Només se'n desa la foto del que s'afegeix (RF-36) o va a la col·lecció (RF-37 i RF-40). */
export function Viu() {
  const video = useRef<HTMLVideoElement>(null)
  const [mirant, setMirant] = useState(false), [davant, setDavant] = useState(false), [tria, setTria] = useState<ReadonlySet<Classe>>(new Set(D_ENTRADA)), [objectes, setObjectes] = useState(TOTS)
  const [vistos, setVistos] = useState<VistAqui[] | null>(null), [mida, setMida] = useState<[number, number]>([4, 3])
  const [error, setError] = useState(''), [ritme, setRitme] = useState(0), [llum, setLlum] = useState<boolean | null>(null) // null: no en té
  const [parametres, setParametres] = useSearchParams(), convidat = useSessio()?.convidat, { dades: cameres, refresca: refrescaCameres } = useDades<Camera[]>(convidat ? null : '/cameres')
  const camera = cameres?.find((c) => String(c.id) === parametres.get('camera'))
  const que = camera ? `camera=${camera.id}` : tornsDe(tria, objectes).join(' '), // si no canvia, no cal tornar a començar
    triades = useRef(tria), lent = useRef<Lent | null>(null), demanat = useRef(que)
  const { nom: anomena, fitxa } = useCataleg(), lloc = camera?.filtres.lloc ?? 'ebre'
  const [amagats, setAmagats] = useState<ReadonlySet<Grup>>(new Set()), [viuen, setViuen] = useState(''), [midaAu, setMidaAu] = useState<MidaAu | ''>(''), [habit, setHabit] = useState<Habit | ''>('')
  const [tocat, setTocat] = useState<VistAqui | null>(null), [nova, setNova] = useState<{ presa: Presa; mena: Mena } | null>(null), [fet, setFet] = useState('')
  // Mentre es mira o s'afegeix una cosa, la imatge s'atura: la que s'ha tocat no ha de fugir.
  const imatge = useRef<Blob | null>(null), aturada = useRef(false)
  triades.current = camera ? new Set(TOTES) : tria // les regles d'una càmera ja diuen què miren
  // El que s'envia és el que es veu: amb zoom, només el tros del mig, que així no perd detall quan s'encongeix.
  const [zoom, setZoom] = useState(1), [posada, setPosada] = useState(1), [feta, setFeta] = useState<Mida>([COSTAT, COSTAT]), volgut = useRef(1), marc = useRef<HTMLDivElement>(null)
  const rastre = useRef(new Rastre<Presa>()), [fluid, setFluid] = useState(0), [triga, setTriga] = useState<[number, number] | null>(null)
  const [estalvi, setEstalvi] = useState(() => localStorage.getItem(ESTALVI) === 'si'), estalvia = useRef(estalvi), [enviat, setEnviat] = useState(0)
  estalvia.current = estalvi
  const [objectius, setObjectius] = useState<Objectiu[]>([]), [objectiu, setObjectiu] = useState(''), [foto, setFoto] = useState<Fotos | null>(null), [fent, setFent] = useState(false), tornaHi = useRef(false)
  aturada.current = !!tocat || !!nova || !!foto || fent
  const posaZoom = (z: number) => {
    volgut.current = limita(z, lent.current?.maxim ?? 1)
    setZoom(volgut.current)
    void lent.current?.mou(volgut.current)
  }
  const grup = (o: Vist): Grup => grupDeVist(o, segur(o), o.especie ? fitxa(o.especie) : undefined, lloc)
  const quants = new Map<Grup, number>()
  const volen = vistos && senseFons(vistos).filter((o) => triades.current.has(classeDe(o)))
  for (const o of volen ?? []) quants.set(grup(o), (quants.get(grup(o)) ?? 0) + 1)
  const veu = volen?.filter((o) => o.mena !== 'animal' || (!amagats.has(grup(o)) && (!viuen || (segur(o) && fitxa(o.especie!)?.social === viuen)) && (!midaAu || (segur(o) && fitxa(o.especie!)?.mida === midaAu)) && (!habit || (segur(o) && teHabit(fitxa(o.especie!), habit)))))
  const [escolta, setEscolta] = useState(false), [sents, setSents] = useState<ReadonlySet<string>>(new Set()), [sord, setSord] = useState('')
  const afegeix = (o?: VistAqui) => {
    const presa = o?.presa ?? (imatge.current && { imatge: imatge.current, tros: [0, 0, 1, 1] })
    if (!presa) return
    setTocat(null)
    torna() // si era d'una foto, es tanca
    setNova({ presa, mena: o && o.mena !== 'persona' ? o.mena : 'objecte' })
  }
  const descobriments = useRef(new Descobriments()), cua = useRef(Promise.resolve()), meva = useRef<Map<string, boolean> | null>(null) // si en té foto
  const { dades: tinc, refresca: refrescaTinc } = useDades<VistMeu[]>('/colleccio', (d) => (d ? null : 5000))
  const [sol, setSol] = useState(() => localStorage.getItem(DESA_SOL) !== 'no'), desaSol = useRef(sol), [nous, setNous] = useState<string[]>([]), [falla, setFalla] = useState('') // error, amb cada imatge bona s'esborra
  desaSol.current = sol
  useEffect(() => { if (tinc) meva.current = new Map(tinc.map((v) => [v.especie, v.versio > 0])) }, [tinc])
  /** Un darrere l'altre: si un convidat en desés dos alhora per primer cop, li sortirien dues col·leccions. */
  const fesCua = (que: () => Promise<void>) => { cua.current = cua.current.then(que) }
  const descobreix = (objectes: Vist[], foto: Blob, mida: Mida) => {
    if (!desaSol.current || !meva.current) return
    for (const { especie, caixa } of descobriments.current.mira(objectes, performance.now(), mida)) fesCua(async () => {
      const abans = meva.current!.get(especie!)
      try {
        await demana(cami(especie!), { metode: 'PUT' })
        if (abans === undefined) {
          meva.current!.set(especie!, false)
          setNous((n) => [especie!, ...n])
        }
        if (!abans) {
          await enviaTros(`${cami(especie!)}/foto`, 'PUT', { imatge: foto, tros: caixa })
          meva.current!.set(especie!, true)
        }
      } catch (e) {
        const codi = e instanceof ErrorApi ? e.codi : 0
        if (codi === 409) { setSol(false); setFalla(`No es pot desar res més a la teva col·lecció: ${missatge(e)}.`) } // és plena
        else if (codi !== 404) descobriments.current.torna(especie!, performance.now())
      }
    })
  }
  const noHoEs = (especie: string) => {
    descobriments.current.treu(especie)
    setFalla('')
    setNous((n) => n.filter((e) => e !== especie))
    fesCua(async () => {
      try {
        await demana(cami(especie), { metode: 'DELETE' })
        meva.current?.delete(especie)
      } catch (e) { setNous((n) => [especie, ...n]); setFalla(`No s'ha pogut treure: ${missatge(e)}.`) }
    })
  }
  const canviaGrup = (g: Grup) => setAmagats((abans) => { const ara = new Set(abans); if (!ara.delete(g)) ara.add(g); return ara })
  useEffect(() => { demanat.current = que }, [que])
  useEffect(() => { // amb dos dits; React no deixa aturar el zoom de la pàgina
    const m = marc.current!
    let inici: { dits: number; zoom: number } | null = null
    const separats = ({ touches: [a, b] }: TouchEvent) => Math.hypot(a!.clientX - b!.clientX, a!.clientY - b!.clientY)
    const comenca = (e: TouchEvent) => { inici = e.touches.length === 2 ? { dits: Math.max(1, separats(e)), zoom: volgut.current } : null }
    const mou = (e: TouchEvent) => {
      if (!inici || e.touches.length !== 2) return
      e.preventDefault()
      posaZoom(inici.zoom * separats(e) / inici.dits)
    }
    m.addEventListener('touchstart', comenca, { passive: true })
    m.addEventListener('touchmove', mou, { passive: false })
    m.addEventListener('touchend', comenca)
    return () => { m.removeEventListener('touchstart', comenca); m.removeEventListener('touchmove', mou); m.removeEventListener('touchend', comenca) }
  }, [])

  useEffect(() => {
    if (!mirant) return
    const talla = new AbortController(), plega = () => talla.signal.aborted
    let flux: MediaStream | null = null, pantalla: { release: () => Promise<void> } | null = null
    const r = rastre.current
    /** Cada imatge que arriba de la càmera, en petit: els requadres segueixen el que marquen. */
    const segueix = (v: HTMLVideoElement, pista: MediaStreamTrack) => {
      const gran = document.createElement('canvas').getContext('2d')!, petit = document.createElement('canvas').getContext('2d', { willReadFrequently: true })!
      let n = 0, des = performance.now(), lentes = 0, baixat = false
      const pas = () => {
        if (plega()) return
        if (v.videoWidth && lent.current) {
          const zoom = volgut.current, ampliat = retall(zoom, lent.current.posada), ample = v.videoWidth / ampliat, alt = v.videoHeight / ampliat, escala = AMPLADA / Math.max(ample, alt)
          const w = Math.round(ample * escala), h = Math.round(alt * escala)
          for (const { canvas } of [gran, petit]) if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h }
          gran.drawImage(v, (v.videoWidth - ample) / 2, (v.videoHeight - alt) / 2, ample, alt, 0, 0, w, h) // primer s'encongeix i després es llegeix: al revés, amb 4K, és massa lent
          petit.drawImage(gran.canvas, 0, 0)
          r.entra({ quan: performance.now(), zoom, ample: w, alt: h, punts: grisos(petit.getImageData(0, 0, w, h).data) })
          n++
        }
        const passat = performance.now() - des
        if (passat >= 1000) {
          const per_segon = document.hidden || passat > 3000 ? 0 : n * 1000 / passat
          setFluid(per_segon)
          lentes = per_segon && per_segon < LENTA ? lentes + 1 : 0
          if (lentes >= PROVA && !baixat && Math.max(v.videoWidth, v.videoHeight) > 1920) {
            baixat = true
            void menysPixels(pista).then(() => lent.current?.torna()).catch(() => {})
          }
          n = 0
          des = performance.now()
        }
        seguent()
      }
      const seguent = () => { if ('requestVideoFrameCallback' in v) v.requestVideoFrameCallback(pas); else requestAnimationFrame(pas) }
      seguent()
    }
    const passades = new Map<string, Passada<VistAqui>>(), plomatges = new Plomatges(), noms = new Noms()
    let torn = 0, zoomAbans = 1, demanava = '', feina = 0, posat = 0, ultima = -Infinity, dura = 0, arribada = 0
    const paciencia = new Paciencia()
    const mira = async (fils: number, fil: number) => {
      const v = video.current!, llenc = document.createElement('canvas'), pinzell = llenc.getContext('2d')!, petit = document.createElement('canvas').getContext('2d', { willReadFrequently: true })!
      petit.canvas.width = AMPLE
      petit.canvas.height = ALT
      while (!plega()) {
        if (document.hidden || aturada.current || v.readyState < 2) { await espera(300); continue }
        if (estalvia.current && fil) { await espera(300); continue } // n'hi ha prou amb una
        const falta = ultima + (estalvia.current ? CADA : dura / fils) - performance.now() // que no mirin totes dues la mateixa imatge
        if (falta > 5) { await espera(falta); continue }
        const abans = ultima = performance.now(), numero = ++feina, demano = demanat.current, ampliat = retall(volgut.current, lent.current!.posada), zoomAra = ampliat * lent.current!.posada
        const ample = v.videoWidth / ampliat, alt = v.videoHeight / ampliat, escala = Math.min(1, COSTAT / Math.max(ample, alt))
        llenc.width = Math.round(ample * escala)
        llenc.height = Math.round(alt * escala)
        pinzell.imageSmoothingQuality = 'high'
        pinzell.drawImage(v, (v.videoWidth - ample) / 2, (v.videoHeight - alt) / 2, ample, alt, 0, 0, llenc.width, llenc.height)
        petit.drawImage(llenc, 0, 0, AMPLE, ALT)
        const mesura: Mida = [llenc.width, llenc.height], enGrisos = grisos(petit.getImageData(0, 0, AMPLE, ALT).data), torns = demano.split(' '), seu = torns[torn++ % torns.length]!
        try {
          const cos = await comprimeix(llenc, estalvia.current)
          setEnviat((abans) => abans + cos.size)
          const { objectes: trobats, ms } = await demana<{ objectes: Vist[]; ms: number }>(`/viu?${seu}`, { metode: 'POST', cos, senyal: talla.signal, caduca: paciencia.caduca })
          paciencia.be()
          const ara = performance.now()
          dura = ara - abans
          if (demano !== demanat.current || aturada.current) continue // mentrestant s'han canviat les regles, o s'ha tocat alguna cosa
          if (numero < posat && torns.length === 1) continue // n'ha arribat abans una de més nova
          posat = Math.max(posat, numero)
          const objectes = noms.mira(trobats, ara)
          imatge.current = cos
          descobreix(objectes.filter((o) => triades.current.has(classeDe(o))), cos, mesura)
          setMida([v.videoWidth, v.videoHeight])
          setFeta(mesura)
          if (zoomAra !== zoomAbans || demano !== demanava) passades.clear() // el que es buscava, o la mida, ja és una altra
          zoomAbans = zoomAra
          demanava = demano
          for (const [clau, p] of passades) if (clau === seu || haCanviat(p.imatge, enGrisos)) passades.delete(clau)
          const nous = plomatges.mira(objectes, ara).map((o) => ({ ...o, presa: { imatge: cos, tros: o.caixa } })), onSon = (tots: VistAqui[]) => tots.map((o) => ({ ...o, caixa: r.on(o.presa) ?? o.caixa }))
          r.comenca(nous.map((o) => [o.presa, o.caixa]), abans, zoomAra)
          const tots = ajunta(onSon(nous), [...passades.values()].map((p) => onSon(p.vistos).filter((o) => hiEs(o.caixa))))
          if (torns.length > 1) passades.set(seu, { vistos: nous, imatge: enGrisos })
          r.queda(new Set([tots, ...[...passades.values()].map((p) => p.vistos)].flat().map((o) => o.presa)))
          setVistos(tots)
          setTriga([dura, ms])
          if (arribada) { const cada = Math.max(1, ara - arribada); setRitme((abans) => abans * 0.7 + 0.3 * 1000 / cada) }
          arribada = ara
          setError('')
        } catch (e) {
          if (plega()) return
          paciencia.malament()
          setError(`${missatge(e)}. Es torna a provar sol.`)
          await espera(2000)
        }
      }
    }
    void (async () => {
      try {
        if (!navigator.mediaDevices) throw new Error("cal entrar per l'adreça que comença per https://")
        flux = await obre(davant, davant ? '' : objectiu)
        if (plega()) { flux.getTracks().forEach((t) => t.stop()); return }
        const pista = flux.getVideoTracks()[0]!, seva = new Lent(pista, () => { if (lent.current === seva) { setPosada(seva.posada); posaZoom(volgut.current) } })
        lent.current = seva
        setLlum(seva.teLlum ? false : null)
        pista.onended = () => { setError('La càmera s\'ha aturat.'); setMirant(false) }
        video.current!.srcObject = flux
        await video.current!.play()
        seva.fa(video.current!.videoWidth, video.current!.videoHeight)
        setObjectius(deDarrere(await navigator.mediaDevices.enumerateDevices().catch(() => []))) // abans de tenir permís no en diu els noms
        pantalla = await navigator.wakeLock?.request('screen').catch(() => null) ?? null // que no s'apagui sola
        if (plega()) { void pantalla?.release(); return }
        segueix(video.current!, pista)
        await Promise.all(Array.from({ length: convidat ? 1 : ALHORA }, (_, i, fils = convidat ? 1 : ALHORA) => espera(i).then(() => mira(fils, i))))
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
      setFluid(0)
      setTriga(null)
      r.buida()
      lent.current = null
      posaZoom(1)
      setPosada(1)
      imatge.current = null
    }
  }, [mirant, davant, objectiu])

  const posaEstalvi = (si: boolean) => { setEstalvi(si); localStorage.setItem(ESTALVI, si ? 'si' : 'no') }
  const canviaLlum = async () => {
    try { await lent.current!.encen(!llum); setLlum(!llum) } catch { setLlum(null) }
  }
  /** Mentre la càmera del telèfon és oberta, la d'aquí s'ha de deixar anar: no n'hi pot haver dues. */
  const deixaCamera = () => { if (mirant) { tornaHi.current = true; setMirant(false) } }
  const torna = () => { setFoto(null); if (tornaHi.current) { tornaHi.current = false; setMirant(true) } }
  const rep = (e: ChangeEvent<HTMLInputElement>) => { setError(''); const f = e.target.files?.[0]; setFoto(f ? { fotos: [f], millor: 0, feta: false } : null); e.target.value = '' }
  /** Una foto d'aquí mateix, sense esperar cap altra aplicació: l'animal potser ja no hi seria (RF-53). */
  const fesFoto = async () => {
    const v = video.current!
    if (fent || !lent.current || v.readyState < 2) return
    setFent(true)
    setError('')
    try {
      const animals = (vistos ?? []).filter((o) => o.mena === 'animal').map((o) => rastre.current.on(o.presa) ?? o.caixa)
      setFoto({ ...await fesRafega(v, retall(volgut.current, lent.current.posada), onMira(animals)), feta: true })
    } catch (e) { setError(`${missatge(e)}.`) }
    setFent(false)
  }
  const cancela = useRef(torna)
  cancela.current = torna
  const entrada = useRef<HTMLInputElement>(null)
  useEffect(() => { // React no avisa si es tanca la càmera del telèfon sense fer cap foto
    const e = entrada.current!, plega = () => cancela.current()
    e.addEventListener('cancel', plega)
    return () => e.removeEventListener('cancel', plega)
  }, [])
  const nomDe = (o: Vist) => queEs(o, anomena) + curt(o), v = video.current
  return (
    <div className={PAGINA}>
      <title>Prova en viu · Fauna del Delta</title>
      <Capcalera titol="Prova en viu" sota="Reconeix el que té al davant la càmera d'aquest aparell, i els animals que sent el micròfon. No s'avisa ningú." />
      {error && <Avis>{error}</Avis>}
      {falla && <Avis>{falla}</Avis>}
      {sord && <Avis>{sord}</Avis>}
      {fet && <p role="status" className="rounded-lg bg-be-clar px-4 py-3 text-be">{fet}</p>}
      <div className="flex flex-wrap items-center gap-2">
        <Boto estil={mirant ? 'buit' : 'ple'} onClick={() => { setError(''); setMirant(!mirant) }}>{mirant ? 'Atura' : 'Engega la càmera'}</Boto>
        <Boto estil={escolta || mirant ? 'buit' : 'ple'} onClick={() => { setSord(''); setEscolta(!escolta) }}>{escolta ? "Deixa d'escoltar" : 'Escolta els animals'}</Boto>
        <Boto onClick={() => { deixaCamera(); entrada.current!.click() }}>Foto amb la càmera del telèfon</Boto>
        <input ref={entrada} type="file" accept="image/*" capture="environment" onChange={rep} className="hidden" aria-label="Foto amb la càmera del telèfon" />
        {mirant && <Boto onClick={() => setDavant(!davant)}>Canvia de càmera</Boto>}
        {mirant && !davant && objectius.length > 0 && <select aria-label="Objectiu" className="camp w-auto" value={objectiu || (video.current?.srcObject as MediaStream | null)?.getVideoTracks()[0]?.getSettings().deviceId || ''} onChange={(e) => setObjectiu(e.target.value)}>{objectius.map((o) => <option key={o.id} value={o.id}>{o.nom}</option>)}</select>}
        {mirant && llum !== null && <Boto aria-pressed={llum} onClick={canviaLlum}>{llum ? 'Apaga el llum' : 'Encén el llum'}</Boto>}
        {mirant && vistos && <Boto icona="mes" onClick={() => afegeix()}>Afegeix una cosa nova</Boto>}
        {!mirant && <Enllac a="/colleccio">La meva col·lecció</Enllac>}
        {!mirant && !convidat && <Enllac a="/afegits">El que heu afegit</Enllac>}
      </div>
      <div role="status" className={nous.length ? 'rounded-lg bg-be-clar px-4 py-2 text-be' : 'sr-only'}>{nous.length > 0 && <>
        <p className="py-1 font-semibold">Nou a la teva col·lecció</p>
        <ul>{nous.slice(0, ENSENYA).map((e) => <li key={e} className="flex flex-wrap items-center justify-between gap-2 py-1"><span>{anomena(e)}</span><Boto onClick={() => noHoEs(e)} aria-label={`No és ${anomena(e)}: treu-lo`}>No ho és, treu-lo</Boto></li>)}</ul>
        {nous.length > ENSENYA && <p className="py-1">I {nous.length - ENSENYA} més.</p>}</>}
      </div>
      <div className={mirant ? 'flex flex-col gap-4 lg:flex-row' : 'hidden'}>
        <div ref={marc} className="relative touch-pan-y self-center overflow-hidden rounded-xl bg-tinta lg:flex-[2]" style={{ aspectRatio: mida.join('/'), maxHeight: '68dvh', maxWidth: '100%' }}>
          <video ref={video} muted playsInline className="h-full w-full" style={{ transform: `scale(${retall(zoom, posada)})` }} onResize={(e) => { const v = e.currentTarget; if (v.videoWidth) setMida([v.videoWidth, v.videoHeight]) }} />
          {camera && <ZonesDe filtres={camera.filtres} />}
          {veu && <Requadres vistos={veu} nom={nomDe} grup={grup} segueix={{ rastre, zoom: volgut, clau: (o) => o.presa }} />}
          {sents.size > 0 && <p aria-hidden className="absolute inset-x-2 top-2 mx-auto w-fit max-w-[95%] truncate rounded-full bg-tinta/75 px-3 py-1 text-sm text-white">Se sent: {[...sents].map(anomena).join(', ')}</p>}
          {vistos && <div role="group" aria-label="Zoom" className="absolute inset-x-0 bottom-2 mx-auto flex w-fit items-center rounded-full bg-tinta/75 text-white">
            <button type="button" aria-label="Allunya" disabled={zoom <= 1} onClick={() => posaZoom(zoom / PAS)} className="size-11 rounded-full text-2xl leading-none disabled:opacity-40">−</button>
            <button type="button" aria-label="Torna a la mida normal" disabled={zoom <= 1} onClick={() => posaZoom(1)} className="min-h-11 min-w-12 font-semibold tabular-nums">{MIDA.format(zoom)}×</button>
            <button type="button" aria-label="Acosta" disabled={zoom >= (lent.current?.maxim ?? 1)} onClick={() => posaZoom(zoom * PAS)} className="size-11 rounded-full text-2xl leading-none disabled:opacity-40">+</button>
          </div>}
          {mirant && !!v?.videoWidth && <button type="button" aria-label="Fes una foto" title="Fes una foto" disabled={fent} onClick={() => void fesFoto()}
            className="absolute right-3 bottom-3 size-14 rounded-full border-4 border-white bg-white/85 bg-clip-content p-1 shadow-[0_0_0_2px_rgb(0_0_0/.45)] active:scale-95 disabled:opacity-50" />}
          {!vistos && <p role="status" className="absolute right-20 bottom-3 left-3 rounded-lg bg-tinta/85 px-3 py-2 text-sm text-white">Engegant. El primer cop triga prop de mig minut, perquè es carreguen els models…</p>}
        </div>
        <section aria-label="El que es veu" className="caixa flex flex-col gap-2 px-5 py-4 lg:flex-1">
          <div className="flex items-baseline justify-between gap-2"><h2 className="text-base font-semibold">El que es veu</h2>{fluid > 0 && <span className="text-sm text-gris tabular-nums">{Math.round(fluid)} imatges per segon</span>}</div>
          {veu?.length ? TOTES.map((c) => veu.some((o) => classeDe(o) === c) && <div key={c}><h3 className="mt-1 text-sm tracking-normal text-gris">{CLASSES[c]}</h3><ul>{veu.filter((o) => classeDe(o) === c).map((o, i) => (
            <li key={i} className="relative flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-linia py-1.5 first:border-t-0"><Punt grup={grup(o)} />
              <button type="button" onClick={() => setTocat(o)} className={`min-h-9 flex-1 text-left underline-offset-2 after:absolute after:inset-0 hover:underline ${avisa(o) ? 'font-semibold text-avis' : 'text-accent'}`}>{nomDe(o)}</button>
              <span className="text-gris tabular-nums">{Math.round(100 * (o.seguretat ?? o.confianca))} %</span>
              {segur(o) ? <span className="w-full text-sm text-gris">{descriu(fitxa(o.especie!), lloc) || 'No en sabem res més.'}</span> : entreQuines(o, anomena) && <span className="w-full text-sm text-gris">{entreQuines(o, anomena)} <span className="text-accent">Toca'l per comparar-los.</span></span>}
              {quiCanta(o, sents, anomena) && <span className="w-full text-sm text-be">{quiCanta(o, sents, anomena)}</span>}
              {frase(o) && <span className="w-full text-sm text-gris">{frase(o)}</span>}
              {o.especie && o.mena === 'animal' && massaPetit(o, feta) && <span className="w-full text-sm text-gris">Es veu massa petit i el nom pot fallar: fes zoom o acosta-t'hi.</span>}
              {!camera && o.descripcio && <span className="w-full text-sm text-gris">{o.descripcio}</span>}
              {camera && <span className="w-full text-sm"><Regla vist={o} /></span>}</li>))}</ul></div>) : vistos && <p className="text-gris">{volen?.length ? 'El que es veu és d\'un grup, una mida o uns hàbits que no has triat.' : vistos.length ? 'Res del que has triat.' : 'Res que conegui.'}</p>}
          {!!veu?.length && <p className="text-sm text-gris">Toca un nom per veure'n la fitxa o dir que no és això.</p>}
          {vistos && <p className="text-sm text-gris">Si es mou, toca el botó rodó: fa una foto i la mira quieta. Si és lluny, acosta-ho amb dos dits sobre la imatge o amb el botó +. Si no n'hi ha prou, fes-ne una foto amb la càmera del telèfon.</p>}
          {triga && !estalvi && triga[0] - triga[1] > XARXA_LENTA && <p role="status" className="text-sm text-gris">La xarxa va lenta. <Boto onClick={() => posaEstalvi(true)}>Estalvia dades</Boto></p>}
          {vistos && v && <details className="text-sm text-gris"><summary className="flex min-h-9 cursor-pointer items-center underline underline-offset-2">Dades de la càmera</summary>
            <ul className="mt-1 flex flex-col gap-1 tabular-nums">
              <li>Imatge: {v.videoWidth} × {v.videoHeight}, {Math.round(fluid)} per segon</li>
              <li>{(lent.current?.optic ?? 1) > 1 ? `Zoom de l'objectiu: fins a ${MIDA.format(lent.current!.optic)}×` : "Zoom de l'objectiu: el navegador no el deixa moure, i només es retalla"}</li>
              <li>Objectius que deixa triar: {objectius.length || 'cap'}</li>
              <li>Es reconeixen {MIDA.format(ritme)} imatges per segon{triga && `. Cada una triga ${Math.round(triga[0])} ms, i ${Math.round(triga[1])} són de l'ordinador`}</li>
              <li>Imatges enviades: {enMB(enviat)}</li>
            </ul></details>}
        </section>
      </div>
      {escolta && <Orella lloc={lloc} onSent={setSents} onFalla={(p) => { setSord(p); setEscolta(false) }} />}
      {!camera && (
        <fieldset>
          <legend className="font-semibold">Què vols reconèixer?</legend>
          <div className="mt-2 flex flex-wrap gap-2">
            {TOTES.map((c) => <Opcio key={c} premut={tria.has(c)} onClick={() => setTria(canvia(tria, c))}>{CLASSES[c]}</Opcio>)}
            <Opcio premut={tria.size === TOTES.length} onClick={() => setTria(new Set(tria.size === TOTES.length ? D_ENTRADA : TOTES))}>Tot</Opcio>
          </div>
          <p className="mt-2 text-sm text-gris">{tria.has('objectes') && objectes === TOTS ? 'Els objectes es busquen per parts: aguanta la imatge quieta quatre o cinc segons.' : 'Pots triar-ne més d\'una.'}</p>
          {tria.has('objectes') && (
            <label className="etiqueta-camp mt-2 max-w-full">Quins objectes
              <select className="camp mt-1" value={objectes} onChange={(e) => setObjectes(e.target.value)}>
                <option value={TOTS}>Tots, de mica en mica</option>
                <option value="coses=propis">Els que heu afegit</option>
                <option value="coses=roba">Roba i complements</option>
                <option value="coses=eines">Eines</option>
                <option value="coses=cuina">Coses de la cuina</option>
                <option value="coses=menjar">Menjar</option>
                <option value="coses=bany">Coses del bany i de netejar</option>
                <option value="coses=oci">Música, jocs i esport</option>
                <option value="coses=casa">Coses de casa</option>
                <option value="coses=taula">Coses d'escriptori i aparells</option>
                <option value="coses=exterior">Coses del carrer i del camp</option>
                {!convidat && <option value="coses=tot">Tots a cada imatge, molt lent</option>}
              </select></label>)}
        </fieldset>
      )}
      {mirant && (camera || tria.has('aus') || tria.has('animals')) && (
        <div className="flex flex-col gap-3">
          <div role="group" aria-label="Quins grups d'animals s'ensenyen" className="flex flex-wrap gap-2">
            {GRUPS_ANIMALS.map((g) => (
              <button key={g} type="button" aria-pressed={!amagats.has(g)} onClick={() => canviaGrup(g)}
                className={`inline-flex min-h-9 items-center gap-2 rounded-full border px-3 text-sm ${amagats.has(g) ? 'border-dashed border-camp text-gris line-through' : 'border-camp bg-white'}`}>
                <Punt grup={g} />{GRUPS[g][0]}{!!quants.get(g) && <b className="tabular-nums">{quants.get(g)}</b>}</button>))}
          </div>
          <p className="text-sm text-gris">Toca un grup d'animals per amagar-lo o tornar-lo a ensenyar. {lloc === 'ebre' ? "Les èpoques són les del delta de l'Ebre." : 'Les èpoques només les sabem del delta de l\'Ebre: aquí es diu si és autòctona o no.'}</p>
          <div className="flex flex-wrap gap-3.5"><label className="etiqueta-camp">Com viu
            <select className="camp mt-1" value={viuen} onChange={(e) => setViuen(e.target.value)}>
              <option value="">Tant és</option><option value="gregària">Gregàries: van en grup</option><option value="en parella">En parella</option><option value="solitària">Solitàries</option>
            </select></label>
            <TriaMida mida={midaAu} canvia={setMidaAu} />
            <TriaHabit habit={habit} canvia={setHabit} /></div>
        </div>
      )}
      <label className="flex max-w-150 items-start gap-2.5"><input type="checkbox" checked={sol} onChange={(e) => { setSol(e.target.checked); localStorage.setItem(DESA_SOL, e.target.checked ? 'si' : 'no') }} className="mt-0.5 size-5 shrink-0 accent-accent" />
        <span>Desa sols els animals que descobreixi<span className="block text-sm text-gris">Van a la teva col·lecció quan se'n sap prou bé l'espècie en dues imatges. Se'n guarda el dia i una foto, amb la gent tapada, i no on eren.</span></span></label>
      <label className="flex max-w-150 items-start gap-2.5"><input type="checkbox" checked={estalvi} onChange={(e) => posaEstalvi(e.target.checked)} className="mt-0.5 size-5 shrink-0 accent-accent" />
        <span>Estalvia dades mòbils<span className="block text-sm text-gris">Mira una imatge per segon. Els noms triguen una mica més a sortir. Escoltar gasta a part.</span></span></label>
      {!!cameres?.length && (
        <div className="flex flex-wrap items-end gap-2">
          <label className="etiqueta-camp max-w-full">Regles
            <select className="camp mt-1" value={camera?.id ?? ''} onChange={(e) => { setVistos(mirant ? [] : null); setParametres(e.target.value ? { camera: e.target.value } : {}, { replace: true }) }}>
              <option value="">Cap: ho trio jo</option>
              {cameres.map((c) => <option key={c.id} value={c.id}>Les de {c.nom}</option>)}
            </select></label>
          {camera && <Enllac a={`/cameres/${camera.id}`}>Canvia les regles</Enllac>}
        </div>
      )}
      {camera && <p className="max-w-150 text-sm text-gris">Es veu què en faria {camera.nom} ara mateix, sense avisar ningú. Les zones es posen sobre la imatge d'aquest aparell. {comprova(camera)}</p>}
      {!mirant && !camera && <p className="max-w-150 text-gris">Diu l'espècie dels animals, les plantes i les algues, entre les del Delta i les invasores que hi poden arribar, i el nom de moltes coses. Escoltant, coneix ocells, granotes, gripaus i alguns mamífers.</p>}
      {foto && <FotoTelefon fotos={foto} torns={que.split(' ')} nom={nomDe} grup={grup} onToca={setTocat} onTanca={torna}
        tria={(tots) => senseFons(tots).filter((o) => triades.current.has(classeDe(o)))}
        detall={(o, mida) => o.especie ? (segur(o) ? `${descriu(fitxa(o.especie), lloc)} ${frase(o)}`.trim() : entreQuines(o, anomena)) + (o.mena === 'animal' && massaPetit(o, mida) ? ' Es veu petit i el nom pot fallar: fes més zoom.' : '') : o.descripcio ?? ''} />}
      {tocat && <Detall vist={tocat} presa={tocat.presa} lloc={lloc} cameres={cameres} camera={camera} onCanvi={refrescaCameres} onNoHoEs={() => afegeix(tocat)} onTanca={() => { setTocat(null); refrescaTinc() }} />}
      {nova && <AfegeixPropi {...nova} convidat={!!convidat} onTanca={() => setNova(null)} onFet={(p) => {
        setNova(null)
        setFet(!p.acceptat ? `Gràcies. «${p.nom}» es buscarà quan l'acceptin.` : `«${p.nom}» ja està afegit. ${SEGUENT(p, !!camera)}`)
        if (p.acceptat && p.mena === 'objecte' && p.cerca && !camera) { setTria(new Set([...tria, 'objectes'])); if (objectes !== TOTS) setObjectes('coses=propis') }
      }} />}
    </div>
  )
}

function Opcio({ premut, onClick, children }: { premut: boolean; onClick: () => void; children: string }) {
  return <button type="button" aria-pressed={premut} onClick={onClick} className={`min-h-11 rounded-full border px-4 font-semibold ${premut ? 'border-accent bg-accent text-white' : 'border-camp bg-white'}`}>{children}</button>
}
/** Què falta perquè es reconegui el que s'acaba d'afegir. */
const SEGUENT = ({ mena, cerca }: { mena: Mena; cerca: string }, ambCamera: boolean) => !cerca ? `Perquè es busqui, falta el nom ${mena === 'objecte' ? 'en anglès' : 'científic'}: es pot posar a «El que heu afegit».`
    : mena !== 'objecte' ? `A partir d'ara es pot reconèixer.${ambCamera && mena === 'planta' ? ' Les càmeres encara no miren plantes: es busca quan no n\'hi ha cap de triada.' : ''}` : ambCamera ? 'Es busca quan no hi ha cap càmera triada: les regles de les càmeres encara no el miren.' : "A partir d'ara es busca."

/** El que no es pot comprovar d'una imatge sola. */
function comprova({ filtres: { objectes, linia } }: Camera): string {
  const falta = [Object.values(objectes).some((r) => r.segons_minims > 0) && 'els segons mínims', linia.length > 0 && 'la línia'].filter(Boolean)
  return falta.length ? `No s'hi comprova ${falta.join(' ni ')}: cal un vídeo.` : ''
}

function Regla({ vist }: { vist: Vist }) {
  const { text, to } = queEnFan(vist.regla)
  return to === 'neutre' ? <span className="text-gris">{text}</span> : <Etiqueta to={to}>{text}</Etiqueta>
}
