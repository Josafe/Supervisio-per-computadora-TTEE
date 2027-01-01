import { useEffect, useRef, useState } from 'react'
import { demana, missatge, type Vist } from '../api.ts'
import type { Grup } from '../grups.ts'
import { ajunta } from '../torns.ts'
import { comprimeix } from '../xarxa.ts'
import { Avis, Boto, Finestra, Punt } from '../ui.tsx'
import type { Mida } from '../descobriments.ts'
import type { Presa } from './AfegeixPropi.tsx'
import { Requadres, type VistAqui } from './Requadres.tsx'

const CADUCA = 150_000 // mil·lisegons: el primer cop es carreguen els models

const SENCERA = 4096, PETITA = 1280 // píxels de llarg: el que accepta el servidor per a una foto, i com les imatges del vídeo

/** La foto, dreta i de la mida que s'envia. Les d'aquí ja ho són, i tornar-les a comprimir en perdria detall. Al llenç es perd on s'ha fet, que la foto del telèfon pot portar apuntat. */
async function prepara(fitxer: Blob, feta: boolean, gran: number, estalvia: boolean): Promise<{ imatge: Blob; mida: Mida }> {
  const foto = await createImageBitmap(fitxer).catch(() => { throw new Error('Aquest fitxer no és cap foto que es pugui obrir') })
  if (feta) {
    const mida: Mida = [foto.width, foto.height]
    foto.close()
    return { imatge: fitxer, mida }
  }
  const escala = Math.min(1, gran / Math.max(foto.width, foto.height)), llenc = document.createElement('canvas')
  llenc.width = Math.round(foto.width * escala)
  llenc.height = Math.round(foto.height * escala)
  const pinzell = llenc.getContext('2d')!
  pinzell.imageSmoothingQuality = 'high'
  pinzell.drawImage(foto, 0, 0, llenc.width, llenc.height)
  foto.close()
  return { imatge: await comprimeix(llenc, estalvia, 0.9), mida: [llenc.width, llenc.height] }
}

/** El que s'ha fotografiat: una foto de l'aplicació de càmera del telèfon, que té tots els seus objectius i tot el zoom (RF-46), o una ràfega feta aquí (RF-53). */
export interface Fotos { fotos: File[]; millor: number; feta: boolean }

/** Què hi ha en una foto. No es desa. D'una ràfega es mira la més nítida, i se'n pot triar una altra. */
export function FotoTelefon({ fotos: { fotos, millor, feta }, torns, estalvia, tria, nom, grup, detall, onToca, onTanca }: {
  fotos: Fotos; torns: string[]; estalvia: boolean; tria: (vistos: Vist[]) => Vist[]; nom: (o: Vist) => string; grup: (o: Vist) => Grup; detall: (o: Vist, mida: Mida) => string
  onToca: (o: VistAqui) => void; onTanca: () => void
}) {
  const [foto, setFoto] = useState<{ url: string; presa: Presa; mida: Mida } | null>(null), [vistos, setVistos] = useState<Vist[]>([]), [falten, setFalten] = useState(true), [error, setError] = useState('')
  const que = useRef(torns), estalvi = useRef(estalvia), [cops, setCops] = useState(0), [quina, setQuina] = useState(millor), [originals, setOriginals] = useState<string[]>([]), fitxer = fotos[quina]!
  useEffect(() => { const adreces = fotos.map((f) => URL.createObjectURL(f)); setOriginals(adreces); return () => adreces.forEach((a) => URL.revokeObjectURL(a)) }, [fotos])
  useEffect(() => {
    const talla = new AbortController()
    let url = ''
    setError('')
    setVistos([]) // els requadres eren d'una altra
    setFalten(true)
    void (async () => {
      try {
        const { imatge, mida } = await prepara(fitxer, feta, SENCERA, estalvi.current)
        if (talla.signal.aborted) return
        url = URL.createObjectURL(imatge)
        setFoto({ url, presa: { imatge, tros: [0, 0, 1, 1] }, mida })
        let tots: Vist[] = []
        const [primer, ...altres] = new Set(que.current), petita = altres.length ? (await prepara(imatge, false, PETITA, estalvi.current)).imatge : imatge
        // Tota la foto només viatja un cop: els altres torns busquen coses grans, i el seu model ja l'encongiria.
        for (const torn of [`${primer}&detall=true`, ...altres]) {
          if (talla.signal.aborted) return
          const { objectes } = await demana<{ objectes: Vist[] }>(`/viu?${torn}`, { metode: 'POST', cos: altres.includes(torn) ? petita : imatge, senyal: talla.signal, caduca: CADUCA })
          tots = ajunta(objectes.map((o) => ({ ...o, rapid: false })), [tots]) // res no se n'ha anat: és la mateixa foto
          setVistos(tots)
        }
      } catch (e) { if (!talla.signal.aborted) setError(`${missatge(e)}.`) }
      if (!talla.signal.aborted) setFalten(false)
    })()
    return () => { talla.abort(); if (url) URL.revokeObjectURL(url) }
  }, [fitxer, cops])
  const veu = tria(vistos)
  return (
    <Finestra titol="Què hi ha a la foto" onTanca={onTanca}>
      <div className="flex flex-col gap-4">
        {error && <Avis>{error}</Avis>}
        {foto && <div className="relative mx-auto w-fit overflow-hidden rounded-lg"><img src={foto.url} alt="La foto que has fet" className="block max-h-[60dvh] max-w-full" />
          <Requadres vistos={veu} nom={nom} grup={grup} /></div>}
        {fotos.length > 1 && <div><p id="rafega" className="text-sm text-gris">S'han fet {fotos.length} fotos seguides i es mira la més nítida. Si l'animal es veu millor en una altra, toca-la.</p>
          <div role="group" aria-labelledby="rafega" className="mt-2 grid grid-cols-5 gap-1.5">{originals.map((url, i) => (
            <button key={url} type="button" aria-pressed={i === quina} aria-label={`Foto ${i + 1} de ${fotos.length}${i === millor ? ', la més nítida' : ''}`} onClick={() => setQuina(i)}
              className={`overflow-hidden rounded-md border-3 ${i === quina ? 'border-accent' : 'border-transparent'}`}><img src={url} alt="" className="block h-14 w-full object-cover" /></button>))}</div></div>}
        {foto && <ul>{veu.map((o, i) => (
          <li key={i} className="border-t border-linia py-1.5 first:border-t-0"><div className="flex items-center gap-3"><Punt grup={grup(o)} />
            <button type="button" onClick={() => onToca({ ...o, presa: { imatge: foto.presa.imatge, tros: o.caixa } })} className="min-h-11 flex-1 text-left text-accent underline-offset-2 hover:underline">{nom(o)}</button>
            <span className="text-gris tabular-nums">{Math.round(100 * (o.seguretat ?? o.confianca))} %</span></div>
            {detall(o, foto.mida) && <p className="text-sm text-gris">{detall(o, foto.mida)}</p>}</li>))}</ul>}
        <p role="status" className="text-gris">{falten ? "S'està mirant…" : !veu.length && !error ? (vistos.length ? 'Res del que has triat.' : 'Res que conegui.') : !veu.length ? 'La foto no es desa sola.' : 'Toca un nom per veure\'n la fitxa o desar-lo. La foto no es desa sola.'}</p>
        {foto && <div className="flex flex-wrap items-center gap-3">{error && <Boto estil="ple" onClick={() => setCops(cops + 1)}>Torna-ho a provar</Boto>}
          <a href={originals[quina]} download={fitxer.name || 'foto.jpg'} className="inline-flex min-h-11 items-center text-accent underline underline-offset-2">Desa la foto al telèfon</a></div>}
      </div>
    </Finestra>
  )
}
