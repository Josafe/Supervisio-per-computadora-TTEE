import type { ReactNode } from 'react'
import { fotoFitxa, type Fitxa, type Lloc } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { useDades } from '../dades.ts'
import { descriu, grupDe, GRUPS } from '../grups.ts'
import { LLOCS, pes } from '../text.ts'
import { Finestra, Punt, TiraMesos } from '../ui.tsx'

/** La fitxa d'una espècie (RF-35). children: el que s'hi pot fer des d'on s'ha obert, sota la foto. */
export function FinestraFitxa({ especie, lloc, onTanca, children }: { especie: string; lloc: Lloc; onTanca: () => void; children?: ReactNode }) {
  const { nom } = useCataleg()
  return <Finestra titol={nom(especie)} onTanca={onTanca}><CosFitxa especie={especie} lloc={lloc}>{children}</CosFitxa></Finestra>
}

export function CosFitxa({ especie, lloc, children }: { especie: string; lloc: Lloc; children?: ReactNode }) {
  const { fitxa, info } = useCataleg(), e = fitxa(especie), ara = info(especie, lloc)
  const { dades: f, error } = useDades<Fitxa>(e?.fitxa ? `/fitxes/${encodeURIComponent(especie)}` : null)
  const grup = grupDe(e, lloc)
  const xifres = f ? [['Fa', f.llargada && `${f.llargada.replace('.', ',')} cm`], ['Pesa', pes(f.pes)], ['Menja', f.menu], ['Al món', f.conservacio]].filter(([, v]) => v) : []
  const apartats = f ? [['Com és', f.com_es], ['On viu', f.on_viu], ['Què menja', f.menja], ['Com cria', f.cria]].filter(([, v]) => v) : []
  return (
    <div className="flex flex-col gap-4">
      {f?.foto && (
        <figure className="flex flex-col gap-1">
          <img src={fotoFitxa(especie)} alt={especie} className="max-h-72 w-full rounded-lg bg-tinta object-contain" />
          <figcaption className="text-[13px] text-gris">Imatge: {f.foto_autor}, <a href={f.foto_pagina} target="_blank" rel="noreferrer" className="underline">{f.foto_llicencia}, Wikimedia Commons</a></figcaption>
        </figure>
      )}
      {children}
      <div>
        <i className="text-gris">{especie}</i>
        <p className="mt-1 flex items-center gap-2"><Punt grup={grup} />{GRUPS[grup][0]}</p>
        <p className="text-sm text-gris">{descriu(e, lloc)}</p>
      </div>
      {e?.propi != null && <p>{e.propi || 'L\'ha afegit algú des de l\'aplicació, sense descripció.'}</p>}
      {xifres.length > 0 && <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 [&>dt]:text-gris">{xifres.map(([t, v]) => <div key={t} className="contents"><dt>{t}</dt><dd>{v}</dd></div>)}</dl>}
      {f?.resum && <p>{f.resum}</p>}
      {apartats.map(([t, v]) => <section key={t}><h3 className="text-base">{t}</h3><p>{v}</p></section>)}
      {ara?.mesos.some(Boolean) && <section><h3 className="mb-2 text-base">Quan s'observa al {LLOCS[lloc]}</h3><div className="max-w-80"><TiraMesos lloc={lloc} mesos={ara.mesos} ara={new Date().getMonth() + 1} alt={36} /></div></section>}
      {error && <p role="alert" className="text-avis">No s'ha pogut carregar la fitxa: {error.message.toLowerCase()}.</p>}
      {e && !e.fitxa && e.propi == null && <p className="text-gris">D'aquesta espècie encara no tenim fitxa.</p>}
      {f?.article && <p className="text-[13px] text-gris">Text escurçat de l'article «<a href={`https://ca.wikipedia.org/w/index.php?oldid=${f.revisio}`} target="_blank" rel="noreferrer" className="underline">{f.article}</a>», de la Viquipèdia (<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ca" target="_blank" rel="noreferrer" className="underline">CC BY-SA 4.0</a>).{f.llargada && ' Mida, pes i menjar: Storchová i Hořák, 2018.'}</p>}
    </div>
  )
}
