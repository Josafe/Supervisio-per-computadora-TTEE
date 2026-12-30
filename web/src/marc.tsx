import { createContext, use, useEffect, useState, type ReactNode } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router'
import { demana, missatge, type PerRepassar } from './api.ts'
import { useDades } from './dades.ts'
import { Icona, Logo, type NomIcona } from './icones.tsx'
import { usePujada } from './pujades.ts'
import { haSortit, useSessio } from './sessio.ts'

const PANTALLES: [string, string, NomIcona][] = [
  ['/', 'Inici', 'inici'], ['/repas', 'Repàs', 'repas'], ['/cameres', 'Càmeres', 'cameres'], ['/mapa', 'Mapa', 'mapa'],
  ['/analisis', 'Anàlisis', 'analisis'], ['/especies', 'Espècies', 'especies'],
]

const Pendents = createContext<() => void>(() => {})
/** Per avisar que s'ha repassat alguna cosa i que el número del menú ha canviat. */
export const useRefrescaPendents = () => use(Pendents)

/** El menú: al costat a l'ordinador i a baix al mòbil. */
export function Marc() {
  const { dades, refresca } = useDades<PerRepassar>('/repas?limit=0', () => 10_000)
  const pujada = usePujada(), sessio = useSessio(), { pathname } = useLocation()
  useEffect(() => { scrollTo(0, 0) }, [pathname])
  const n = dades?.total ?? 0
  return (
    <Pendents value={refresca}>
      <a href="#contingut" className="sr-only focus:not-sr-only focus:absolute focus:z-20 focus:bg-white focus:p-3">Ves al contingut</a>
      <div className="flex min-h-dvh flex-col md:flex-row">
        <nav aria-label="Principal" className="sticky bottom-0 z-10 order-2 flex border-t border-linia bg-white p-1 pb-[max(4px,env(safe-area-inset-bottom))] md:top-0 md:order-none md:h-dvh md:w-54 md:flex-none md:flex-col md:gap-0.5 md:border-t-0 md:border-r md:px-3 md:py-5">
          <div className="hidden items-center gap-2.5 px-2 pb-5 md:flex"><Logo /><span className="font-semibold tracking-[-0.02em]">Fauna del Delta</span></div>
          {PANTALLES.map(([cami, nom, icona]) => (
            <NavLink key={cami} to={cami} end={cami === '/'} className={({ isActive }) =>
              `relative flex min-h-[54px] flex-1 flex-col items-center justify-center gap-0.5 rounded-lg text-xs md:min-h-11 md:flex-none md:flex-row md:justify-start md:gap-2.5 md:px-3 md:text-[15px] ${isActive ? 'bg-accent-clar font-semibold text-accent' : 'font-medium text-gris hover:bg-[#f0f4f7]'}`}>
              <Icona nom={icona} /><span>{nom}</span>
              {cami === '/repas' && n > 0 && (
                <span className="absolute top-[3px] left-[55%] min-w-5 rounded-full bg-avis px-1.5 text-center text-xs leading-5 font-semibold text-white md:static md:ml-auto">
                  {n > 99 ? '99+' : n}<span className="sr-only"> per repassar</span>
                </span>
              )}
              {cami === '/analisis' && pujada?.estat === 'pujant' && <span className="hidden text-xs md:ml-auto md:block">Pujant…</span>}
            </NavLink>
          ))}
          <NavLink to="/compte" className={({ isActive }) => `mt-auto hidden min-h-11 items-center gap-2.5 rounded-lg px-3 md:flex ${isActive ? 'bg-accent-clar font-semibold text-accent' : 'font-medium text-gris hover:bg-[#f0f4f7]'}`}>
            <Icona nom="persona" /><span className="min-w-0 truncate">{sessio?.nom}</span><span className="sr-only">, el teu compte</span>
          </NavLink>
        </nav>
        <main id="contingut" className="min-w-0 flex-1">
          {/* Al mòbil el menú de baix ja és ple: el compte surt a dalt de l'inici. */}
          {pathname === '/' && (
            <div className="flex items-center justify-between border-b border-linia bg-white py-1.5 pr-2 pl-4 md:hidden">
              <span className="flex items-center gap-2.5 font-semibold tracking-[-0.02em]"><Logo />Fauna del Delta</span>
              <Link to="/compte" className="inline-flex min-h-11 max-w-[45%] items-center gap-2 rounded-lg px-2 font-medium text-gris"><Icona nom="persona" /><span className="truncate">{sessio?.nom}</span><span className="sr-only">, el teu compte</span></Link>
            </div>
          )}
          <Outlet />
        </main>
      </div>
    </Pendents>
  )
}

/** L'espai de totes les pantalles menys el configurador, que ocupa tota l'amplada. */
export const PAGINA = 'mx-auto flex max-w-[1240px] flex-col gap-6 px-4 pt-5 pb-8 md:px-9 md:pt-7 md:pb-12'

/** El que veu un convidat: només la prova en viu (RF-31) i la seva col·lecció (RF-37). */
export function MarcConvidat({ children }: { children: ReactNode }) {
  const [error, setError] = useState('')
  const surt = async () => { try { await demana('/sortida', { metode: 'POST' }); haSortit() } catch (e) { setError(`No s'ha pogut sortir. ${missatge(e)}.`) } }
  return (
    <main className="min-h-dvh">
      <div className="flex items-center justify-between border-b border-linia bg-white py-1.5 pr-2 pl-4">
        <span className="flex items-center gap-2.5 font-semibold tracking-[-0.02em]"><Logo />Fauna del Delta</span>
        <button type="button" onClick={surt} className="min-h-11 rounded-lg px-3 font-medium text-gris hover:bg-[#f0f4f7]">Surt</button>
      </div>
      {error && <p role="alert" className="px-4 pt-4 text-avis">{error}</p>}
      {children}
    </main>
  )
}
