import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { demana, missatge, type ErrorApi } from '../api.ts'
import flamencs from '../flamencs.jpg'
import { Logo } from '../icones.tsx'
import { haEntrat, useSessio } from '../sessio.ts'
import { Avis, Boto, Carregant, ErrorServidor } from '../ui.tsx'

/** Només deixa passar qui ha entrat. */
export function Porta({ children }: { children: ReactNode }) {
  const sessio = useSessio()
  const [error, setError] = useState<ErrorApi | null>(null), [volta, setVolta] = useState(0)
  useEffect(() => {
    // Un 401 ja canvia la sessió tot sol (api.ts).
    demana<{ nom: string }>('/sessio').then(({ nom }) => haEntrat(nom), (e: ErrorApi) => { if (e.codi !== 401) setError(e) })
  }, [volta])

  if (!sessio) {
    return <main className="mx-auto max-w-lg p-6 pt-20">
      {error ? <ErrorServidor error={error} torna={() => { setError(null); setVolta(volta + 1) }} /> : <Carregant que="l'aplicació" />}</main>
  }
  // Si caduca a mitja feina, la pantalla s'amaga però no es perd: en tornar a entrar, tot és on era.
  return <>
    {sessio.nom && <div key={sessio.nom} hidden={!sessio.dins}>{children}</div>}
    {!sessio.dins && <Entrada caducada={sessio.nom} />}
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
      haEntrat((await demana<{ nom: string }>('/entrada', { metode: 'POST', dades: { usuari, clau } })).nom)
    } catch (e) {
      setError(`${missatge(e)}.`)
      setClau('')
      setEntrant(false)
      camp.current?.focus()
    }
  }

  return (
    <main className="flex min-h-dvh flex-col md:flex-row">
      <title>Entra · Fauna del Delta</title>
      <img src={flamencs} alt="" className="h-[34dvh] w-full object-cover md:h-dvh md:min-w-0 md:flex-[3]" />
      <div className="flex flex-1 flex-col px-6 py-7 md:flex-[2] md:justify-center md:px-[clamp(32px,5vw,80px)]">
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
      </div>
    </main>
  )
}
