import { useEffect, useRef, useState } from 'react'
import { demana, missatge, type Vist } from '../api.ts'
import type { Grup } from '../grups.ts'
import { ajunta } from '../torns.ts'
import { Avis, Boto, Finestra, Punt } from '../ui.tsx'
import type { Mida } from '../descobriments.ts'
import type { Presa } from './AfegeixPropi.tsx'
import { Requadres, type VistAqui } from './Requadres.tsx'

const CADUCA = 150_000 // mil·lisegons: el primer cop es carreguen els models

const GRAN = 1920 // el que accepta el servidor

/** La foto feta amb la càmera del telèfon, dreta i de la mida que s'envia. */
async function prepara(fitxer: Blob): Promise<{ imatge: Blob; mida: Mida }> {
  const foto = await createImageBitmap(fitxer).catch(() => { throw new Error('Aquest fitxer no és cap foto que es pugui obrir') })
  const escala = Math.min(1, GRAN / Math.max(foto.width, foto.height)), llenc = document.createElement('canvas')
  llenc.width = Math.round(foto.width * escala)
  llenc.height = Math.round(foto.height * escala)
  const pinzell = llenc.getContext('2d')!
  pinzell.imageSmoothingQuality = 'high'
  pinzell.drawImage(foto, 0, 0, llenc.width, llenc.height)
  foto.close()
  const imatge = await new Promise<Blob | null>((r) => llenc.toBlob(r, 'image/jpeg', 0.9))
  if (!imatge) throw new Error("No s'ha pogut preparar la foto")
  return { imatge, mida: [llenc.width, llenc.height] }
}

/** Què hi ha en una foto feta amb l'aplicació de càmera del telèfon, que té tots els seus objectius i tot el zoom (RF-46). No es desa. */
export function FotoTelefon({ fitxer, torns, tria, nom, grup, detall, onToca, onTanca }: {
  fitxer: Blob; torns: string[]; tria: (vistos: Vist[]) => Vist[]; nom: (o: Vist) => string; grup: (o: Vist) => Grup; detall: (o: Vist, mida: Mida) => string
  onToca: (o: VistAqui) => void; onTanca: () => void
}) {
  const [foto, setFoto] = useState<{ url: string; presa: Presa; mida: Mida } | null>(null), [vistos, setVistos] = useState<Vist[]>([]), [falten, setFalten] = useState(true), [error, setError] = useState('')
  const que = useRef(torns), [cops, setCops] = useState(0), [original, setOriginal] = useState('')
  useEffect(() => { const adreca = URL.createObjectURL(fitxer); setOriginal(adreca); return () => URL.revokeObjectURL(adreca) }, [fitxer])
  useEffect(() => {
    const talla = new AbortController()
    let url = ''
    setError('')
    setFalten(true)
    void (async () => {
      try {
        const { imatge, mida } = await prepara(fitxer)
        if (talla.signal.aborted) return
        url = URL.createObjectURL(imatge)
        setFoto({ url, presa: { imatge, tros: [0, 0, 1, 1] }, mida })
        let tots: Vist[] = []
        for (const torn of new Set(que.current)) {
          const { objectes } = await demana<{ objectes: Vist[] }>(`/viu?${torn}`, { metode: 'POST', cos: imatge, senyal: talla.signal, caduca: CADUCA })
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
        {error && foto && <div className="flex flex-wrap items-center gap-3"><Boto estil="ple" onClick={() => setCops(cops + 1)}>Torna-ho a provar</Boto>
          <a href={original} download={fitxer instanceof File ? fitxer.name : 'foto.jpg'} className="inline-flex min-h-11 items-center text-accent underline underline-offset-2">Desa la foto al telèfon</a></div>}
        {foto && <div className="relative mx-auto w-fit overflow-hidden rounded-lg"><img src={foto.url} alt="La foto que has fet" className="block max-h-[60dvh] max-w-full" />
          <Requadres vistos={veu} nom={nom} grup={grup} /></div>}
        {foto && <ul>{veu.map((o, i) => (
          <li key={i} className="border-t border-linia py-1.5 first:border-t-0"><div className="flex items-center gap-3"><Punt grup={grup(o)} />
            <button type="button" onClick={() => onToca({ ...o, presa: { imatge: foto.presa.imatge, tros: o.caixa } })} className="min-h-11 flex-1 text-left text-accent underline-offset-2 hover:underline">{nom(o)}</button>
            <span className="text-gris tabular-nums">{Math.round(100 * (o.seguretat ?? o.confianca))} %</span></div>
            {detall(o, foto.mida) && <p className="text-sm text-gris">{detall(o, foto.mida)}</p>}</li>))}</ul>}
        <p role="status" className="text-gris">{falten ? "S'està mirant…" : !veu.length && !error ? (vistos.length ? 'Res del que has triat.' : 'Res que conegui.') : !veu.length ? 'La foto no es desa sola.' : 'Toca un nom per veure\'n la fitxa o desar-lo. La foto no es desa sola.'}</p>
      </div>
    </Finestra>
  )
}
