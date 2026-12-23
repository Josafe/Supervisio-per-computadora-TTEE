import { useCallback, useEffect, useRef, useState } from 'react'
import { demana, type ErrorApi } from './api.ts'

export interface Dades<T> {
  dades: T | null
  error: ErrorApi | null
  refresca: () => void
}

/**
 * Demana una adreça de l'API i, si es diu cada quants mil·lisegons, la va tornant a demanar.
 * Mentre arriba la següent, o si falla, es conserva l'última resposta bona.
 */
export function useDades<T>(cami: string | null, cada?: (dades: T | null) => number | null): Dades<T> {
  const [estat, setEstat] = useState<{ cami: string | null; dades: T | null; error: ErrorApi | null }>(
    { cami, dades: null, error: null })
  const [volta, setVolta] = useState(0)
  const espera = useRef(cada)
  espera.current = cada

  useEffect(() => {
    if (cami === null) return
    const control = new AbortController()
    let rellotge: ReturnType<typeof setTimeout> | undefined
    let ultima: T | null = null
    const passa = async () => {
      try {
        ultima = await demana<T>(cami, { senyal: control.signal })
        if (control.signal.aborted) return
        setEstat({ cami, dades: ultima, error: null })
      } catch (error) {
        if (control.signal.aborted) return
        setEstat((abans) => ({ cami, dades: abans.cami === cami ? abans.dades : null, error: error as ErrorApi }))
      }
      const temps = espera.current?.(ultima)
      if (temps) rellotge = setTimeout(passa, temps)
    }
    void passa()
    return () => {
      control.abort()
      clearTimeout(rellotge)
    }
  }, [cami, volta])

  const refresca = useCallback(() => setVolta((v) => v + 1), [])
  // En canviar d'adreça, el que hi havia ja no val.
  return estat.cami === cami ? { dades: estat.dades, error: estat.error, refresca } : { dades: null, error: null, refresca }
}
