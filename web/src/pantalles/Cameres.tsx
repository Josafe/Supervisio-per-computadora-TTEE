import { fotoCamera, type Camera, type Tipus } from '../api.ts'
import { edicioDe, escolta, esTria } from '../configurador/model.ts'
import { ZonesDe } from '../configurador/Zones.tsx'
import { useDades } from '../dades.ts'
import { Icona } from '../icones.tsx'
import { PAGINA } from '../marc.tsx'
import { CONNEXIO, dia, NOMS_TIPUS, quants, LLOCS, majuscula } from '../text.ts'
import { Avis, Capcalera, Carregant, Enllac, ErrorServidor, Etiqueta } from '../ui.tsx'

export function Cameres() {
  const { dades, error, refresca } = useDades<Camera[]>('/cameres', (d) => (d?.some((c) => c.foto.estat === 'pendent') ? 1500 : d?.some((c) => c.directe) ? 5000 : 15_000))
  return (
    <div className={PAGINA}>
      <title>Càmeres · Fauna del Delta</title>
      <Capcalera titol="Càmeres" sota="Cada càmera té les seves zones i les seves regles.">
        <div className="flex flex-wrap gap-2"><Enllac a="/viu">Prova en viu</Enllac><Enllac a="/cameres/nova" estil="ple" icona="mes">Afegeix una càmera</Enllac></div></Capcalera>
      {error && dades && <Avis>La llista no s'actualitza: {error.message.toLowerCase()}.</Avis>}
      {!dades ? (error ? <ErrorServidor error={error} torna={refresca} /> : <Carregant que="les càmeres" />)
        : !dades.length ? (
          <div className="caixa flex flex-col items-start gap-2 p-7"><h2 className="text-xl">Encara no hi ha cap càmera</h2>
            <p className="max-w-140 text-gris">Una càmera és un lloc que vols vigilar. Afegeix-ne una amb una foto del lloc, digues què ha de mirar i dibuixa-hi les zones.</p></div>
        ) : <div className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,310px),1fr))] gap-5">{dades.map((c) => <Targeta key={c.id} camera={c} />)}</div>}
    </div>
  )
}

function Targeta({ camera: c }: { camera: Camera }) {
  const src = fotoCamera(c), { regles, mira } = edicioDe(c.filtres), sent = escolta(c.filtres)
  const tipus = (Object.keys(regles) as Tipus[]).filter((t) => regles[t]!.activa && esTria(t, mira)).map((t) => NOMS_TIPUS[t].molts.toLowerCase())
  const text = tipus.length ? new Intl.ListFormat('ca').format(tipus) : 'res'
  return (
    <article className="caixa flex flex-col overflow-hidden">
      <div className="relative flex aspect-16/10 items-center justify-center bg-tinta text-[#b8c7d0]">
        {src ? <><img src={src} alt={`Imatge de la càmera ${c.nom}`} className="absolute inset-0 h-full w-full" /><ZonesDe filtres={c.filtres} /></>
          : c.foto.estat === 'pendent' ? 'Mirant la foto…' : <span className="flex flex-col items-center gap-1"><Icona nom="cameres" mida={32} />Sense foto</span>}
          {c.connexio && <span className="absolute top-2.5 left-2.5 flex flex-wrap gap-1.5"><Etiqueta to={CONNEXIO[c.connexio.estat][1]}>{CONNEXIO[c.connexio.estat][0]}</Etiqueta>
            {c.connexio.problema && <Etiqueta to="avis">{c.connexio.problema.titol}</Etiqueta>}</span>}
      </div>
      <div className="flex flex-1 flex-col gap-3 px-4.5 pt-4 pb-4.5">
        <div className="flex items-center justify-between gap-2.5"><h2 className="min-w-0 text-lg wrap-anywhere">{c.nom}</h2>
          {c.avisos ? <Etiqueta to="avis">{quants(c.avisos, 'avís', 'avisos')}</Etiqueta> : <span className="text-sm text-gris">Cap avís pendent</span>}</div>
        <dl className="grid grid-cols-[auto_1fr] gap-x-3.5 gap-y-1 text-sm [&>dt]:text-gris">
          <dt>Lloc</dt><dd>{majuscula(LLOCS[c.filtres.lloc ?? 'ebre'])}</dd>
          <dt>Mira</dt><dd>{text[0]!.toUpperCase() + text.slice(1)}</dd>
          <dt>Fitxers</dt><dd>{mira === 'animals' ? `Fotos${sent ? ' i gravacions' : ''}` : sent ? 'Fotos, vídeos i gravacions' : 'Fotos i vídeos, sense so'}</dd>
          <dt>Última anàlisi</dt><dd>{c.ultima ? dia(c.ultima.data ?? c.ultima.acabada) : 'Encara cap'}</dd>
        </dl>
        <div className="mt-auto grid grid-cols-2 gap-2"><Enllac a={`/cameres/${c.id}`}>Configura</Enllac><Enllac a={`/analisis?camera=${c.id}`}>Analitza</Enllac></div>
      </div>
    </article>
  )
}
