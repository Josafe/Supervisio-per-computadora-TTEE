import type { Encerts as Comptes } from '../api.ts'
import { useDades } from '../dades.ts'
import { queHaEncertat } from '../text.ts'

/** Què ha encertat el sistema, segons el que han respost les persones (RF-11). Sense cap resposta no surt. */
export function Encerts({ filtre = '' }: { filtre?: string }) {
  const { dades } = useDades<Comptes>(`/repas/encerts?${filtre}`, () => 5000)
  if (!dades?.repassats) return null
  return (
    <section aria-label="Què ha encertat el sistema" className="caixa px-5 py-4">
      <h2 className="text-[17px]">Què ha encertat el sistema</h2>
      <ul className="mt-2 flex flex-col gap-1">{queHaEncertat(dades).map((frase) => <li key={frase}>{frase}</li>)}</ul>
      <p className="mt-2 text-sm text-gris">Només compta el que ha repassat una persona. El que es respon «No ho sé» no compta ni bé ni malament.</p>
    </section>
  )
}
