import { Link } from 'react-router'
import { fotoCamera, retall, type Analisi, type Camera, type EspecieVista, type Objecte, type PerRepassar } from '../api.ts'
import { useCataleg } from '../cataleg.tsx'
import { fotosDe } from '../colleccio.ts'
import { useDades } from '../dades.ts'
import { PAGINA } from '../marc.tsx'
import { CONNEXIO, deMes, ETIQUETES, MESOS, percentatge, quants, sIdentifica, LLOCS } from '../text.ts'
import { Barra, Capcalera, Carregant, Enllac, ErrorServidor, Etiqueta, Miniatura, TiraMesos } from '../ui.tsx'

const CADA = () => 10_000

export function Inici() {
  const pendents = useDades<PerRepassar>('/repas?limit=6', CADA)
  const cameres = useDades<Camera[]>('/cameres', CADA)
  const { dades } = pendents
  return (
    <div className={PAGINA}>
      <title>Inici · Fauna del Delta</title>
      {!dades ? (pendents.error ? <ErrorServidor error={pendents.error} torna={pendents.refresca} /> : <Carregant que="els avisos" />) : <>
        <Capcalera titol={dades.total ? `${quants(dades.total, 'cas', 'casos')} per repassar` : 'Tot repassat'}
          sota={dades.total ? resum(dades.total, dades.casos.map((cas) => cas[0]!), cameres.dades) : 'No queda cap avís ni cap dubte pendent.'}>
          {dades.total ? <Enllac a="/repas" estil="ple" icona="fletxa">Comença el repàs</Enllac>
            : cameres.dades?.length === 0 ? <Enllac a="/cameres/nova" estil="ple" icona="mes">Afegeix la primera càmera</Enllac>
              : <Enllac a="/analisis" estil="ple">Analitza més fotos</Enllac>}
        </Capcalera>
        {dades.total > 0 && (
          <section aria-label="Pendents" className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,300px),1fr))] gap-4.5">
            {dades.casos.map((cas) => <Targeta key={cas[0]!.id} objecte={cas[0]!} grup={cas.length} />)}
          </section>
        )}
      </>}
      <div className="grid gap-4.5 lg:grid-cols-3">
        <LesCameres cameres={cameres.dades} />
        <Vistes />
        <EnMarxa />
      </div>
    </div>
  )
}

function resum(total: number, primers: Objecte[], cameres: Camera[] | null): string {
  // Els avisos van primer: si dels primers n'hi ha algun que no avisa, ja s'han vist tots.
  const avisen = primers.filter((o) => ETIQUETES[o.resultat]?.to === 'avis').length
  const parts = avisen < primers.length || primers.length === total
    ? [avisen && quants(avisen, 'avís', 'avisos'), total - avisen && quants(total - avisen, 'dubte', 'dubtes')].filter(Boolean).join(' i ')
    : 'Primer surten els avisos i després els dubtes'
  const amb = cameres?.filter((c) => c.per_repassar) ?? []
  return amb.length === 1 && amb[0]!.per_repassar === total ? `${parts}, tots de la càmera ${amb[0]!.nom}.` : `${parts}.`
}

/** La targeta d'un avís, d'un dubte o d'un grup de dubtes, amb la imatge del més clar. */
function Targeta({ objecte: o, grup }: { objecte: Objecte; grup: number }) {
  const { nom, info } = useCataleg()
  const etiqueta = ETIQUETES[o.resultat], especie = info(o.proposada, o.lloc), to = etiqueta?.to ?? 'cua'
  const alMes = o.mes && especie ? especie.mesos[o.mes - 1] : undefined
  if (grup > 1) return (
    <Link to={`/repas?objecte=${o.id}`} className="caixa flex flex-col overflow-hidden hover:border-camp">
      <img src={retall(o.id)} alt="" className="aspect-3/2 w-full bg-tinta object-cover" />
      <div className="flex flex-1 flex-col gap-2.5 px-4 pt-3.5 pb-4">
        <Etiqueta to="cua">Grup dubtós</Etiqueta>
        <b className="block text-[17px] leading-tight font-semibold tracking-[-0.02em]">{grup} deteccions {o.tipus === 'animal' ? 'dubtoses' : 'alhora'}</b>
        <span className="text-sm text-gris wrap-anywhere">Es repassen juntes. {o.camera_nom ? `Càmera ${o.camera_nom}` : o.analisi_nom}</span>
      </div>
    </Link>
  )
  return (
    <Link to={`/repas?objecte=${o.id}`} className="caixa flex flex-col overflow-hidden hover:border-camp">
      <img src={retall(o.id)} alt="" className="aspect-3/2 w-full bg-tinta object-cover" />
      <div className="flex flex-1 flex-col gap-2.5 px-4 pt-3.5 pb-4">
        <Etiqueta to={to}>{etiqueta?.curta ?? o.resultat}</Etiqueta>
        <div><b className="block text-[17px] leading-tight font-semibold tracking-[-0.02em]">{nom(o.proposada)}</b>
          {sIdentifica(o.tipus) && <i className="text-sm text-gris">{o.proposada}</i>}</div>
        <span className="text-sm text-gris">
          {o.resultat === 'dubtosa' ? `El model no n'està prou segur: ${percentatge(o.confianca)}`
            : o.resultat === 'sense_data' ? 'No se sap de quin mes és'
              : o.resultat === 'poc_vista' ? `Poques observacions al ${LLOCS[o.lloc]} per saber si és rar`
                : o.resultat === 'nomes_sentida' ? "Ningú no l'ha vist: només s'ha sentit"
              : !sIdentifica(o.tipus) ? `Càmera ${o.camera_nom ?? o.analisi_nom}`
                : alMes === 0 ? `Cap observació al ${LLOCS[o.lloc]} el mes ${deMes(o.mes!)}`
                  : alMes ? `${quants(alMes, 'observació', 'observacions')} al ${LLOCS[o.lloc]}, mes ${deMes(o.mes!)}` : `Fora de la llista del ${LLOCS[o.lloc]}`}
        </span>
        {especie && <div className="mt-auto"><TiraMesos lloc={o.lloc} mesos={especie.mesos} ara={o.mes} to={to} /></div>}
      </div>
    </Link>
  )
}

const FILA = 'flex min-h-15 items-center gap-3 border-t border-linia py-2'

function LesCameres({ cameres }: { cameres: Camera[] | null }) {
  return (
    <section className="caixa min-w-0 px-5 pt-4.5 pb-2">
      <h2 className="pb-3 text-[17px]">Càmeres</h2>
      {cameres?.map((c) => (
        <Link key={c.id} to={`/cameres/${c.id}`} className={FILA}>
          <Foto camera={c} /><b className="min-w-0 flex-1 font-semibold wrap-anywhere">{c.nom}</b>
          {c.connexio && <Etiqueta to={CONNEXIO[c.connexio.estat][1]}>{CONNEXIO[c.connexio.estat][0]}</Etiqueta>}
          <span className="text-sm text-gris">{c.avisos ? quants(c.avisos, 'avís', 'avisos') : 'Cap avís'}</span>
        </Link>
      ))}
      {cameres?.length === 0 && <p className={`${FILA} text-gris`}>Encara no n'hi ha cap.</p>}
    </section>
  )
}

function Foto({ camera }: { camera: Camera }) {
  const src = fotoCamera(camera)
  return src ? <img src={src} alt="" className="h-10.5 w-16 flex-none rounded-md object-cover" /> : <span className="h-10.5 w-16 flex-none rounded-md bg-[#e7ecef]" />
}

function Vistes() {
  const { nom, fitxa } = useCataleg(), { dades } = useDades<EspecieVista[]>('/especies', () => 30_000)
  const ultimes = [...(dades ?? [])].sort((a, b) => (b.ultima ?? '').localeCompare(a.ultima ?? '') || b.vegades - a.vegades).slice(0, 4)
  return (
    <section className="caixa min-w-0 px-5 pt-4.5 pb-2">
      <h2 className="pb-3 text-[17px]">Vist últimament</h2>
      {ultimes.map((e) => (
        <div key={e.especie} className={FILA}>
          <Miniatura src={fotosDe(e.especie, fitxa(e.especie), e.objecte ? retall(e.objecte) : null)} className="h-10.5 w-16" />
          <span className="min-w-0 flex-1 font-semibold">{nom(e.especie)}</span>
          <span className="text-sm text-gris">{quants(e.vegades, 'trobat', 'trobats')}</span>
        </div>
      ))}
      {dades?.length === 0 && <p className={`${FILA} text-gris`}>Encara no s'ha vist cap animal.</p>}
    </section>
  )
}

function EnMarxa() {
  const { dades } = useDades<{ analisis: Analisi[] }>('/analisis?limit=10', (d) => (d?.analisis.some((a) => a.estat === 'en_marxa') ? 1500 : 10_000))
  const ara = dades?.analisis.find((a) => a.estat === 'en_marxa'), esperen = dades?.analisis.filter((a) => a.estat === 'pendent').length ?? 0
  const ultima = dades?.analisis.find((a) => a.estat === 'feta')
  return (
    <section className="caixa min-w-0 px-5 pt-4.5 pb-4">
      <h2 className="pb-3.5 text-[17px]">{ara ? "Ara s'analitza" : 'Anàlisis'}</h2>
      {ara ? <>
        <div className="flex justify-between gap-3 pb-3"><b className="min-w-0 font-semibold wrap-anywhere">{ara.nom}</b><span className="text-gris">{progres(ara)}</span></div>
        <Barra fet={ara.fet} total={ara.total} nom="Progrés de l'anàlisi" />
        {esperen > 0 && <p className="mt-2 text-sm text-gris">{quants(esperen, 'altra espera', 'altres esperen')} el seu torn.</p>}
      </> : <p className="text-gris">{ultima ? `L'última: ${ultima.nom}${ultima.data ? `, ${MESOS[Number(ultima.data.slice(5, 7)) - 1]}` : ''}.` : "Encara no se n'ha fet cap."}</p>}
      <Link to="/analisis" className="mt-1 inline-flex min-h-11 items-center font-semibold text-accent">Mira totes les anàlisis</Link>
    </section>
  )
}

/** Els vídeos es compten per fotogrames i el so per trossos: llavors un tant per cent s'entén millor. */
export const progres = (a: Analisi) =>
  !a.total ? 'Preparant els models' : a.videos || a.sons ? `${Math.floor((100 * a.fet) / a.total)} %` : `${a.fet} de ${quants(a.total, 'foto', 'fotos')}`
