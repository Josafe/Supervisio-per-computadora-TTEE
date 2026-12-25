import { useRef, useState } from 'react'
import { demana, fotoPropia, missatge, type Mena, type Propi } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { useDades } from '../dades.ts'
import { PAGINA } from '../marc.tsx'
import { dia, GRUPS_ANIMAL, MENES } from '../text.ts'
import { Avis, Boto, Capcalera, Carregant, Dialeg, Enllac, ErrorServidor, Etiqueta } from '../ui.tsx'
import { AfegeixPropi, enviaFoto } from './AfegeixPropi.tsx'

const COSTAT = 1920

/** Una foto de l'aparell, com la vol el servidor. */
async function aJpeg(fitxer: File): Promise<Blob> {
  const mapa = await createImageBitmap(fitxer).catch(() => { throw new Error("Aquest fitxer no és una foto que es pugui obrir") })
  const escala = Math.min(1, COSTAT / Math.max(mapa.width, mapa.height)), llenc = document.createElement('canvas')
  llenc.width = Math.round(mapa.width * escala)
  llenc.height = Math.round(mapa.height * escala)
  llenc.getContext('2d')!.drawImage(mapa, 0, 0, llenc.width, llenc.height)
  return new Promise((bona, dolenta) => llenc.toBlob((b) => (b ? bona(b) : dolenta(new Error("No s'ha pogut llegir la foto"))), 'image/jpeg', 0.88))
}

/** El que s'ha afegit des de l'aplicació (RF-36): animals, plantes i objectes, cada cosa a part. */
export function Afegits() {
  const { dades, error, refresca } = useDades<{ propis: Propi[] }>('/propis'), { refresca: refrescaCataleg } = useCataleg()
  const [obert, setObert] = useState<{ propi?: Propi; mena: Mena } | null>(null), [treu, setTreu] = useState<Propi | null>(null)
  const [mena, setMena] = useState<Mena>('animal'), [falla, setFalla] = useState('')
  const canviat = () => { refresca(); refrescaCataleg() }
  const fes = async (que: () => Promise<unknown>) => { setFalla(''); try { await que(); canviat() } catch (e) { setFalla(`${missatge(e)}.`) } }
  const pendents = dades?.propis.filter((p) => !p.acceptat) ?? [], seus = dades?.propis.filter((p) => p.acceptat && p.mena === mena) ?? []
  const targeta = (p: Propi) => <Targeta key={p.id} propi={p} obre={() => setObert({ propi: p, mena: p.mena })} treu={() => setTreu(p)} foto={(f) => fes(async () => enviaFoto(p.id, await aJpeg(f), [0, 0, 1, 1]))} />
  return (
    <div className={PAGINA}>
      <title>Afegits · Fauna del Delta</title>
      <Capcalera titol="Afegits" sota="El que l'aplicació no coneixia i heu afegit vosaltres.">
        <div className="flex flex-wrap gap-2"><Enllac a="/viu">Prova en viu</Enllac><Boto estil="ple" icona="mes" onClick={() => setObert({ mena })}>Afegeix</Boto></div></Capcalera>
      {falla && <Avis>{falla}</Avis>}
      {!dades ? (error ? <ErrorServidor error={error} torna={refresca} /> : <Carregant que="el que s'ha afegit" />) : <>
        {pendents.length > 0 && <section className="flex flex-col gap-3"><h2 className="text-lg">Proposats pels convidats</h2>
          <p className="text-gris">No es busquen fins que els acceptis.</p>{graella(pendents.map(targeta))}</section>}
        <div role="group" aria-label="Què s'ensenya" className="segment self-start">{(Object.keys(MENES) as Mena[]).map((m) => (
          <button key={m} type="button" aria-pressed={mena === m} onClick={() => setMena(m)} className="px-4! whitespace-nowrap">{MENES[m].molts} {dades.propis.filter((p) => p.acceptat && p.mena === m).length || ''}</button>))}</div>
        {seus.length ? graella(seus.map(targeta)) : <p className="caixa p-6 text-gris">Encara no n'hi ha cap. També en pots afegir des de la prova en viu, tocant el que es veu.</p>}
      </>}
      {obert && <AfegeixPropi {...obert} onTanca={() => { setObert(null); canviat() }} onFet={({ mena: m }) => { setObert(null); setMena(m); canviat() }} />}
      {treu && <Dialeg titol={`Vols treure «${treu.nom}»?`} perill accio="Treu-lo" onTanca={() => setTreu(null)} onAccio={() => { const p = treu; setTreu(null); void fes(() => demana(`/propis/${p.id}`, { metode: 'DELETE' })) }}>
        S'esborren també les seves fotos. El que ja s'havia vist es conserva.</Dialeg>}
    </div>
  )
}

const graella = (targetes: React.ReactNode) => <div className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,300px),1fr))] gap-4">{targetes}</div>

function Targeta({ propi: p, obre, treu, foto }: { propi: Propi; obre: () => void; treu: () => void; foto: (f: File) => void }) {
  const tria = useRef<HTMLInputElement>(null)
  return (
    <article className="caixa flex flex-col gap-3 p-4.5">
      {p.fotos.length > 0 && <div className="flex gap-2 overflow-x-auto">{p.fotos.map((f) => <img key={f} src={fotoPropia(f)} alt={p.nom} loading="lazy" className="h-28 rounded-lg bg-tinta object-cover" />)}</div>}
      <div><h3 className="text-lg wrap-anywhere">{p.nom}</h3>{p.cerca && <p className={`text-gris ${p.mena === 'objecte' ? '' : 'italic'}`}>{p.cerca}</p>}
        <p className="text-sm text-gris">{p.mena === 'animal' ? `${GRUPS_ANIMAL[p.grup] ?? p.grup}. ` : ''}Ho ha afegit {p.qui}, el {dia(p.creat)}.</p></div>
      {p.descripcio && <p className="wrap-anywhere">{p.descripcio}</p>}
      <div className="flex flex-wrap gap-1.5">
        {p.avisa && <Etiqueta to="avis">Avisa sempre</Etiqueta>}
        <Etiqueta to={!p.acceptat || !p.cerca || p.mena === 'planta' ? 'neutre' : 'ok'}>{!p.acceptat ? 'Per acceptar' : p.mena === 'planta' ? 'Apuntada' : p.cerca ? (p.mena === 'animal' ? 'Ja es pot reconèixer' : 'Es busca a la prova en viu') : p.mena === 'animal' ? 'Falta el nom científic' : 'Falta el nom en anglès'}</Etiqueta>
      </div>
      <div className="mt-auto flex flex-wrap gap-2">
        <Boto onClick={obre} estil={p.acceptat ? 'buit' : 'ple'}>{p.acceptat ? 'Canvia' : 'Mira-ho'}</Boto>
        <Boto onClick={() => tria.current?.click()}>Afegeix una foto</Boto>
        <Boto estil="perill" onClick={treu} aria-label={`Treu ${p.nom}`}>Treu</Boto>
        <input ref={tria} type="file" accept="image/*" hidden onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) foto(f) }} />
      </div>
    </article>
  )
}
