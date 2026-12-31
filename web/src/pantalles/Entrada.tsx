import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { demana, missatge, type ErrorApi } from '../api.ts'
import flamencs from '../flamencs.jpg'
import { Logo } from '../icones.tsx'
import { eraConvidat, haEntrat, useSessio } from '../sessio.ts'
import { Avis, Boto, Carregant, ErrorServidor } from '../ui.tsx'

type Qui = { nom: string; convidat: boolean }

/** Només deixa passar qui ha entrat. */
export function Porta({ children }: { children: ReactNode }) {
  const sessio = useSessio(), codi = location.pathname === '/convidat' ? location.hash.slice(1) : ''
  const [error, setError] = useState<ErrorApi | null>(null), [volta, setVolta] = useState(0), [ambClau, setAmbClau] = useState(false)
  useEffect(() => {
    // Un 401 ja canvia la sessió tot sol (api.ts).
    demana<Qui>('/sessio').then(haEntrat, (e: ErrorApi) => { if (e.codi !== 401) setError(e) })
  }, [volta])

  if (!sessio) {
    return <main className="mx-auto max-w-lg p-6 pt-20">
      {error ? <ErrorServidor error={error} torna={() => { setError(null); setVolta(volta + 1) }} /> : <Carregant que="l'aplicació" />}</main>
  }
  // Si caduca a mitja feina, la pantalla s'amaga però no es perd: en tornar a entrar, tot és on era.
  return <>
    {sessio.nom && <div key={`${sessio.convidat} ${sessio.nom}`} hidden={!sessio.dins}>{children}</div>}
    {!sessio.dins && (!ambClau && (codi || sessio.convidat || eraConvidat()) ? <EntradaConvidat codi={codi} caducada={sessio.convidat} ambClau={() => setAmbClau(true)} /> : <Entrada caducada={sessio.nom} />)}
  </>
}

function Entrada({ caducada }: { caducada: string | null }) {
  const [usuari, setUsuari] = useState(caducada ?? ''), [clau, setClau] = useState('')
  const [error, setError] = useState(''), [entrant, setEntrant] = useState(false)
  const camp = useRef<HTMLInputElement>(null)
  useEffect(() => { scrollTo(0, 0) }, [])

  const entra = async (e: FormEvent) => {
    e.preventDefault()
    setEntrant(true)
    setError('')
    try {
      haEntrat(await demana<Qui>('/entrada', { metode: 'POST', dades: { usuari, clau } }))
    } catch (e) {
      setError(`${missatge(e)}.`)
      setClau('')
      setEntrant(false)
      camp.current?.focus()
    }
  }

  return (
    <Portada>
        <form onSubmit={entra} className="flex w-full max-w-95 flex-col gap-4.5">
          <div className="flex items-center gap-3"><Logo /><h1 className="text-[26px] leading-tight">Fauna del Delta</h1></div>
          {caducada && <p>L'entrada ha caducat. Torna a entrar i continuaràs on eres.</p>}
          <label className="etiqueta-camp">Usuari<input type="text" name="username" autoComplete="username" autoCapitalize="none" autoCorrect="off" spellCheck={false} required maxLength={100} autoFocus={!caducada}
            value={usuari} onChange={(e) => setUsuari(e.target.value)} className="camp mt-1 min-h-12" /></label>
          <label className="etiqueta-camp">Contrasenya<input ref={camp} type="password" name="password" autoComplete="current-password" required maxLength={1000} autoFocus={!!caducada}
            value={clau} onChange={(e) => setClau(e.target.value)} className="camp mt-1 min-h-12" /></label>
          {error && <Avis>{error}</Avis>}
          <Boto type="submit" estil="ple" className="min-h-13" disabled={entrant}>{entrant ? 'Un moment…' : 'Entra'}</Boto>
        </form>
    </Portada>
  )
}

/** Qui arriba amb un enllaç d'invitació (RF-31). No entra sol: abans ha de saber on van les imatges. */
function EntradaConvidat({ codi, caducada, ambClau }: { codi: string; caducada: boolean; ambClau: () => void }) {
  const [error, setError] = useState(''), [entrant, setEntrant] = useState(false)
  const entra = async () => {
    setEntrant(true)
    setError('')
    try {
      const qui = await demana<Qui>('/convidat', { metode: 'POST', dades: { codi } })
      history.replaceState(null, '', '/viu') // que el codi no quedi a la barra d'adreces
      haEntrat(qui)
    } catch (e) {
      setError(`${missatge(e)}.`)
      setEntrant(false)
    }
  }
  return (
    <Portada>
      <div className="flex w-full max-w-95 flex-col gap-4.5">
        <div className="flex items-center gap-3"><Logo /><h1 className="text-[26px] leading-tight">Fauna del Delta</h1></div>
        {codi ? <>
          <p className="text-lg font-semibold">T'han convidat a la prova en viu.</p>
          <p>Apunta amb la càmera i et diu què hi veu: ocells i altres animals, persones i objectes.</p>
          <p className="text-gris">Les imatges van a l'ordinador de qui t'ha convidat, es miren i no es desen, menys una foto de cada animal que descobreixis, per a la teva col·lecció. Les persones hi surten tapades, i ho pots desactivar. La càmera no s'engega fins que tu ho dius.</p>
          {error && <Avis>{error}</Avis>}
          <Boto estil="ple" className="min-h-13" disabled={entrant} onClick={entra}>{entrant ? 'Un moment…' : 'Entra com a convidat'}</Boto>
        </> : <>
          {caducada ? <p>La invitació ha caducat o l'han tret. Demana un enllaç nou a qui et va convidar.</p>
            : <p>Per entrar, torna a obrir l'enllaç de la teva invitació. Si ja no va, demana'n un de nou a qui et va convidar.</p>}
          <p className="text-gris">Si obres l'enllaç nou amb aquest mateix navegador, hi trobaràs la teva col·lecció.</p>
          <Boto onClick={ambClau}>Tinc usuari i contrasenya</Boto>
        </>}
      </div>
    </Portada>
  )
}

function Portada({ children }: { children: ReactNode }) {
  return (
    <main className="flex min-h-dvh flex-col md:flex-row">
      <title>Entra · Fauna del Delta</title>
      <img src={flamencs} alt="" className="h-[34dvh] w-full object-cover md:h-dvh md:min-w-0 md:flex-[3]" />
      <div className="flex flex-1 flex-col px-6 py-7 md:flex-[2] md:justify-center md:px-[clamp(32px,5vw,80px)]">{children}</div>
    </main>
  )
}
