import { useState } from 'react'
import { useNavigate, useParams } from 'react-router'
import { demana, missatge, retall, so, type AnalisiSencera, type Objecte } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { useDades } from '../dades.ts'
import { PAGINA, useRefrescaPendents } from '../marc.tsx'
import { dia, encaraHiEra, esVideo, ETIQUETES, noHoEs, percentatge, quants, quantsAlhora, queHiFaElSo } from '../text.ts'
import { Avis, Barra, Boto, Capcalera, Carregant, Dialeg, Enllac, ErrorServidor, Etiqueta, Miniatura, Reproductor } from '../ui.tsx'
import { useElimina } from './Elimina.tsx'
import { Encerts } from './Encerts.tsx'
import { ESTATS, VIVES, queHiHa, trobat } from './Analisis.tsx'
import { progres } from './Inici.tsx'

const VISTOS = 200
const resposta = (o: Objecte) => ({ no_ocell: noHoEs(o.tipus), no_se: 'No se sap' } as Record<string, string>)[o.veredicte ?? '']

/** Què ha trobat una anàlisi, i els seus vídeos. */
export function UnaAnalisi() {
  const { id } = useParams(), { nom } = useCataleg()
  const { dades: a, error, refresca } = useDades<AnalisiSencera>(`/analisis/${id}`,
    (d) => (d && ['preparant', 'pendent', 'en_marxa'].includes(d.estat) ? 1500 : null))
  const objectes = useDades<{ total: number; objectes: Objecte[] }>(a?.estat === 'feta' ? `/objectes?analisi=${id}&limit=${VISTOS}` : null)
  const { casella, barra } = useElimina(objectes.dades?.objectes.map((o) => o.id) ?? [], () => { objectes.refresca(); refresca() })
  const vesA = useNavigate(), refrescaPendents = useRefrescaPendents(), [pregunta, setPregunta] = useState(false), [falla, setFalla] = useState('')
  const elimina = async () => {
    setPregunta(false)
    setFalla('')
    try {
      await demana(`/analisis/${id}`, { metode: 'DELETE' })
      refrescaPendents()
      void vesA(a?.directe ? '/analisis?directe' : '/analisis', { replace: true })
    } catch (e) { setFalla(`No s'ha pogut eliminar: ${missatge(e)}.`) }
  }
  const torna = async (o: Objecte) => {
    setFalla('')
    try {
      await demana(`/objectes/${o.id}/repas`, { metode: 'DELETE' })
      refrescaPendents()
      void vesA(`/repas?analisi=${id}&objecte=${o.id}`)
    } catch (e) { setFalla(`No s'ha pogut tornar a repassar: ${missatge(e)}.`) }
  }
  if (!a) return <div className={PAGINA}>{error ? <ErrorServidor error={error} torna={refresca} /> : <Carregant que="l'anàlisi" />}</div>

  const videos = a.estat === 'feta' ? a.fitxers.filter((f) => !f.error && esVideo(f.nom) && (f.te_video || !a.directe)) : []
  const dolents = a.fitxers.filter((f) => f.error)
  return (
    <div className={PAGINA}>
      <title>{`${a.nom} · Fauna del Delta`}</title>
      <Capcalera titol={a.nom} sota={[dia(a.data ?? a.creada), queHiHa(a), a.camera_nom && `càmera ${a.camera_nom}`].filter(Boolean).join(' · ')}>
        {a.per_repassar > 0 && <Enllac a={`/repas?analisi=${a.id}`} estil="ple" icona="fletxa">Repassa-la</Enllac>}
      </Capcalera>
      <div className="flex flex-wrap items-center gap-3">
        <Etiqueta to={ESTATS[a.estat][1]}>{ESTATS[a.estat][0]}</Etiqueta>
        <span>{a.estat === 'feta' ? `${quants(a.objectes, 'objecte trobat', 'objectes trobats')}. ${trobat(a)}.` : a.estat === 'en_marxa' ? progres(a) : a.error}</span>
      </div>
      {a.estat === 'en_marxa' && <Barra fet={a.fet} total={a.total} nom="Progrés de l'anàlisi" />}
      {dolents.length > 0 && (
        <section className="caixa p-5"><h2 className="text-[17px]">Fitxers que no s'han pogut mirar</h2>
          <ul className="mt-2 list-disc pl-5">{dolents.map((f) => <li key={f.numero} className="wrap-anywhere"><b className="font-semibold">{f.nom}</b>: {f.error}</li>)}</ul></section>
      )}
      {a.directe && a.estat === 'feta' && !videos.length && <p className="text-sm text-gris">D'aquest tros ja no se'n guarda el vídeo.</p>}
      {videos.length > 0 && (
        <section className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,420px),1fr))] gap-4.5">
          {videos.map((f) => (
            <figure key={f.numero} className="m-0">
              <video controls preload="metadata" src={`/api/analisis/${a.id}/videos/${f.numero}`} className="max-h-[70vh] w-full rounded-xl bg-tinta" />
              <figcaption className="mt-1.5 text-sm text-gris wrap-anywhere">{f.nom}. Les persones hi surten tapades, i no hi ha so.</figcaption>
            </figure>
          ))}
        </section>
      )}
      {a.estat === 'feta' && (!objectes.dades ? (objectes.error ? <ErrorServidor error={objectes.error} torna={objectes.refresca} /> : <Carregant que="el que s'ha trobat" />)
        : objectes.dades.total === 0 ? <p className="caixa p-6 text-gris">No s'ha trobat res del que mira aquesta càmera.</p> : (
          <section className="caixa px-5 pt-1.5 pb-1">
            {barra}
            <div className="overflow-x-auto"><table className="w-full min-w-[640px] text-left">
              <thead><tr className="text-sm text-gris [&>th]:pr-3.5 [&>th]:pb-2 [&>th]:font-semibold">
                <th scope="col" className="w-[38%]">Què és</th><th scope="col">Resultat</th><th scope="col">Seguretat</th><th scope="col">On surt</th></tr></thead>
              <tbody>{objectes.dades.objectes.map((o) => {
                const e = ETIQUETES[o.resultat], corregit = o.veredicte === 'corregida' && o.especie
                return (
                  <tr key={o.id} className="border-t border-linia [&>*]:py-2.5 [&>*]:pr-3.5">
                    <th scope="row" className="font-normal"><div className="flex items-center gap-2">
                      {casella(o.id, `${nom(corregit || o.proposada)}, ${o.fitxer}`)}
                      <Miniatura src={o.te_retall ? retall(o.id) : null} className="h-10.5 w-14" />
                      <span><b className="font-semibold">{nom(corregit || o.proposada)}</b>
                        {o.tipus === 'cant' && <span className="block text-sm text-gris">Només s'ha sentit</span>}
                        {o.ajuda && <span className="block text-sm text-gris">{queHiFaElSo(o, nom)}</span>}
                        {quantsAlhora(o.alhora) && <span className="block text-sm text-gris">{quantsAlhora(o.alhora)}</span>}
                        {o.repeticions > 0 && <span className="block text-sm text-gris">{encaraHiEra([o])}</span>}
                        {o.veredicte && <span className="block text-sm text-gris">{resposta(o) ?? (corregit ? `Corregit: el model deia ${nom(o.proposada)}` : 'Confirmat')}</span>}
                        {o.veredicte && o.te_retall && <button type="button" onClick={() => void torna(o)} aria-label={`Torna a repassar ${nom(corregit || o.proposada)}`}
                          className="min-h-8 text-left text-sm font-semibold text-accent underline-offset-2 hover:underline">Torna-ho a repassar</button>}</span>
                    </div></th>
                    <td>{e ? <Etiqueta to={e.to}>{e.curta}</Etiqueta> : { habitual: 'Habitual', registrat: 'Comptat', descartat: 'Descartat' }[o.resultat] ?? o.resultat}</td>
                    <td>{percentatge(o.confianca)}</td>
                    <td className="text-sm wrap-anywhere">{o.fitxer}{o.primer_segon !== null && `, segon ${o.primer_segon.toLocaleString('ca')}`}
                      {o.te_so && <Reproductor src={so(o.id)} nom={nom(o.proposada)} className="mt-1 w-60" />}
                      {o.tipus === 'cant' && !o.te_so && e && <span className="block text-gris">No se n'ha desat el so, perquè s'hi sentia gent.</span>}</td>
                  </tr>
                )
              })}</tbody>
            </table></div>
            {objectes.dades.total > VISTOS && <p className="border-t border-linia py-3 text-sm text-gris">Es veuen els primers {VISTOS} de {objectes.dades.total.toLocaleString('ca')}.</p>}
          </section>
        ))}
      {a.estat === 'feta' && <Encerts filtre={`analisi=${a.id}`} />}
      {falla && <Avis>{falla}</Avis>}
      {!VIVES.includes(a.estat) && <Boto estil="perill" className="self-start" onClick={() => setPregunta(true)}>Elimina l'anàlisi sencera</Boto>}
      {pregunta && <Dialeg titol={`Vols eliminar «${a.nom}»?`} perill accio="Elimina-la" onTanca={() => setPregunta(false)} onAccio={() => void elimina()}>S'esborra tot el que s'hi ha trobat, amb les imatges i els vídeos. No es pot desfer.</Dialeg>}
    </div>
  )
}
