import { useState, type ReactNode } from 'react'
import { Link } from 'react-router'
import { demana, missatge, type Camera, type CapOn, type Moviment, type Vista } from '../api.ts'
import { Icona } from '../icones.tsx'
import { acaba, capOnMira, comenca, graus, minuts, movimentDe, pas, veta, type Pas } from '../recorregut.ts'
import { Avis, Boto, Dialeg } from '../ui.tsx'

type NomNumero = 'alcada' | 'a_prop' | 'lluny' | 'camp'
type Parella = 'pan' | 'tilt' | 'focal'
/** Amb els graus que es gira la fletxa, o el signe del zoom. */
const PASSOS: [Pas, number | string, string][] = [['esquerra', 180, 'Esquerra'], ['amunt', -90, 'Amunt'], ['avall', 90, 'Avall'], ['dreta', 0, 'Dreta'], ['menys', '−', 'Menys zoom'], ['mes', '+', 'Més zoom']]

/** Preparar i engegar una càmera que gira i fa zoom perquè recorri el paisatge (RF-51). */
export function Recorregut({ camera, refresca }: { camera: Camera; refresca: () => void }) {
  const [m, setM] = useState(() => movimentDe(camera)), [desat, setDesat] = useState(m)
  const [vista, setVista] = useState<Vista | null>(null), [fent, setFent] = useState(''), [error, setError] = useState(''), [treu, setTreu] = useState(false)
  const canvia = (que: Partial<Moviment>) => setM((abans) => ({ ...abans, ...que }))
  const brut = !camera.moviment || JSON.stringify(m) !== JSON.stringify(desat), { ronda } = camera.connexio ?? {}

  const fes = async (que: string, accio: () => Promise<void>) => {
    setError('')
    setFent(que)
    try { await accio() } catch (e) { setError(`${missatge(e)}.`) } finally { setFent('') }
  }
  const desa = async (nou = m) => {
    await demana(`/cameres/${camera.id}/moviment`, { metode: 'PUT', dades: nou })
    const net = { ...nou, clau: null }
    setM(net)
    setDesat(net)
    refresca()
  }
  /** Els llocs es desen de seguida: seria fàcil marxar pensant que un lloc prohibit ja ho està. */
  const posa = (nou: Moviment) => { setM(nou); void fes('desa', () => desa(nou)) }
  const mira = (on?: CapOn) => fes('mou', async () => {
    if (brut) await desa()
    setVista(await demana<Vista>(`/cameres/${camera.id}/moviment/mira`, { metode: 'POST', ...(on && { dades: on }) }))
  })
  const engega = () => fes('engega', async () => {
    if (brut) await desa()
    await demana(`/cameres/${camera.id}`, { metode: 'PATCH', dades: { recorre: true } })
    setVista(null)
    refresca()
  })
  const atura = () => fes('atura', async () => { await demana(`/cameres/${camera.id}`, { metode: 'PATCH', dades: { directe: false } }); refresca() })

  const numero = (nom: NomNumero, text: string, min: number, max: number) => (
    <Numero text={text} min={min} max={max} valor={m[nom]} canvia={(n) => canvia({ [nom]: n })} />)
  const parella = (nom: Parella, text: string, un: string, altre: string, min: number, max: number) => (
    <fieldset><legend className="etiqueta-camp">{text}</legend><div className="mt-1 grid grid-cols-2 gap-2">
      {[un, altre].map((t, i) => <Numero key={t} text={t} min={min} max={max} valor={m[nom][i]!} canvia={(n) => canvia({ [nom]: i ? [m[nom][0], n] : [n, m[nom][1]] })} />)}</div></fieldset>)

  return (
    <details className="caixa px-5" open={camera.recorre || undefined}>
      <summary className="flex min-h-12 items-center font-semibold">Càmera que gira i fa zoom</summary>
      <div className="flex flex-col gap-5 pt-1 pb-5">
        {!camera.font ? <p className="text-gris">Primer posa l'adreça del vídeo, a «Connexió de la càmera».</p>
          : camera.recorre ? <>
            <p role="status">{!ronda ? "S'està connectant amb la càmera."
              : !ronda.imatges ? "S'està preparant. El primer cop triga més d'un minut, perquè s'han de carregar els models."
                : <>Recorre el paisatge: lloc {ronda.lloc} de {ronda.llocs}.{ronda.voltes > 0 && ` Voltes fetes: ${ronda.voltes}.`}{ronda.volta !== null && ` L'última ha durat ${minuts(ronda.volta)}.`}</>}</p>
            <p className="text-sm text-gris">El que té clar ho desa com una observació. El que no, va a <Link to={`/repas?camera=${camera.id}`} className="font-semibold text-accent underline">Repàs</Link>. Les zones i la línia dibuixades a la foto no hi compten, perquè la imatge canvia.</p>
            <div><Boto disabled={!!fent} onClick={atura}>Atura el recorregut</Boto></div>
          </> : <>
            <p className="text-sm text-gris">Si la càmera es pot moure per ONVIF, va recorrent el paisatge i s'acosta on veu alguna cosa. Encara no s'ha provat amb cap càmera de veritat: el primer cop, queda't a mirar com es mou.</p>
            <Part titol="1. Com es mou">
              <label className="etiqueta-camp">Adreça ONVIF<input type="text" inputMode="url" autoComplete="off" autoCapitalize="none" spellCheck={false} maxLength={500} value={m.adreca}
                placeholder="http://192.168.1.50/onvif/device_service" onChange={(e) => canvia({ adreca: e.target.value })} className="camp mt-1 placeholder:text-gris" /></label>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="etiqueta-camp">Usuari de la càmera<input type="text" autoComplete="off" autoCapitalize="none" spellCheck={false} maxLength={100} value={m.usuari} onChange={(e) => canvia({ usuari: e.target.value })} className="camp mt-1" /></label>
                <label className="etiqueta-camp">Contrasenya de la càmera<input type="password" autoComplete="new-password" maxLength={200} value={m.clau ?? ''} placeholder={camera.moviment?.te_clau ? 'Desada' : ''}
                  onChange={(e) => canvia({ clau: e.target.value || null })} className="camp mt-1 placeholder:text-gris" /></label>
              </div>
              <details><summary className="flex min-h-11 items-center text-sm font-semibold text-accent">Dades de la fitxa de la càmera</summary>
                <div className="flex flex-col gap-3 pt-1">
                  <p className="text-sm text-gris">Si estan malament, mirarà on no toca. Si va al revés, canvia l'ordre dels dos números.</p>
                  {parella('pan', 'Fins on gira, en graus', "A l'esquerra", 'A la dreta', -360, 360)}
                  {parella('tilt', "Fins on s'inclina, en graus (0 és l'horitzó)", 'A baix', 'A dalt', -90, 90)}
                  {parella('focal', "Zoom de l'objectiu, en mil·límetres", 'Sense zoom', 'Amb tot el zoom', 1, 2000)}
                  {numero('camp', "Graus que es veuen d'ample, sense zoom", 5, 150)}
                </div></details>
              <div><Boto estil={vista ? 'buit' : 'ple'} disabled={!!fent || !m.adreca.trim()} onClick={() => mira()}>{fent === 'mou' ? 'Esperant la càmera…' : vista ? 'Torna a mirar on és' : 'Prova la connexió'}</Boto></div>
            </Part>
            {vista && (
              <Part titol="2. On ha de mirar">
                <img src={vista.imatge} alt="El que veu ara la càmera" className={`w-full rounded-lg bg-tinta ${fent === 'mou' ? 'opacity-50' : ''}`} />
                <p role="status" className="text-sm">{fent === 'mou' ? 'La càmera es mou…' : capOnMira(vista, m.focal[0])}</p>
                <div role="group" aria-label="Mou la càmera" className="grid grid-cols-6 gap-1.5">{PASSOS.map(([cap, signe, nom]) => (
                  <Boto key={cap} aria-label={nom} title={nom} className="px-0! text-lg" disabled={!!fent} onClick={() => mira(pas(vista, cap, m))}>{typeof signe === 'string' ? signe : <span style={{ rotate: `${signe}deg` }}><Icona nom="fletxa" /></span>}</Boto>))}</div>
                <div className="flex flex-wrap gap-2">
                  <Boto disabled={!!fent} onClick={() => posa(comenca(m, vista.tros))}>Comença aquí</Boto>
                  <Boto disabled={!!fent} onClick={() => posa(acaba(m, vista.tros))}>Acaba aquí</Boto>
                  <Boto estil="perill" disabled={!!fent || m.vetades.length >= 50} onClick={() => posa(veta(m, vista.tros))}>No miris mai aquí</Boto>
                </div>
                <p className="text-sm text-gris">«No miris mai aquí» val per a tot el que es veu ara a la imatge. Marca-hi el carrer i les cases dels veïns. En girar hi pot passar per davant: posa-hi també les màscares de privacitat de la mateixa càmera.</p>
              </Part>)}
            <Part titol={`${vista ? 3 : 2}. El recorregut`}>
              <p>De {graus(m.des)} a {graus(m.fins)}: {graus(m.fins - m.des)} d'ample.{!vista && ' Per canviar-ho, prova la connexió.'}</p>
              {m.vetades.length > 0 && <ul aria-label="Llocs on no mira mai" className="flex flex-col">{m.vetades.map((v, i) => (
                <li key={i} className="flex flex-wrap items-center justify-between gap-2 border-t border-linia py-1.5 text-sm"><span>No mira mai de {graus(v[0])} a {graus(v[2])}, i d'alt, de {graus(v[1])} a {graus(v[3])}</span>
                  <Boto disabled={!!fent} onClick={() => posa({ ...m, vetades: m.vetades.filter((_, j) => j !== i) })}>Treu<span className="sr-only"> el lloc {i + 1}</span></Boto></li>))}</ul>}
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                {numero('alcada', 'Alçada de la càmera (metres)', 1, 300)}{numero('a_prop', 'Des de (metres)', 1, 5000)}{numero('lluny', 'Fins a (metres)', 1, 5000)}
              </div>
              <div className="flex flex-wrap gap-2">
                <Boto estil={vista || camera.moviment ? 'ple' : 'buit'} disabled={!!fent || !m.adreca.trim()} onClick={engega}>{fent === 'engega' ? "S'està engegant…" : 'Engega el recorregut'}</Boto>
                <Boto disabled={!!fent || !brut || !m.adreca.trim()} onClick={() => fes('desa', () => desa())}>Desa</Boto>
                {camera.moviment && <Boto estil="perill" disabled={!!fent} onClick={() => setTreu(true)}>Treu-ho tot</Boto>}
              </div>
              <p role="status" className="text-sm text-gris">{brut && camera.moviment ? 'Hi ha canvis sense desar.' : ''}</p>
            </Part>
          </>}
        {error && <Avis>{error}</Avis>}
      </div>
      {treu && <Dialeg titol="Vols treure la configuració del moviment?" accio="Treu-la" perill onTanca={() => setTreu(false)}
        onAccio={() => { setTreu(false); void fes('treu', async () => {
          await demana(`/cameres/${camera.id}/moviment`, { metode: 'DELETE' })
          const nou = movimentDe({ font: camera.font, moviment: null })
          setM(nou); setDesat(nou); setVista(null); refresca()
        }) }}>Es perden l'adreça, la contrasenya, els llocs on no mira mai i el recorregut. El que ja ha trobat es conserva.</Dialeg>}
    </details>
  )
}

const Part = ({ titol, children }: { titol: string; children: ReactNode }) => <section aria-label={titol} className="flex flex-col gap-3"><h3 className="font-semibold">{titol}</h3>{children}</section>

/** Mentre s'escriu pot quedar buit o a mitges: només es canvia quan ja és un número. */
function Numero({ text, valor, canvia, min, max }: { text: string; valor: number; canvia: (n: number) => void; min: number; max: number }) {
  const [escrit, setEscrit] = useState<string | null>(null)
  return <label className="etiqueta-camp">{text}<input type="number" step="any" inputMode={min < 0 ? 'text' : 'decimal'} min={min} max={max} value={escrit ?? valor} className="camp mt-1"
    onChange={(e) => { setEscrit(e.target.value); if (e.target.value !== '' && Number.isFinite(e.target.valueAsNumber)) canvia(e.target.valueAsNumber) }} onBlur={() => setEscrit(null)} /></label>
}
