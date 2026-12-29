import { createContext, use, useMemo, type ReactNode } from 'react'
import type { AlLloc, Cataleg, Especie, Lloc, Tipus } from './api.ts'
import { useDades } from './dades.ts'
import { esPlanta, esTipus, NOMS_TIPUS, pla, sIdentifica } from './text.ts'
import { Carregant, ErrorServidor } from './ui.tsx'

interface Ajuda extends Cataleg {
  /** El nom que es llegeix: en català si se sap, i si no el científic. */
  nom: (especie: string) => string
  info: (especie: string, lloc: Lloc) => AlLloc | undefined
  fitxa: (especie: string) => Especie | undefined
  /** L'espècie d'un text escrit a mà, sigui el nom català o el científic. Si no la coneix, undefined. */
  troba: (text: string) => string | undefined
  /** Quan s'hi ha afegit alguna cosa (RF-36). */
  refresca: () => void
}

const Context = createContext<Ajuda | null>(null)

export function useCataleg(): Ajuda {
  const cataleg = use(Context)
  if (!cataleg) throw new Error('falta ProveidorCataleg')
  return cataleg
}

export function ProveidorCataleg({ children }: { children: ReactNode }) {
  const { dades, error, refresca } = useDades<Cataleg>('/cataleg')
  const valor = useMemo(() => {
    if (!dades) return null
    const per = new Map(dades.especies.map((e) => [e.especie, e]))
    const noms = new Map<string, string>()
    for (const [tipus, { un }] of Object.entries(NOMS_TIPUS)) if (!sIdentifica(tipus as Tipus)) noms.set(pla(un), tipus)
    for (const e of dades.especies) {
      if (esPlanta(e.grup)) continue // els noms només s'escriuen per corregir o filtrar animals
      noms.set(pla(e.especie), e.especie)
      // Dos noms científics poden tenir el mateix nom català: mana el que es veu més.
      if (e.nom && vegades(per.get(noms.get(pla(e.nom)) ?? '')) < vegades(e)) noms.set(pla(e.nom), e.especie)
    }
    return {
      ...dades,
      nom: (especie: string) => (esTipus(especie) ? NOMS_TIPUS[especie].un : per.get(especie)?.nom || especie),
      info: (especie: string, lloc: Lloc) => per.get(especie)?.llocs[lloc],
      fitxa: (especie: string) => per.get(especie),
      troba: (text: string) => noms.get(pla(text)),
      refresca,
    }
  }, [dades, refresca])

  if (valor) return <Context value={valor}>{children}</Context>
  return <main className="mx-auto max-w-lg p-6 pt-20">{error ? <ErrorServidor error={error} torna={refresca} /> : <Carregant que="l'aplicació" />}</main>
}

const vegades = (e: Especie | undefined) => (e ? e.llocs.ebre.recents + e.llocs.llobregat.recents : -1)

/** La llista de noms que surt en escriure. Una per pantalla. */
export function LlistaNoms({ id, tipus = false }: { id: string; tipus?: boolean }) {
  const { especies } = useCataleg()
  return (
    <datalist id={id}>
      {especies.map((e) => !esPlanta(e.grup) && <option key={e.especie} value={e.nom || e.especie}>{e.nom ? e.especie : ''}</option>)}
      {tipus && Object.entries(NOMS_TIPUS).map(([t, { un }]) => !sIdentifica(t as Tipus) && <option key={t} value={un} />)}
    </datalist>
  )
}
