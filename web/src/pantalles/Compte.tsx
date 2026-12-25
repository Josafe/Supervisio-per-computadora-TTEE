import { useState } from 'react'
import { useNavigate } from 'react-router'
import { demana, missatge } from '../api.ts'
import { PAGINA } from '../marc.tsx'
import { usePujada } from '../pujades.ts'
import { haSortit, useSessio } from '../sessio.ts'
import { desapuntaAquest } from '../telefon.ts'
import { Avis, Boto, Capcalera } from '../ui.tsx'
import { AvisosTelefon } from './AvisosTelefon.tsx'
import { Convidats } from './Convidats.tsx'

/** És una pantalla i no un botó solt: així, si hi ha canvis sense desar, ja s'ha avisat en arribar-hi. */
export function Compte() {
  const sessio = useSessio(), pujant = usePujada()?.estat === 'pujant', navega = useNavigate()
  const [error, setError] = useState('')
  const surt = async () => {
    setError('')
    try {
      await desapuntaAquest().catch(() => {}) // que no impedeixi sortir
      await demana('/sortida', { metode: 'POST' })
      await navega('/', { replace: true })
      haSortit()
    } catch (e) {
      setError(`No s'ha pogut sortir. ${missatge(e)}.`)
    }
  }
  return (
    <div className={PAGINA}>
      <title>El teu compte · Fauna del Delta</title>
      <Capcalera titol="El teu compte" sota={<>Has entrat com a <b className="font-semibold text-tinta">{sessio?.nom}</b>.</>} />
      <AvisosTelefon />
      <Convidats />
      <section className="caixa flex max-w-140 flex-col items-start gap-4 p-6">
        <p>Surt si altres persones fan servir aquest aparell. Si no, l'entrada dura 30 dies. En sortir, aquest aparell deixa de rebre avisos.</p>
        {pujant && <p className="text-cua">S'estan pujant fitxers. Espera que acabin, o cancel·la la pujada a Anàlisis.</p>}
        {error && <Avis>{error}</Avis>}
        <Boto estil="ple" disabled={pujant} onClick={surt}>Surt</Boto>
      </section>
    </div>
  )
}
