import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useBlocker, useNavigate, useParams } from 'react-router'
import { demana, fotoCamera, missatge, type Camera as DadesCamera, type ObjecteProvat, type Tipus } from '../api.ts'
import { Escenari } from '../configurador/Escenari.tsx'
import { edicioDe, errorNom, filtresDe, principal, treuZona, type Edicio } from '../configurador/model.ts'
import { PanellRegles } from '../configurador/PanellRegles.tsx'
import { COLOR } from '../configurador/Zones.tsx'
import { useDades } from '../dades.ts'
import { Icona } from '../icones.tsx'
import { PAGINA } from '../marc.tsx'
import { deMes } from '../text.ts'
import { Avis, Boto, Carregant, Dialeg, ErrorServidor } from '../ui.tsx'
import { Directe } from './Directe.tsx'
import { TriaFoto } from './NovaCamera.tsx'
import { Recorregut } from './Recorregut.tsx'

export function Camera() {
  const { id } = useParams()
  // Mentre es mira la foto, es va preguntant si ja està.
  const { dades, error, refresca } = useDades<DadesCamera>(`/cameres/${id}`, (c) => (c?.foto.estat === 'pendent' ? 1000 : c?.directe ? 3000 : null))
  if (!dades) return <div className={PAGINA}>{error ? <ErrorServidor error={error} torna={refresca} /> : <Carregant que="la càmera" />}</div>
  return <Configurador key={dades.id} camera={dades} refresca={refresca} />
}

function Configurador({ camera, refresca }: { camera: DadesCamera; refresca: () => void }) {
  const [edicio, setEdicio] = useState(() => edicioDe(camera.filtres))
  const [desada, setDesada] = useState(edicio)
  const [tipus, setTipus] = useState<Tipus>(principal(edicio.mira))
  const [triada, setTriada] = useState<string | null>(edicio.zones[0]?.id ?? null)
  const [error, setError] = useState(''), [desant, setDesant] = useState(false)
  const filtres = useMemo(() => filtresDe(edicio), [edicio])
  const text = JSON.stringify(filtres), brut = text !== JSON.stringify(filtresDe(desada))
  const zona = edicio.zones.find((z) => z.id === triada), malament = edicio.zones.map((z) => errorNom(z, edicio.zones)).find(Boolean)
  const foto = fotoCamera(camera), sortint = useRef(false)
  const objectes = useProva(camera, malament ? null : text, JSON.stringify(camera.filtres))

  const bloqueig = useBlocker(({ currentLocation, nextLocation }) => brut && !sortint.current && currentLocation.pathname !== nextLocation.pathname)
  useEffect(() => {
    const avisa = (e: BeforeUnloadEvent) => { if (brut) e.preventDefault() }
    addEventListener('beforeunload', avisa)
    return () => removeEventListener('beforeunload', avisa)
  }, [brut])

  const canvia = useCallback((fes: (e: Edicio) => Edicio) => setEdicio(fes), [])
  const desa = async () => {
    setDesant(true)
    setError('')
    try {
      await demana(`/cameres/${camera.id}`, { metode: 'PATCH', dades: { filtres } })
      setDesada(edicio)
      refresca()
    } catch (e) {
      setError(`No s'ha desat. ${missatge(e)}.`)
    } finally {
      setDesant(false)
    }
  }
  const descarta = () => { setEdicio(desada); setTipus(principal(desada.mira)); setTriada(desada.zones[0]?.id ?? null); setError('') }

  return <>
    <title>{`${camera.nom} · Fauna del Delta`}</title>
    <header className="sticky top-0 z-10 flex flex-wrap items-center gap-2 border-b border-linia bg-white px-4 py-3 md:px-6">
      <Link to="/cameres" aria-label="Torna a les càmeres" className="-ml-2.5 flex size-11 items-center justify-center rounded-lg hover:bg-[#f0f4f7]"><Icona nom="enrere" mida={22} /></Link>
      <div className="min-w-0 flex-[1_1_90px]"><h1 className="truncate text-xl leading-tight">{camera.nom}</h1>
        <span role="status" className="text-[13px] text-gris">{brut ? <b className="font-semibold text-cua">Canvis sense desar</b> : 'Tot desat'}</span></div>
      <Boto disabled={!brut || desant} onClick={descarta}>Descarta</Boto>
      <Boto estil="ple" disabled={!brut || desant || !!malament} onClick={desa}>Desa</Boto>
    </header>
    <div className="flex flex-col gap-6 px-4 pt-4 pb-8 md:px-6 min-[1160px]:flex-row min-[1160px]:items-start">
      <section aria-label="Imatge de la càmera" className="flex min-w-0 flex-1 flex-col gap-3.5 min-[1160px]:sticky min-[1160px]:top-22">
        {error && <Avis>{error}</Avis>}
        {foto && camera.foto.mida ? (
          <Escenari foto={foto} mida={camera.foto.mida} edicio={edicio} canvia={canvia} tipus={tipus} triada={triada} tria={setTriada} objectes={objectes} />
        ) : (
          <div className="caixa flex min-h-70 flex-col items-center justify-center gap-3 p-6 text-center">
            {camera.foto.estat === 'pendent' ? <p role="status">S'està mirant la foto. El primer cop triga més, perquè s'han de carregar els models.</p>
              : <p className="max-w-100 text-gris">Aquesta càmera encara no té cap foto del lloc. Cal per dibuixar-hi zones i provar les regles. Puja'n una o connecta la càmera: llavors surt sola.</p>}
          </div>
        )}
        {(edicio.zones.length > 0 || edicio.linia.length > 0) && foto && (
          <div className="flex flex-wrap items-end gap-2">
            {edicio.zones.map((z) => (
              <button key={z.id} type="button" aria-pressed={z.id === triada} onClick={() => setTriada(z.id)}
                className={`inline-flex min-h-11 items-center gap-2 rounded-lg border pr-3.5 pl-3 text-sm font-semibold ${z.id === triada ? 'border-accent bg-accent-clar' : 'border-vora bg-white'}`}>
                <span className="size-3 rounded-[3px] border border-tinta/35" style={{ background: COLOR[edicio.regles[tipus]?.us[z.id] ?? 'res'] }} />{z.nom || 'Sense nom'}</button>
            ))}
            {edicio.linia.length > 0 && <Boto icona="treu" className="text-sm" onClick={() => canvia((e) => ({ ...e, linia: [] }))}>Treu la línia</Boto>}
            {zona && (
              <span className="flex items-end gap-2 sm:ml-auto">
                <label className="etiqueta-camp text-[13px]">Nom de la zona<input type="text" maxLength={40} value={zona.nom} aria-invalid={!!errorNom(zona, edicio.zones)}
                  onChange={(e) => { const nom = e.target.value; canvia((x) => ({ ...x, zones: x.zones.map((z) => (z.id === zona.id ? { ...z, nom } : z)) })) }} className="camp mt-[3px] sm:w-44" /></label>
                <Boto estil="perill" onClick={() => { canvia((e) => treuZona(e, zona.id)); setTriada(null) }}>Esborra</Boto>
              </span>
            )}
          </div>
        )}
        {malament && <Avis>{malament}.</Avis>}
        {foto && <p className="text-sm text-gris">{notaFoto(camera)}</p>}
        {foto && edicio.mira === 'animals' && !camera.foto.tots && <Avis>En aquesta foto només s'hi van buscar ocells. Torna-la a pujar per provar-hi tots els animals.</Avis>}
        <Directe camera={camera} refresca={refresca} />
        <Recorregut camera={camera} refresca={refresca} />
        <Lloc camera={camera} refresca={refresca} abansDeSortir={() => { sortint.current = true }} />
      </section>
      <div className="min-w-0 min-[1160px]:w-96 min-[1160px]:flex-none"><PanellRegles edicio={edicio} canvia={canvia} tipus={tipus} obre={setTipus} tria={setTriada} /></div>
    </div>
    {bloqueig.state === 'blocked' && (
      <Dialeg titol="Tens canvis sense desar" accio="Surt sense desar" perill tanca="Queda't" onAccio={() => bloqueig.proceed()} onTanca={() => bloqueig.reset()}>
        Si surts ara, els canvis de les zones i de les regles es perdran.</Dialeg>
    )}
  </>
}

/** Demana al motor què faria amb la foto. Mentre s'arrossega un punt, una petició cada pocs instants. */
function useProva(camera: DadesCamera, filtres: string | null, desats: string): ObjecteProvat[] | null {
  const [objectes, setObjectes] = useState<ObjecteProvat[] | null>(null)
  const { versio } = camera.foto
  useEffect(() => {
    if (!versio || filtres === null) return
    const control = new AbortController()
    const espera = setTimeout(async () => {
      try {
        const resposta = await demana<{ objectes: ObjecteProvat[] }>(`/cameres/${camera.id}/prova`, { metode: 'POST', dades: JSON.parse(filtres), senyal: control.signal })
        if (!control.signal.aborted) setObjectes(resposta.objectes)
      } catch { /* es veurà en desar; mentrestant queda l'última prova bona */ }
    }, 40)
    return () => { clearTimeout(espera); control.abort() }
  }, [camera.id, versio, filtres, desats])
  return versio ? objectes : null
}

function notaFoto({ foto }: DadesCamera): string {
  const { mes, hora } = foto
  if (mes == null) return "Aquesta foto no diu quan es va fer: aquí els mesos i l'horari no descarten res."
  if (hora == null) return `Foto de prova ${deMes(mes)}. No se'n sap l'hora, per això l'horari aquí no descarta res.`
  return `Foto de prova ${deMes(mes)}, a les ${hora} h.`
}

/** El nom, la foto i esborrar-la. Es desa a l'instant, a part de les regles. */
function Lloc({ camera, refresca, abansDeSortir }: { camera: DadesCamera; refresca: () => void; abansDeSortir: () => void }) {
  const [nom, setNom] = useState(camera.nom), [error, setError] = useState(''), [esborra, setEsborra] = useState(false)
  const navega = useNavigate()
  const fes = async (que: () => Promise<unknown>) => {
    setError('')
    try { await que(); refresca() } catch (e) { setError(`${missatge(e)}.`) }
  }
  const { foto } = camera
  return (
    <details className="caixa px-5" open={!foto.versio}>
      <summary className="flex min-h-12 items-center font-semibold">Nom i foto de la càmera</summary>
      <div className="flex flex-col gap-4 pt-1 pb-5">
        <form className="flex flex-wrap items-end gap-2" onSubmit={(e) => { e.preventDefault(); void fes(() => demana(`/cameres/${camera.id}`, { metode: 'PATCH', dades: { nom } })) }}>
          <label className="etiqueta-camp flex-[1_1_200px]">Nom<input type="text" maxLength={60} value={nom} onChange={(e) => setNom(e.target.value)} className="camp mt-1" /></label>
          <Boto type="submit" disabled={!nom.trim() || nom.trim() === camera.nom}>Canvia el nom</Boto>
        </form>
        <div className="flex flex-wrap items-center gap-2">
          <TriaFoto text={foto.versio ? 'Canvia la foto' : 'Puja una foto'} disabled={foto.estat === 'pendent'} tria={(cos) => fes(() => demana(`/cameres/${camera.id}/foto`, { metode: 'PUT', cos }))} />
          <Boto estil="perill" onClick={() => setEsborra(true)}>Esborra la càmera</Boto>
          {foto.estat === 'pendent' && <span role="status" className="text-gris">S'està mirant la foto…</span>}
        </div>
        {foto.estat === 'fallada' && <Avis>La foto no serveix: {foto.error}.</Avis>}
        {error && <Avis>{error}</Avis>}
      </div>
      {esborra && (
        <Dialeg titol={`Vols esborrar ${camera.nom}?`} accio="Esborra-la" perill onTanca={() => setEsborra(false)}
          onAccio={async () => {
            setEsborra(false)
            try { await demana(`/cameres/${camera.id}`, { metode: 'DELETE' }); abansDeSortir(); void navega('/cameres') } catch (e) { setError(`${missatge(e)}.`) }
          }}>
          Es perden les seves zones, regles i foto, i no es pot desfer. Les anàlisis que ja té fetes es conserven.</Dialeg>
      )}
    </details>
  )
}
