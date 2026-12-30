import { useState } from 'react'
import { demana, fotoFitxa, missatge, type Camera, type Fitxa, type Lloc, type Vist } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { ambOrdre } from '../configurador/model.ts'
import { useDades } from '../dades.ts'
import { descriu } from '../grups.ts'
import { frase } from '../plomatge.ts'
import { esPlanta, pes, percentatge, queEs, segurQue } from '../text.ts'
import { Avis, Boto, Finestra, Miniatura } from '../ui.tsx'
import type { Presa } from './AfegeixPropi.tsx'
import { DesaVist } from './Colleccio.tsx'
import { CosFitxa } from './Fitxa.tsx'

/** Què és una cosa que s'ha tocat a la prova en viu, i què se'n pot fer. */
export function Detall({ vist, presa, lloc, cameres, camera, onCanvi, onNoHoEs, onTanca }: {
  vist: Vist; presa: Presa | null; lloc: Lloc; cameres: Camera[] | null; camera: Camera | undefined; onCanvi: () => void; onNoHoEs: () => void; onTanca: () => void
}) {
  const { nom } = useCataleg(), segur = segurQue(vist)
  const [especie, setEspecie] = useState(segur ? vist.especie : null)
  return (
    <Finestra titol={especie ? nom(especie) : queEs(vist, nom)} onTanca={onTanca}>
      <div className="flex flex-col gap-5">
        {!segur && vist.podria_ser.length > 0 && <div>
          <p>No n'està prou segur. Compara'l amb les fotos i tria quin és:</p>
          <Semblants vist={vist} lloc={lloc} triada={especie} onTria={setEspecie} />
        </div>}
        {especie === vist.especie && frase(vist) && <p>{frase(vist).replace('encara no', 'no')}</p>}
        {especie && <DesaVist key={`desa ${especie}`} especie={especie} presa={presa} />}
        {especie ? <CosFitxa key={especie} especie={especie} lloc={lloc} /> : vist.descripcio ? <p>{vist.descripcio}</p> : !vist.podria_ser.length && <p className="text-gris">No en sabem res més.</p>}
        {!!cameres?.length && vist.mena !== 'persona' && (especie || !vist.podria_ser.length) && <Ordres vist={vist} especie={especie} cameres={cameres} camera={camera} onCanvi={onCanvi} />}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-linia pt-4"><span className="text-gris">No és això, o no hi ha el que és?</span><Boto icona="mes" onClick={onNoHoEs}>Afegeix-ho</Boto></div>
      </div>
    </Finestra>
  )
}

/** Les espècies que més s'hi assemblen, de costat, perquè triï qui ho mira (RF-49). */
function Semblants({ vist, lloc, triada, onTria }: { vist: Vist; lloc: Lloc; triada: string | null; onTria: (especie: string) => void }) {
  return <ul className="mt-2 flex flex-col gap-2">{vist.podria_ser.map(([e, valor]) => <Semblant key={e} especie={e} valor={valor} lloc={lloc} triada={triada === e} onTria={() => onTria(e)} />)}</ul>
}

function Semblant({ especie, valor, lloc, triada, onTria }: { especie: string; valor: number; lloc: Lloc; triada: boolean; onTria: () => void }) {
  const { nom, fitxa } = useCataleg(), e = fitxa(especie), { dades: f } = useDades<Fitxa>(e?.fitxa ? `/fitxes/${encodeURIComponent(especie)}` : null)
  const mida = [f?.llargada && `${f.llargada.replace('.', ',')} cm`, f && pes(f.pes)].filter(Boolean).join(', ')
  return (
    <li><button type="button" aria-pressed={triada} onClick={onTria} className={`flex w-full items-start gap-3 rounded-lg border p-2.5 text-left ${triada ? 'border-accent bg-accent-clar' : 'border-vora'}`}>
      <Miniatura src={e?.fitxa ? fotoFitxa(especie) : null} className="size-24" />
      <span className="flex min-w-0 flex-1 flex-col gap-0.5">
        <span className="flex items-baseline justify-between gap-2"><b className="font-semibold wrap-anywhere">{nom(especie)}</b><span className="text-gris tabular-nums">{percentatge(Math.round(100 * valor) / 100)}</span></span>
        {mida && <span className="text-sm">{mida}</span>}
        <span className="line-clamp-4 text-sm text-gris">{f?.com_es || descriu(e, lloc)}</span>
      </span></button></li>
  )
}

/** Dir a una càmera què n'ha de fer a partir d'ara. */
function Ordres({ vist, especie, cameres, camera, onCanvi }: { vist: Vist; especie: string | null; cameres: Camera[]; camera: Camera | undefined; onCanvi: () => void }) {
  const { regla, nom, fitxa } = useCataleg()
  const [quina, setQuina] = useState(camera?.id ?? cameres[0]!.id), [ocupat, setOcupat] = useState(false), [fet, setFet] = useState(''), [error, setError] = useState('')
  const seva = cameres.find((c) => c.id === quina) ?? cameres[0]!, que = { especie, nom: vist.nom }, com = especie ? nom(especie) : queEs(vist, nom)
  if ((especie ? esPlanta(fitxa(especie)?.grup) : vist.mena === 'planta') || !ambOrdre(seva.filtres, que, 'avisa', regla)) return <p className="border-t border-linia pt-4 text-sm text-gris">Les regles de les càmeres encara no saben mirar això: només es busca a la prova en viu.</p>
  const nomesOcells = especie && (seva.filtres.mira ?? 'ocells') === 'ocells' && fitxa(especie)?.grup !== 'ocell'
  const mana = async (ordre: 'avisa' | 'ignora') => {
    setOcupat(true)
    setFet('')
    setError('')
    try {
      await demana(`/cameres/${seva.id}`, { metode: 'PATCH', dades: { filtres: ambOrdre(seva.filtres, que, ordre, regla) } })
      setFet(ordre === 'avisa' ? `«${seva.nom}» avisarà quan hi surti: ${com}.` : `«${seva.nom}» ja no en dirà res: ${com}.`)
      onCanvi()
    } catch (e) { setError(`${missatge(e)}.`) } finally { setOcupat(false) }
  }
  return (
    <div className="flex flex-col gap-2.5 border-t border-linia pt-4">
      <h3 className="text-base">Què n'ha de fer la càmera</h3>
      <select aria-label="Càmera" value={seva.id} onChange={(e) => { setQuina(Number(e.target.value)); setFet('') }} className="camp">{cameres.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}</select>
      <div className="flex flex-wrap gap-2"><Boto disabled={ocupat} onClick={() => mana('avisa')}>Avisa quan surti</Boto><Boto disabled={ocupat} onClick={() => mana('ignora')}>No m'interessa</Boto></div>
      {nomesOcells && <p className="text-sm text-gris">Aquesta càmera només mira ocells. Perquè el trobi, tria «Tots els animals» a les seves regles.</p>}
      {fet && <p role="status" className="rounded-lg bg-be-clar px-3.5 py-2.5 text-be">{fet}</p>}
      {error && <Avis>{error}</Avis>}
    </div>
  )
}
