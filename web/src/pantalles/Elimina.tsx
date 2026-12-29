import { useState } from 'react'
import { demana, missatge, retall, type Objecte } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { useDades } from '../dades.ts'
import { useRefrescaPendents } from '../marc.tsx'
import { dia, percentatge, quants } from '../text.ts'
import { Avis, Boto, Carregant, Dialeg, Enllac, Miniatura } from '../ui.tsx'

const LIMIT = 200 // com a molt, els que dona el servidor d'un cop

/** Triar uns quants dels que s'han trobat i eliminar-los (RF-43). fet: quan ja no hi són. */
export function useElimina(ids: number[], fet: () => void) {
  const [marcats, setMarcats] = useState<ReadonlySet<number>>(new Set()), [pregunta, setPregunta] = useState(false), [ocupat, setOcupat] = useState(false), [falla, setFalla] = useState('')
  const refrescaPendents = useRefrescaPendents(), triats = ids.filter((id) => marcats.has(id)) // els que encara hi són
  const elimina = async () => {
    setPregunta(false)
    setOcupat(true)
    setFalla('')
    try {
      await demana('/objectes/elimina', { metode: 'POST', dades: { objectes: triats } })
      setMarcats(new Set())
      refrescaPendents()
      fet()
    } catch (e) { setFalla(`No s'han pogut eliminar: ${missatge(e)}.`) } finally { setOcupat(false) }
  }
  const casella = (id: number, nom: string) => (
    <label className="flex size-11 flex-none cursor-pointer items-center justify-center"><input type="checkbox" aria-label={`Tria ${nom}`} checked={marcats.has(id)}
      onChange={() => setMarcats((abans) => { const ara = new Set(abans); if (!ara.delete(id)) ara.add(id); return ara })} className="size-5 accent-accent" /></label>)
  const barra = (
    <div className="flex flex-col gap-2">
      <div className="flex min-h-11 flex-wrap items-center justify-between gap-2">
        <label className="flex min-h-11 cursor-pointer items-center gap-3 pl-3"><input type="checkbox" checked={triats.length === ids.length} onChange={() => setMarcats(new Set(triats.length === ids.length ? [] : ids))} className="size-5 accent-accent" />
          {triats.length ? quants(triats.length, 'triat', 'triats') : ids.length > 1 ? "Tria'ls tots" : "Tria'l"}</label>
        {triats.length > 0 && <Boto estil="perill" disabled={ocupat} onClick={() => setPregunta(true)}>{ocupat ? 'Eliminant…' : triats.length === 1 ? "Elimina'l" : `Elimina'n ${triats.length}`}</Boto>}
      </div>
      {falla && <Avis>{falla}</Avis>}
      {pregunta && <Dialeg titol={triats.length === 1 ? 'Vols eliminar aquest animal o objecte trobat?' : `Vols eliminar-ne ${triats.length}?`} perill accio="Elimina" onTanca={() => setPregunta(false)} onAccio={() => void elimina()}>
        Deixen de comptar i se n'esborra la imatge. No es pot desfer.</Dialeg>}
    </div>)
  return { casella, barra }
}

/** Tot el que s'ha trobat d'una espècie, per mirar-ho i eliminar el que no ho és. */
export function Trobats({ especie, fet }: { especie: string; fet: () => void }) {
  const { dades, error, refresca } = useDades<{ total: number; objectes: Objecte[] }>(`/objectes?${new URLSearchParams({ especie, vistes: 'true', limit: String(LIMIT) })}`)
  const { nom } = useCataleg(), objectes = dades?.objectes ?? []
  const { casella, barra } = useElimina(objectes.map((o) => o.id), () => { fet(); refresca() })
  if (!dades) return error ? <Avis>No s'ha pogut carregar on s'ha trobat: {missatge(error)}.</Avis> : <Carregant que="on s'ha trobat" />
  if (!objectes.length) return <p className="border-b border-linia pb-4 text-gris">Ja no en queda cap de trobat.</p>
  return (
    <section aria-label="On s'ha trobat" className="border-b border-linia pb-4">
      <h3 className="text-base">On s'ha trobat</h3>
      <p className="text-sm text-gris">Si alguna imatge no és {nom(especie)}, tria-la i elimina-la.</p>
      {barra}
      <ul className="max-h-80 overflow-y-auto">{objectes.map((o) => (
        <li key={o.id} className="flex items-center gap-2 border-t border-linia py-1.5">
          {casella(o.id, `${o.analisi_nom}, ${o.fitxer}`)}
          <Miniatura src={o.te_retall ? retall(o.id) : null} className="h-16 w-20" />
          <span className="min-w-0 flex-1 text-sm wrap-anywhere"><b className="font-semibold">{o.analisi_nom}</b><br /><span className="text-gris">{[dia(o.data), percentatge(o.confianca), o.tipus === 'cant' && "només s'ha sentit"].filter(Boolean).join(' · ')}</span></span>
          <Enllac a={`/analisis/${o.analisi}`}>Mira-la</Enllac>
        </li>))}</ul>
      {dades.total > objectes.length && <p className="text-sm text-gris">Es veuen els primers {objectes.length} de {dades.total.toLocaleString('ca')}.</p>}
    </section>
  )
}
