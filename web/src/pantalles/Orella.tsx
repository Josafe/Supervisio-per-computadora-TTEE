import { useEffect, useRef, useState } from 'react'
import { demana, ErrorApi, missatge, type Lloc } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { Cinta, Mesurador, obreOrella, Sentits, wav, type RespostaSo, type Sentit, type Volum } from '../escolta.ts'
import { descriu, grupDe } from '../grups.ts'
import { durada, majuscula } from '../text.ts'
import { Avis, Punt } from '../ui.tsx'
import { Paciencia } from '../xarxa.ts'
import { DesaVist } from './Colleccio.tsx'
import { FinestraFitxa } from './Fitxa.tsx'

const espera = (ms: number) => new Promise((r) => setTimeout(r, ms))
const CADA = 250 // mil·lisegons entre un volum i el següent: més de pressa només marejaria
const ARA = 8000 // mil·lisegons: el que fa menys que se sent, se sent «ara»
const AVISOS: Record<Exclude<Volum['avis'], ''>, string> = {
  mut: "No arriba cap so. Mira que el micròfon no estigui tapat ni apagat.",
  saturat: "El so arriba tan fort que es retalla, com quan el vent bufa al micròfon. Gira't d'esquena al vent o tapa el telèfon amb el cos, sense tocar el micròfon.",
}

function perQueNo(e: unknown): string {
  const nom = e instanceof DOMException ? e.name : ''
  if (nom === 'NotAllowedError') return "El navegador no té permís per fer servir el micròfon. Dona-l'hi a la configuració d'aquest lloc web."
  if (nom === 'NotFoundError' || nom === 'OverconstrainedError') return 'Aquest aparell no té cap micròfon.'
  if (nom === 'NotReadableError') return "Una altra aplicació fa servir el micròfon. Tanca-la i torna-ho a provar."
  return `No s'ha pogut escoltar: ${missatge(e)}.`
}

/** Quins animals sent el micròfon d'aquest aparell (RF-48). Escolta mentre és a la pantalla. */
export function Orella({ lloc, onSent, onFalla }: { lloc: Lloc; onSent: (sentides: ReadonlySet<string>) => void; onFalla: (per_que: string) => void }) {
  const { nom, fitxa } = useCataleg()
  const [sentits, setSentits] = useState<Sentit[] | null>(null), [vigilades, setVigilades] = useState<ReadonlySet<string>>(new Set()), [volum, setVolum] = useState<Volum>({ fort: 0, avis: '' })
  const [error, setError] = useState(''), [ara, setAra] = useState(0), [tocat, setTocat] = useState('')
  const surt = useRef({ onSent, onFalla })
  surt.current = { onSent, onFalla }
  useEffect(() => {
    const talla = new AbortController(), plega = () => talla.signal.aborted
    let orella: Awaited<ReturnType<typeof obreOrella>> | null = null, cinta: Cinta | null = null, mesura: Mesurador | null = null, pintat = 0
    let pantalla: WakeLockSentinel | null = null
    const rep = (so: Float32Array) => {
      if (!cinta || plega()) return
      cinta.entra(so)
      const seu = mesura!.mira(so)
      if (performance.now() - pintat >= CADA) { pintat = performance.now(); setVolum(seu) }
    }
    void (async () => {
      try {
        if (!navigator.mediaDevices) throw new Error("cal entrar per l'adreça que comença per https://")
        const oberta = await obreOrella(rep, () => surt.current.onFalla("El micròfon s'ha aturat."))
        if (plega()) return oberta.tanca()
        orella = oberta
        cinta = new Cinta(oberta.ritme)
        mesura = new Mesurador(oberta.ritme)
        pantalla = await navigator.wakeLock?.request('screen').catch(() => null) ?? null // que no s'apagui sola
        if (plega()) { void pantalla?.release(); return }
        const suma = new Sentits(), paciencia = new Paciencia()
        while (!plega()) {
          if (document.hidden) { cinta.salta(); await espera(300); continue }
          orella.engega() // una trucada, o l'iPhone, el poden haver parat
          const tros = cinta.talla()
          if (!tros) { await espera(150); continue }
          try {
            const { trossos, vigilades: noves } = await demana<RespostaSo>('/viu/so', { metode: 'POST', cos: wav(tros, oberta.ritme), senyal: talla.signal, caduca: paciencia.caduca })
            paciencia.be()
            const quan = performance.now(), tots = suma.mira(trossos, quan)
            setSentits(tots)
            setAra(quan)
            setError('')
            if (noves.length) setVigilades((v) => new Set([...v, ...noves]))
            surt.current.onSent(new Set(tots.filter((s) => quan - s.ultim < ARA).map((s) => s.especie)))
          } catch (e) {
            if (plega()) return
            if (e instanceof ErrorApi && e.codi === 409) return surt.current.onFalla(`${missatge(e)}.`) // no hi ha el model
            paciencia.malament()
            setError(`${missatge(e)}. Es torna a provar sol.`)
            await espera(2000)
          }
        }
      } catch (e) { if (!plega()) surt.current.onFalla(perQueNo(e)) }
    })()
    return () => {
      talla.abort()
      orella?.tanca()
      void pantalla?.release()
      surt.current.onSent(new Set())
    }
  }, [])
  return (
    <section aria-label="El que se sent" className="caixa flex flex-col gap-2 px-5 py-4">
      <div className="flex items-center justify-between gap-4"><h2 className="text-base font-semibold">El que se sent</h2>
        <div role="img" aria-label="Volum que arriba al micròfon" className="h-2.5 w-32 overflow-hidden rounded-full bg-[#e7ecef]"><div className={`h-full rounded-full transition-[width] ${volum.avis ? 'bg-avis' : 'bg-be'}`} style={{ width: `${Math.round(100 * volum.fort)}%` }} /></div></div>
      {error && <Avis>{error}</Avis>}
      {volum.avis && <p role="status" className="text-avis">{AVISOS[volum.avis]}</p>}
      {!sentits ? <p role="status" className="text-gris">Escoltant. El primer cop pot trigar prop de mig minut, perquè es carreguen els models…</p>
        : !sentits.length ? <p className="text-gris">De moment, cap animal que conegui.</p>
          : <ul>{sentits.map((s) => { const fa = ara - s.ultim, info = fitxa(s.especie), es = nom(s.especie); return (
            <li key={s.especie} className="relative flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-linia py-1.5 first:border-t-0"><Punt grup={grupDe(info, lloc)} />
              <button type="button" onClick={() => setTocat(s.especie)} className={`min-h-9 flex-1 text-left underline-offset-2 after:absolute after:inset-0 hover:underline ${vigilades.has(s.especie) && s.clara ? 'font-semibold text-avis' : 'text-accent'}`}>{s.clara ? majuscula(es) : `Potser ${es === s.especie ? es : es[0]!.toLowerCase() + es.slice(1)}`}</button>
              <span className="text-gris tabular-nums">{Math.round(100 * s.seguretat)} % · {fa < ARA ? 'ara' : `fa ${durada(fa / 1000)}`}</span>
              <span className="w-full text-sm text-gris">{s.clara ? descriu(info, lloc) || 'No en sabem res més.' : 'Se sent fluix o amb soroll: el nom pot fallar.'}</span></li>) })}</ul>}
      <p className="text-sm text-gris">Amb soroll de fons, acosta't i estigues-te quiet uns segons. El vent molesta poc; l'aigua, el trànsit i la gent, molt.</p>
      <p className="text-sm text-gris">El so va a l'ordinador que el reconeix i no es desa. També hi arriba el que es parla a prop.</p>
      {tocat && <FinestraFitxa especie={tocat} lloc={lloc} onTanca={() => setTocat('')}><DesaVist especie={tocat} presa={null} /></FinestraFitxa>}
    </section>
  )
}
