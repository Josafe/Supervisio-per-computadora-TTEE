import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { createBrowserRouter, RouterProvider } from 'react-router'
import { ProveidorCataleg } from './cataleg.tsx'
import './estils.css'
import { Marc, PAGINA } from './marc.tsx'
import { Analisis } from './pantalles/Analisis.tsx'
import { Camera } from './pantalles/Camera.tsx'
import { Cameres } from './pantalles/Cameres.tsx'
import { Compte } from './pantalles/Compte.tsx'
import { Porta } from './pantalles/Entrada.tsx'
import { Especies } from './pantalles/Especies.tsx'
import { Inici } from './pantalles/Inici.tsx'
import { NovaCamera } from './pantalles/NovaCamera.tsx'
import { Repas } from './pantalles/Repas.tsx'
import { UnaAnalisi } from './pantalles/UnaAnalisi.tsx'
import { Capcalera, Enllac } from './ui.tsx'

function Perduda() {
  return (
    <div className={PAGINA}><title>No hi és · Fauna del Delta</title>
      <Capcalera titol="Aquesta pantalla no existeix"><Enllac a="/" estil="ple">Ves a l'inici</Enllac></Capcalera>
    </div>
  )
}

const camins = createBrowserRouter([{
  element: <Marc />,
  children: [
    { path: '/', element: <Inici /> },
    { path: '/repas', element: <Repas /> },
    { path: '/cameres', element: <Cameres /> },
    { path: '/cameres/nova', element: <NovaCamera /> },
    { path: '/cameres/:id', element: <Camera /> },
    { path: '/analisis', element: <Analisis /> },
    { path: '/analisis/:id', element: <UnaAnalisi /> },
    { path: '/especies', element: <Especies /> },
    { path: '/compte', element: <Compte /> },
    { path: '*', element: <Perduda /> },
  ],
}])

createRoot(document.getElementById('arrel')!).render(
  <StrictMode><Porta><ProveidorCataleg><RouterProvider router={camins} /></ProveidorCataleg></Porta></StrictMode>,
)
