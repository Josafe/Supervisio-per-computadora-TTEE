import { useState, type FormEvent } from 'react'
import { demana, missatge } from '../api.ts'
import { useDades } from '../dades.ts'
import { dia, quants } from '../text.ts'
import { Avis, Boto, Carregant, ErrorServidor } from '../ui.tsx'

interface Invitacions {
  adreca: string | null
  aparells: number
  invitacions: { id: number; nom: string; creada: string; caduca: string; aparells: number }[]
}

/** Convidar gent a la prova en viu amb un enllaç (RF-31). */
export function Convidats() {
  const { dades, error: errorDades, refresca } = useDades<Invitacions>('/invitacions', () => 15_000)
  const [nom, setNom] = useState(''), [dies, setDies] = useState(1), [ocupat, setOcupat] = useState(false), [error, setError] = useState('')
  const [nova, setNova] = useState<{ id: number; nom: string; enllac: string } | null>(null), [copiat, setCopiat] = useState(false)

  const fes = async (que: () => Promise<void>) => {
    setError('')
    setOcupat(true)
    try { await que() } catch (e) { setError(`${missatge(e)}.`) } finally { setOcupat(false); refresca() }
  }
  const convida = (e: FormEvent) => {
    e.preventDefault()
    void fes(async () => {
      const { id, codi } = await demana<{ id: number; codi: string }>('/invitacions', { metode: 'POST', dades: { nom, dies } })
      // El codi va darrere de «#»: el navegador no l'envia mai en demanar la pàgina, i no queda en cap registre.
      setNova({ id, nom: nom.trim(), enllac: `${dades?.adreca ?? location.origin}/convidat#${codi}` })
      setCopiat(false)
      setNom('')
    })
  }
  const treu = (id: number) => fes(async () => {
    await demana(`/invitacions/${id}`, { metode: 'DELETE' })
    if (nova?.id === id) setNova(null)
  })
  const comparteix = async () => {
    try {
      if (navigator.share) await navigator.share({ title: 'Fauna del Delta', text: 'Prova en viu', url: nova!.enllac })
      else { await navigator.clipboard.writeText(nova!.enllac); setCopiat(true) }
    } catch (e) {
      if (!(e instanceof DOMException && e.name === 'AbortError')) setError("No s'ha pogut copiar. Selecciona l'enllaç i copia'l a mà.")
    }
  }

  return (
    <section aria-label="Convidats" className="caixa flex max-w-140 flex-col gap-4 p-6">
      <h2 className="text-[17px]">Convidats</h2>
      <p>Amb un enllaç, altres persones poden fer la prova en viu amb la seva càmera, sense contrasenya. No veuen les teves càmeres, ni els avisos, ni res del que hi ha desat.</p>
      <p className="text-sm text-gris">Cada aparell té la seva col·lecció d'animals. Queda en aquest ordinador fins a 90 dies després de l'últim cop, i la poden esborrar ells mateixos.</p>
      <p className="text-sm text-gris">També han de poder arribar a aquest ordinador: abans, comparteix-los-el amb Tailscale. Els passos són a docs/telefon.md.</p>
      {!dades ? (errorDades ? <ErrorServidor error={errorDades} torna={refresca} /> : <Carregant que="els convidats" />) : <>
        {!dades.adreca && <p className="text-cua">Ara l'aplicació només s'obre en aquest ordinador. Perquè hi entri algú, engega-la amb --telefon.</p>}
        <form onSubmit={convida} className="flex flex-wrap items-end gap-2">
          <label className="etiqueta-camp min-w-0 flex-[1_1_160px]">Per a qui
            <input type="text" required maxLength={40} value={nom} onChange={(e) => setNom(e.target.value)} placeholder="Amics de la colla" className="camp mt-1 placeholder:text-gris" /></label>
          <label className="etiqueta-camp">Val
            <select className="camp mt-1" value={dies} onChange={(e) => setDies(Number(e.target.value))}><option value={1}>1 dia</option><option value={7}>7 dies</option><option value={30}>30 dies</option></select></label>
          <Boto type="submit" estil="ple" disabled={ocupat || !nom.trim()}>Crea l'enllaç</Boto>
        </form>
        {nova && (
          <div role="status" className="flex flex-col items-start gap-2.5 rounded-xl bg-accent-clar p-4">
            <p><b className="font-semibold">Enllaç per a {nova.nom}.</b> Copia'l ara: no es torna a ensenyar. Qui el tingui, hi pot entrar.</p>
            <input readOnly aria-label="Enllaç" value={nova.enllac} onFocus={(e) => e.target.select()} className="camp w-full" />
            <Boto onClick={comparteix}>{copiat ? 'Copiat' : 'share' in navigator ? 'Comparteix' : 'Copia'}</Boto>
          </div>
        )}
        {dades.invitacions.length > 0 && <ul>{dades.invitacions.map((i) => (
          <li key={i.id} className="flex min-h-15 items-center gap-3 border-t border-linia py-2 first:border-t-0">
            <span className="min-w-0 flex-1"><b className="font-semibold wrap-anywhere">{i.nom}</b><span className="block text-sm text-gris">{i.aparells ? `Hi han entrat ${quants(i.aparells, 'aparell', 'aparells')}` : 'Encara no hi ha entrat ningú'}, de {dades.aparells} com a màxim. Val fins al {dia(i.caduca)}</span></span>
            <Boto disabled={ocupat} onClick={() => treu(i.id)} aria-label={`Treu ${i.nom}`}>Treu-la</Boto></li>))}</ul>}
      </>}
      {error && <Avis>{error}</Avis>}
    </section>
  )
}
