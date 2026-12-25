import type { Filtres, Punt } from '../api.ts'
import { edicioDe, principal, type Us } from './model.ts'

export const COLOR: Record<Us | 'res', string> = { dins: '#5CC8FF', fora: '#FFA24A', res: '#D5DEE4' }

/** Les zones dibuixades sobre una foto. Les coordenades van de 0 a 1 i es veuen sobre 1000 × 1000. */
export function DibuixZones({ zones, linia = [], esborrany = [] }: {
  zones: { id: string; punts: Punt[]; us: Us | undefined; triada?: boolean }[]; linia?: number[]; esborrany?: Punt[]
}) {
  const punts = (llista: Punt[]) => llista.map(([x, y]) => `${x * 1000},${y * 1000}`).join(' ')
  const igual = { vectorEffect: 'non-scaling-stroke' as const, strokeLinejoin: 'round' as const }
  return (
    <svg aria-hidden viewBox="0 0 1000 1000" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 h-full w-full">
      <defs>
        <pattern id="ratlles" width="22" height="22" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="22" height="22" fill="rgba(255,162,74,0.14)" /><rect width="7" height="22" fill="rgba(255,162,74,0.5)" />
        </pattern>
      </defs>
      {zones.map((z) => (
        <polygon key={z.id} {...igual} points={punts(z.punts)} stroke={COLOR[z.us ?? 'res']} strokeWidth={z.triada ? 3.5 : 2}
          fill={z.us === 'dins' ? 'rgba(92,200,255,0.14)' : z.us === 'fora' ? 'url(#ratlles)' : 'rgba(255,255,255,0.05)'} />
      ))}
      {linia.length === 4 && <line {...igual} x1={linia[0]! * 1000} y1={linia[1]! * 1000} x2={linia[2]! * 1000} y2={linia[3]! * 1000} stroke="#FFE45C" strokeWidth="4" strokeDasharray="14 8" />}
      {esborrany.length > 0 && <polyline {...igual} points={punts(esborrany)} fill="rgba(92,200,255,0.2)" stroke="#5CC8FF" strokeWidth="3" />}
    </svg>
  )
}

/** Les zones d'una càmera, com les fa servir la regla dels ocells o dels animals o, si no se'n miren, la primera activa. */
export function ZonesDe({ filtres }: { filtres: Filtres }) {
  const { zones, regles, linia, mira } = edicioDe(filtres), seva = regles[principal(mira)]
  const us = (seva?.activa ? seva : Object.values(regles).find((r) => r.activa))?.us ?? {}
  return <DibuixZones linia={linia} zones={zones.map((z) => ({ ...z, us: us[z.id] }))} />
}
