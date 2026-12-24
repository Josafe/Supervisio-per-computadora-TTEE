import { useState } from 'react'
import { retall, type EspecieVista } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { useDades } from '../dades.ts'
import { PAGINA } from '../marc.tsx'
import { avui, csv, dia, mesDe, pla, quants } from '../text.ts'
import { Avis, Boto, Capcalera, Carregant, ErrorServidor, Etiqueta, Miniatura, TiraMesos } from '../ui.tsx'

type Mostra = 'totes' | 'avisen' | 'confirmades'
type Periode = 'sempre' | 'any' | 'dates'

export function Especies() {
  const { nom, info } = useCataleg()
  const [text, setText] = useState(''), [mostra, setMostra] = useState<Mostra>('totes'), [periode, setPeriode] = useState<Periode>('sempre')
  const [des, setDes] = useState(''), [fins, setFins] = useState('')
  const params = new URLSearchParams()
  if (periode === 'any') params.set('des_de', `${avui().slice(0, 4)}-01-01`)
  if (periode === 'dates' && des) params.set('des_de', des)
  if (periode === 'dates' && fins) params.set('fins_a', fins)
  const { dades, error, refresca } = useDades<EspecieVista[]>(`/especies?${params}`, () => 30_000)
  const veu = (dades ?? []).filter((e) => (pla(e.especie).includes(pla(text)) || pla(nom(e.especie)).includes(pla(text)))
    && (mostra === 'totes' || (mostra === 'avisen' ? e.avisen : e.confirmades) > 0))

  const baixa = () => {
    const files = veu.map((e) => [nom(e.especie), e.especie, e.vegades, e.sentides, e.confirmades, e.avisen, e.primera, e.ultima])
    const contingut = csv([['nom', 'especie', 'trobats', 'nomes_sentits', 'confirmats', 'avisos', 'primera_vegada', 'ultima_vegada'], ...files])
    const adreca = URL.createObjectURL(new Blob(['\ufeff', contingut], { type: 'text/csv;charset=utf-8' })) // la marca inicial és perquè l'Excel llegeixi els accents
    Object.assign(document.createElement('a'), { href: adreca, download: `especies_${avui()}.csv` }).click()
    setTimeout(() => URL.revokeObjectURL(adreca), 1000)
  }

  return (
    <div className={PAGINA}>
      <title>Espècies · Fauna del Delta</title>
      <Capcalera titol="Espècies" sota={`${dades ? `${quants(dades.length, 'espècie trobada', 'espècies trobades')}. ` : ''}«Trobats» compta animals que es veuen o se senten: el mateix animal hi pot sortir més d'una vegada.`}>
        <Boto icona="baixa" disabled={!veu.length} onClick={baixa}>Baixa-ho en CSV</Boto>
      </Capcalera>
      <div className="flex flex-wrap items-end gap-3.5">
        <label className="etiqueta-camp max-w-90 flex-[1_1_220px]">Cerca una espècie<input type="search" value={text} onChange={(e) => setText(e.target.value)} className="camp mt-1" /></label>
        <label className="etiqueta-camp">Mostra<select value={mostra} onChange={(e) => setMostra(e.target.value as Mostra)} className="camp mt-1">
          <option value="totes">Totes</option><option value="avisen">Només les que avisen</option><option value="confirmades">Només confirmades</option></select></label>
        <label className="etiqueta-camp">Període<select value={periode} onChange={(e) => setPeriode(e.target.value as Periode)} className="camp mt-1">
          <option value="sempre">Sempre</option><option value="any">Aquest any</option><option value="dates">Tria les dates</option></select></label>
        {periode === 'dates' && <>
          <label className="etiqueta-camp">Des del<input type="date" value={des} max={fins || undefined} onChange={(e) => setDes(e.target.value)} className="camp mt-1" /></label>
          <label className="etiqueta-camp">Fins al<input type="date" value={fins} min={des || undefined} onChange={(e) => setFins(e.target.value)} className="camp mt-1" /></label></>}
      </div>
      {error && dades && <Avis>La llista no s'actualitza: {error.message.toLowerCase()}.</Avis>}
      {!dades ? (error ? <ErrorServidor error={error} torna={refresca} /> : <Carregant que="les espècies" />)
        : !veu.length ? <p className="caixa p-6 text-gris">{dades.length ? 'Cap espècie compleix aquests filtres.' : periode === 'sempre' ? "Encara no s'ha vist cap animal." : "No s'ha vist cap animal en aquest període."}</p> : <>
          <div className="caixa overflow-x-auto px-5 pt-3.5 pb-1">
            <table className="w-full min-w-[820px] text-left tabular-nums">
              <thead><tr className="text-sm text-gris [&>th]:pr-7 [&>th]:pb-2 [&>th]:font-semibold"><th scope="col" className="w-[36%]">Espècie</th><th scope="col" className="w-[26%]">Quan s'observa al Delta</th>
                <th scope="col" className="text-right">Trobats</th><th scope="col" className="text-right">Confirmats</th><th scope="col">Última vegada</th></tr></thead>
              <tbody>{veu.map((e) => {
                const i = info(e.especie), avisa = e.avisen > 0
                return (
                  <tr key={e.especie} className="border-t border-linia [&>*]:py-2.5 [&>*]:pr-7">
                    <th scope="row" className="font-normal"><div className="flex items-center gap-3.5"><Miniatura src={e.objecte ? retall(e.objecte) : null} className="h-13.5 w-18" />
                      <div className="flex min-w-0 flex-col gap-0.5"><span className="font-semibold">{nom(e.especie)}</span><i className="text-gris">{e.especie}</i>
                        {avisa && <Etiqueta to="avis">{i?.vigilada ? 'Vigilada' : 'Inesperada'}</Etiqueta>}</div></div></th>
                    <td><div className="max-w-60">{i ? <TiraMesos mesos={i.mesos} ara={mesDe(e.ultima)} to={avisa ? 'avis' : 'ok'} alt={28} /> : <span className="text-sm text-gris">No és a la llista del Delta</span>}</div></td>
                    <td className="text-right">{e.vegades.toLocaleString('ca')}{e.sentides > 0 && <span className="block text-sm whitespace-nowrap text-gris">{e.sentides === e.vegades ? 'només pel so' : `${e.sentides.toLocaleString('ca')} pel so`}</span>}</td><td className="text-right">{e.confirmades.toLocaleString('ca')}</td><td>{dia(e.ultima) || 'Sense data'}</td>
                  </tr>
                )
              })}</tbody>
            </table>
          </div>
          <p className="text-sm text-gris">Les barres són les observacions publicades a GBIF per a la zona del Delta; el mes destacat és el de l'última vegada. Les dubtoses no surten aquí fins que algú les repassa.</p>
        </>}
    </div>
  )
}
