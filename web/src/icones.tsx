import type { Tipus } from './api.ts'

const DIBUIXOS = {
  inici: 'M3 9.5 10 3.5l7 6V16.5H3zM8 16.5v-4h4v4',
  repas: 'M13.5 8.5a5 5 0 1 1-10 0 5 5 0 0 1 10 0zM12.3 12.3 17 17M6.5 8.600l1.500 1.500 2.600-3',
  cameres: 'M4.500 5.500h7a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2zM13.500 9l4-2.300v6.600l-4-2.300z',
  analisis: 'M4.500 4h11A1.500 1.500 0 0 1 17 5.500v9a1.500 1.500 0 0 1-1.500 1.500h-11A1.500 1.500 0 0 1 3 14.500v-9A1.500 1.500 0 0 1 4.500 4zM8.300 7.600l4 2.400-4 2.400z',
  especies: 'M2.500 12.500c3-.3 4-2.200 5.200-4C9 6.500 11 5.500 13 6l3.500 1.200-2.700 1c.4 4-2.600 6.300-6.300 6.300zM8.500 14.500V17M11 14v3',
  fletxa: 'M4 10h12M11 5l5 5-5 5',
  enrere: 'M12 4.500 6.500 10l5.500 5.500',
  puja: 'M10 13V3.500M6 7l4-3.700L14 7M3.500 12.500v4h13v-4',
  baixa: 'M10 3.500V13M6 9.500l4 3.700 4-3.700M3.500 13.500v3h13v-3',
  mes: 'M10 4v12M4 10h12',
  fet: 'm4.500 10.500 3.500 3.500 7.500-8',
  treu: 'M5 5l10 10M15 5 5 15',
  llum: 'M11 2.500 4.500 11.500H10L9 17.500l6.500-9H10z',
  telefon: 'M6.500 2.500h7a1.500 1.500 0 0 1 1.500 1.500v12a1.500 1.500 0 0 1-1.500 1.500h-7A1.500 1.500 0 0 1 5 16V4a1.500 1.500 0 0 1 1.500-1.500zM12.500 9a2.500 2.500 0 1 1-5 0 2.500 2.500 0 0 1 5 0zM9 15h2',
  gira: 'M4 10a6 6 0 0 1 10.300-4.200M14.800 2.800v3.400h-3.400M16 10a6 6 0 0 1-10.300 4.200M5.200 17.200v-3.400h3.400',
  amplia: 'M3.500 7.500v-4h4M12.500 3.500h4v4M16.500 12.500v4h-4M7.500 16.500h-4v-4',
  redueix: 'M7.500 3.500v4h-4M16.500 7.500h-4v-4M12.500 16.500v-4h4M3.500 12.500h4v4',
  mou: 'M4.500 3.500 15.500 9l-4.700 1.500L9 15.500z',
  mapa: 'M10 17.5c3.500-4 5-6.500 5-9a5 5 0 0 0-10 0c0 2.500 1.500 5 5 9zM10 10.300a1.800 1.800 0 1 0 0-3.600 1.800 1.800 0 0 0 0 3.600z',
  zona: 'M4 6.500 11 3.500l5.500 5-3 7.500-8-1.500z',
  linia: 'M5 15 15 5M5.500 16a1.500 1.500 0 1 1-3 0 1.500 1.500 0 0 1 3 0zM17.500 4a1.500 1.500 0 1 1-3 0 1.500 1.500 0 0 1 3 0z',
  persona: 'M10 9a2.700 2.700 0 1 0 0-5.400A2.700 2.700 0 0 0 10 9zM4.500 16.500c.4-3.500 2.600-5 5.500-5s5.100 1.500 5.500 5',
  animal: 'M4 8.500 6 5l2 2h4l2-2 2 3.500-1.500 1V14a2 2 0 0 1-2 2h-5a2 2 0 0 1-2-2V9.500zM8.500 11v.1M11.500 11v.1',
  barca: 'M3 12h14l-2 4.500H5zM10 12V3.500l5 6h-5',
  cotxe: 'M3 14v-3.500l2-4.500h10l2 4.500V14zM5.500 14v2M14.500 14v2M3.500 10.500h13',
  rodes: 'M8 13a2.700 2.700 0 1 1-5.400 0A2.700 2.700 0 0 1 8 13zM17.400 13a2.700 2.700 0 1 1-5.400 0 2.700 2.700 0 0 1 5.400 0zM5.300 13 8 7h5l1.700 6M8 7H6.500M13 7l-.8-2.500h2',
}
export type NomIcona = keyof typeof DIBUIXOS

export function Icona({ nom, mida = 20 }: { nom: NomIcona; mida?: number }) {
  return (
    <svg aria-hidden width={mida} height={mida} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.7"
      strokeLinecap="round" strokeLinejoin="round" className="flex-none"><path d={DIBUIXOS[nom]} /></svg>
  )
}

export const ICONA_TIPUS: Record<Tipus, NomIcona> = {
  ocell: 'especies', animal: 'animal', persona: 'persona', barca: 'barca', cotxe: 'cotxe', camió: 'cotxe', moto: 'rodes', bicicleta: 'rodes',
  gat: 'animal', gos: 'animal', cavall: 'animal', ovella: 'animal', vaca: 'animal',
}

export function Logo() {
  return <img src="/icona.svg" alt="" width={30} height={30} className="flex-none" />
}
