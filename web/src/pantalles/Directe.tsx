import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { demana, missatge, type Camera } from '../api.ts'
import { CONNEXIO, dia, queSHaMirat } from '../text.ts'
import { Avis, Boto, Etiqueta } from '../ui.tsx'

/** Connectar la càmera perquè s'analitzi sola (RF-25). Es desa a l'instant, a part de les regles. */
export function Directe({ camera, refresca }: { camera: Camera; refresca: () => void }) {
  const { connexio, font } = camera
  const [adreca, setAdreca] = useState(''), [canviant, setCanviant] = useState(false), [error, setError] = useState(''), [ocupat, setOcupat] = useState(false)
  const [demanada, setDemanada] = useState<string | null>(null) // la foto que hi havia quan se n'ha demanat una altra
  const demanaAdreca = !font || canviant

  const canvia = async (dades: { directe?: boolean; font?: string }) => {
    setError('')
    setOcupat(true)
    try {
      await demana(`/cameres/${camera.id}`, { metode: 'PATCH', dades })
      setAdreca('')
      setCanviant(false)
      refresca()
    } catch (e) {
      setError(`${missatge(e)}.`)
    } finally {
      setOcupat(false)
    }
  }
  const renova = async () => {
    setError('')
    try { await demana(`/cameres/${camera.id}/foto/directe`, { metode: 'POST' }); setDemanada(camera.foto.versio) } catch (e) { setError(`${missatge(e)}.`) }
  }
  const esperaFoto = demanada !== null && demanada === camera.foto.versio
  const connecta = (e: FormEvent) => { e.preventDefault(); void canvia({ font: adreca, directe: true }) }

  return (
    <section aria-label="Connexió de la càmera" className="caixa flex flex-col gap-3.5 px-5 py-4">
      <div className="flex min-h-8 flex-wrap items-center gap-2.5"><h2 className="text-base font-semibold">Connexió de la càmera</h2>
        <span role="status">{connexio && <Etiqueta to={CONNEXIO[connexio.estat][1]}>{CONNEXIO[connexio.estat][0]}</Etiqueta>}</span></div>
      {connexio ? <>
        {connexio.error && <Avis>{connexio.error[0]!.toUpperCase() + connexio.error.slice(1)}.{connexio.estat === 'tallada' && ' Es torna a provar sol.'}</Avis>}
        {connexio.problema && <Avis><b>{connexio.problema.titol[0]!.toUpperCase() + connexio.problema.titol.slice(1)}</b>, des del {dia(connexio.problema.des_de)} a les {connexio.problema.des_de.slice(11, 16)}. {connexio.problema.text}</Avis>}
        {connexio.estat !== 'connectant' && connexio.segons > 0 && <p className="text-sm text-gris">{queSHaMirat(connexio)}</p>}
      </> : <p className="text-sm text-gris">Si la càmera és a la xarxa, es pot anar mirant sola, sense pujar res. Aquest ordinador ha d'estar engegat.</p>}
      {demanaAdreca ? (
        <form className="flex flex-col gap-2.5" onSubmit={connecta}>
          <label className="etiqueta-camp">Adreça de la càmera
            <input type="text" inputMode="url" autoComplete="off" autoCapitalize="none" spellCheck={false} maxLength={500} value={adreca}
              placeholder="rtsp://usuari:contrasenya@192.168.1.50:554/…" onChange={(e) => setAdreca(e.target.value)} className="camp mt-1 placeholder:text-gris" /></label>
          <p className="text-sm text-gris">És al manual de la càmera, a l'apartat RTSP. Es desa en aquest ordinador, i la contrasenya no es torna a ensenyar.</p>
          <div className="flex flex-wrap gap-2"><Boto type="submit" estil="ple" disabled={!adreca.trim() || ocupat}>Connecta</Boto>
            {canviant && <Boto onClick={() => { setCanviant(false); setError('') }}>Deixa-la com està</Boto>}</div>
        </form>
      ) : <>
        <p className="text-sm wrap-anywhere"><span className="text-gris">Adreça:</span> {font}</p>
        <div className="flex flex-wrap items-center gap-2">
          <Boto estil={camera.directe ? 'buit' : 'ple'} disabled={ocupat} onClick={() => canvia({ directe: !camera.directe })}>{camera.directe ? 'Desconnecta' : 'Connecta'}</Boto>
          <Boto disabled={ocupat} onClick={() => setCanviant(true)}>Canvia l'adreça</Boto>
          {!camera.directe && <Boto estil="perill" disabled={ocupat} onClick={() => canvia({ font: '' })}>Treu l'adreça</Boto>}
          {connexio?.estat === 'connectada' && camera.foto.versio && <Boto disabled={esperaFoto} onClick={renova}>{esperaFoto ? 'Esperant una imatge…' : 'Renova la foto del lloc'}</Boto>}
          {camera.directe && <Link to="/analisis?directe" className="inline-flex min-h-11 items-center px-2 font-semibold text-accent">Mira el que ha trobat</Link>}
        </div>
      </>}
      {error && <Avis>{error}</Avis>}
      <p className="text-sm text-gris">També pots <Link to={`/viu?camera=${camera.id}`} className="font-semibold text-accent underline">provar les regles desades en viu</Link>, amb la càmera d'aquest aparell.</p>
    </section>
  )
}
