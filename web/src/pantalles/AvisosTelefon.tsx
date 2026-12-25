import { useEffect, useState } from 'react'
import { demana, missatge } from '../api.ts'
import { useDades } from '../dades.ts'
import { apunta, apuntActual, desapuntaAquest, perQueNo, type Telefons } from '../telefon.ts'
import { dia } from '../text.ts'
import { Avis, Boto, Carregant, ErrorServidor, Etiqueta } from '../ui.tsx'

/** Rebre avisos en aquest aparell encara que l'aplicació estigui tancada (RF-27). */
export function AvisosTelefon() {
  const { dades, error: errorDades, refresca } = useDades<Telefons>('/telefons')
  const [aquest, setAquest] = useState<string | null>(null) // l'adreça d'aquest navegador
  const [error, setError] = useState(''), [enviat, setEnviat] = useState(false), [ocupat, setOcupat] = useState(false)
  const motiu = perQueNo(), meu = dades?.telefons.find((t) => t.adreca === aquest), altres = dades?.telefons.filter((t) => t !== meu) ?? []
  useEffect(() => { void apuntActual().then((a) => setAquest(a?.endpoint ?? null)) }, [])

  const fes = async (que: () => Promise<unknown>) => {
    setError('')
    setEnviat(false)
    setOcupat(true)
    try { await que() } catch (e) { setError(`${missatge(e)}.`) } finally { setOcupat(false); refresca() }
  }
  const activa = () => fes(async () => setAquest((await apunta(dades!.clau)).endpoint))
  const prova = () => fes(async () => { await demana(`/telefons/${meu!.id}/prova`, { metode: 'POST' }); setEnviat(true) })
  const treu = (id: number) => fes(() => demana(`/telefons/${id}`, { metode: 'DELETE' }))

  return (
    <section aria-label="Avisos" className="caixa flex max-w-140 flex-col items-start gap-4 p-6">
      <div className="flex flex-wrap items-center gap-2.5"><h2 className="text-[17px]">Avisos en aquest aparell</h2>{meu && <Etiqueta to="ok">Activats</Etiqueta>}</div>
      <p>Quan una espècie avisa, t'arriba encara que tinguis l'aplicació tancada. El que va a la cua per confirmar no avisa.</p>
      {!dades ? (errorDades ? <ErrorServidor error={errorDades} torna={refresca} /> : <Carregant que="els avisos" />) : <>
        {meu ? <div className="flex flex-wrap gap-2">
          <Boto disabled={ocupat} onClick={prova}>Envia'n un de prova</Boto><Boto disabled={ocupat} onClick={() => fes(async () => { await desapuntaAquest(); setAquest(null) })}>Desactiva'ls</Boto></div>
          : motiu ? <p className="text-cua">{motiu}</p> : <Boto estil="ple" disabled={ocupat} onClick={activa}>{ocupat ? 'Un moment…' : 'Activa els avisos'}</Boto>}
        {enviat && <p role="status">Enviat. Si no surt d'aquí a un moment, mira que l'aparell no tingui silenciats els avisos del navegador.</p>}
        {meu?.error && <Avis>L'últim avís no hi ha arribat: {meu.error}.</Avis>}
        {altres.length > 0 && <div className="w-full"><h3 className="text-[15px] tracking-normal">Els teus altres aparells</h3>
          <ul>{altres.map((t) => (
            <li key={t.id} className="flex min-h-15 items-center gap-3 border-t border-linia py-2 first:border-t-0">
              <span className="min-w-0 flex-1"><b className="font-semibold">{t.nom}</b><span className="block text-sm text-gris">{t.error ? `L'últim avís no hi ha arribat: ${t.error}` : `Des del ${dia(t.creat)}`}</span></span>
              <Boto disabled={ocupat} onClick={() => treu(t.id)} aria-label={`Treu ${t.nom}`}>Treu-lo</Boto></li>))}</ul></div>}
      </>}
      {error && <Avis>{error}</Avis>}
    </section>
  )
}
