import { useEffect, useRef, useState, type FormEvent, type PointerEvent } from 'react'
import { demana, missatge, type Mena, type Propi } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { GRUPS_ANIMAL, MENES } from '../text.ts'
import { Avis, Boto, Finestra } from '../ui.tsx'

export type Tros = [number, number, number, number]
/** Una imatge aturada, i el tros on hi ha la cosa. */
export interface Presa { imatge: Blob; tros: Tros }

const CERCA: Record<Mena, [string, string]> = {
  animal: ['Nom científic', 'Amb el nom científic, l\'aplicació el pot reconèixer. Si no el saps, deixa-ho buit i es completa després.'],
  planta: ['Nom científic', 'Amb el nom científic, la prova en viu la pot reconèixer. Si no el saps, deixa-ho buit i es completa després.'],
  objecte: ['Nom en anglès', 'El cercador només entén l\'anglès. Si no el saps, deixa-ho buit i es completa després.'],
}

/** Afegir una cosa que l'aplicació no coneix, o canviar-ne una d'afegida (RF-36). */
export function AfegeixPropi({ presa, propi, mena: inicial = 'animal', convidat = false, onFet, onTanca }: {
  presa?: Presa; propi?: Propi; mena?: Mena; convidat?: boolean; onFet: (propi: { nom: string; mena: Mena; cerca: string; acceptat: boolean }) => void; onTanca: () => void
}) {
  const [mena, setMena] = useState<Mena>(propi?.mena ?? inicial), [nom, setNom] = useState(propi?.nom ?? ''), [cerca, setCerca] = useState(propi?.cerca ?? '')
  const [grup, setGrup] = useState(propi?.grup || 'ocell'), [descripcio, setDescripcio] = useState(propi?.descripcio ?? ''), [avisa, setAvisa] = useState(propi?.avisa ?? false)
  const [tros, setTros] = useState<Tros>(presa?.tros ?? [0, 0, 1, 1]), [amb, setAmb] = useState(true)
  const [ocupat, setOcupat] = useState(false), [error, setError] = useState(''), fet = useRef<number | null>(null)
  const { refresca } = useCataleg()
  const desa = async (e: FormEvent) => {
    e.preventDefault()
    setOcupat(true)
    setError('')
    const dades = { nom, cerca, grup: mena === 'animal' ? grup : '', descripcio, avisa: mena === 'animal' && avisa }
    try {
      let acceptat = true
      if (propi) await demana(`/propis/${propi.id}`, { metode: 'PATCH', dades })
      else if (fet.current === null) {
        const nou = await demana<{ id: number; acceptat: boolean }>('/propis', { metode: 'POST', dades: { ...dades, mena } })
        fet.current = nou.id // si després falla la foto, no s'ha de tornar a crear
        acceptat = nou.acceptat
      }
      if (presa && amb && fet.current !== null) await enviaFoto(fet.current, presa.imatge, tros)
      if (!convidat) refresca()
      onFet({ nom: nom.trim(), mena, cerca: cerca.trim(), acceptat })
    } catch (motiu) {
      setError(`${fet.current !== null ? `«${nom.trim()}» ja està afegit, però la foto no s'ha desat: ` : ''}${missatge(motiu)}.`)
    } finally { setOcupat(false) }
  }
  return (
    <Finestra titol={propi ? (propi.acceptat ? 'Canvia-ho' : 'Mira-ho i accepta-ho') : 'Afegeix una cosa nova'} onTanca={onTanca}>
      <form onSubmit={desa} className="flex flex-col gap-4">
        {presa && <>
          {amb && <TriaTros imatge={presa.imatge} tros={tros} canvia={setTros} />}
          <label className="flex items-center gap-2.5"><input type="checkbox" checked={amb} onChange={(e) => setAmb(e.target.checked)} className="size-5 accent-accent" />Desa també la foto del tros marcat. Les persones es tapen.</label>
        </>}
        {!propi && <div role="group" aria-label="Què és" className="segment">{(Object.keys(MENES) as Mena[]).map((m) => (
          <button key={m} type="button" aria-pressed={mena === m} onClick={() => setMena(m)}>{MENES[m].un}</button>))}</div>}
        <label className="etiqueta-camp">Com es diu
          <input type="text" required minLength={2} maxLength={60} value={nom} onChange={(e) => setNom(e.target.value)} className="camp mt-1" /></label>
        {mena === 'animal' && <label className="etiqueta-camp">Quina mena d'animal és
          <select value={grup} onChange={(e) => setGrup(e.target.value)} className="camp mt-1">{Object.entries(GRUPS_ANIMAL).map(([g, text]) => <option key={g} value={g}>{text}</option>)}</select></label>}
        <label className="etiqueta-camp">{CERCA[mena][0]}, si el saps
          <input type="text" maxLength={60} value={cerca} onChange={(e) => setCerca(e.target.value)} autoCapitalize="none" spellCheck={false} placeholder={mena === 'objecte' ? 'fishing net' : mena === 'planta' ? 'Phragmites australis' : 'Himantopus himantopus'} className="camp mt-1 placeholder:text-gris" />
          <span className="mt-1 block">{CERCA[mena][1]}</span></label>
        <label className="etiqueta-camp">Descripció
          <textarea maxLength={500} rows={3} value={descripcio} onChange={(e) => setDescripcio(e.target.value)} className="camp mt-1 py-2" /></label>
        {mena === 'animal' && !convidat && <label className="flex items-center gap-2.5"><input type="checkbox" checked={avisa} onChange={(e) => setAvisa(e.target.checked)} className="size-5 accent-accent" />Que avisi sempre que surti</label>}
        {error && <Avis>{error}</Avis>}
        <div className="flex flex-wrap justify-end gap-2">
          <Boto onClick={onTanca}>{fet.current !== null ? 'Deixa-ho sense foto' : 'Cancel·la'}</Boto>
          <Boto type="submit" estil="ple" disabled={ocupat}>{ocupat ? 'Desant…' : fet.current !== null ? 'Torna a provar la foto' : propi ? (propi.acceptat ? 'Desa' : 'Accepta') : convidat ? 'Proposa-ho' : 'Afegeix'}</Boto>
        </div>
      </form>
    </Finestra>
  )
}

/** S'envia la imatge sencera, perquè el servidor hi trobi la gent, i en desa el tros. */
export const enviaTros = (cami: string, metode: 'POST' | 'PUT', { imatge, tros: [x1, y1, x2, y2] }: Presa) => demana(`${cami}?${new URLSearchParams({ x1: String(x1), y1: String(y1), x2: String(x2), y2: String(y2) })}`, { metode, cos: imatge })
export const enviaFoto = (id: number, imatge: Blob, tros: Tros) => enviaTros(`/propis/${id}/fotos`, 'POST', { imatge, tros })

/** La foto, amb un requadre que es torna a fer arrossegant. */
function TriaTros({ imatge, tros: [x1, y1, x2, y2], canvia }: { imatge: Blob; tros: Tros; canvia: (tros: Tros) => void }) {
  const [src, setSrc] = useState(''), inici = useRef<[number, number] | null>(null)
  useEffect(() => { const adreca = URL.createObjectURL(imatge); setSrc(adreca); return () => URL.revokeObjectURL(adreca) }, [imatge])
  const on = (e: PointerEvent<HTMLDivElement>): [number, number] => {
    const r = e.currentTarget.getBoundingClientRect(), dins = (v: number) => Math.min(1, Math.max(0, v))
    return [dins((e.clientX - r.left) / r.width), dins((e.clientY - r.top) / r.height)]
  }
  const p = (n: number) => `${100 * n}%`
  return (
    <div>
      <div className="relative w-full touch-none overflow-hidden rounded-lg bg-tinta select-none"
        onPointerDown={(e) => { inici.current = on(e); e.currentTarget.setPointerCapture(e.pointerId) }} onPointerUp={() => { inici.current = null }}
        onPointerMove={(e) => {
          if (!inici.current) return
          const [a, b] = inici.current, [x, y] = on(e)
          if (Math.abs(x - a) > 0.03 && Math.abs(y - b) > 0.03) canvia([Math.min(a, x), Math.min(b, y), Math.max(a, x), Math.max(b, y)])
        }}>
        {src && <img src={src} alt="La imatge aturada" draggable={false} className="block w-full" />}
        <span aria-hidden className="pointer-events-none absolute rounded border-3 border-white shadow-[0_0_0_2000px_rgb(11_26_34_/_0.5)]" style={{ left: p(x1), top: p(y1), width: p(x2 - x1), height: p(y2 - y1) }} />
      </div>
      <p className="mt-1.5 flex items-center justify-between gap-2 text-sm text-gris">Per marcar un altre tros, arrossega sobre la foto.<button type="button" onClick={() => canvia([0, 0, 1, 1])} className="min-h-9 flex-none font-semibold text-accent">Tota la foto</button></p>
    </div>
  )
}
