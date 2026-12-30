import { StrictMode, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { createBrowserRouter, RouterProvider } from 'react-router'
import { ProveidorCataleg } from './cataleg.tsx'
import './estils.css'
import { Marc, MarcConvidat, PAGINA } from './marc.tsx'
import { Afegits } from './pantalles/Afegits.tsx'
import { Analisis } from './pantalles/Analisis.tsx'
import { Camera } from './pantalles/Camera.tsx'
import { Cameres } from './pantalles/Cameres.tsx'
import { Colleccio } from './pantalles/Colleccio.tsx'
import { Compte } from './pantalles/Compte.tsx'
import { Porta } from './pantalles/Entrada.tsx'
import { Especies } from './pantalles/Especies.tsx'
import { Inici } from './pantalles/Inici.tsx'
import { Mapa } from './pantalles/Mapa.tsx'
import { NovaCamera } from './pantalles/NovaCamera.tsx'
import { Repas } from './pantalles/Repas.tsx'
import { UnaAnalisi } from './pantalles/UnaAnalisi.tsx'
import { Viu } from './pantalles/Viu.tsx'
import { useSessio } from './sessio.ts'
import { Capcalera, Enllac } from './ui.tsx'

function Perduda() {
  return (
    <div className={PAGINA}><title>No hi és · Fauna del Delta</title>
      <Capcalera titol="Aquesta pantalla no existeix"><Enllac a="/" estil="ple">Ves a l'inici</Enllac></Capcalera>
    </div>
  )
}

/** Qui obre un enllaç d'invitació havent entrat amb el seu usuari. */
function JaDins() {
  return (
    <div className={PAGINA}><title>Invitació · Fauna del Delta</title>
      <Capcalera titol="Aquest enllaç és per als convidats" sota="Tu ja hi has entrat amb el teu usuari."><Enllac a="/viu" estil="ple">Prova en viu</Enllac></Capcalera>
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
    { path: '/mapa', element: <Mapa /> },
    { path: '/viu', element: <Viu /> },
    { path: '/cameres/:id', element: <Camera /> },
    { path: '/analisis', element: <Analisis /> },
    { path: '/analisis/:id', element: <UnaAnalisi /> },
    { path: '/especies', element: <Especies /> },
    { path: '/afegits', element: <Afegits /> },
    { path: '/colleccio', element: <Colleccio /> },
    { path: '/compte', element: <Compte /> },
    { path: '/convidat', element: <JaDins /> },
    { path: '*', element: <Perduda /> },
  ],
}])

function Aplicacio() {
  const convidat = useSessio()?.convidat
  const [nomes] = useState(() => convidat && createBrowserRouter([{ path: '/colleccio', element: <MarcConvidat><Colleccio /></MarcConvidat> }, { path: '*', element: <MarcConvidat><Viu /></MarcConvidat> }]))
  return <RouterProvider router={nomes || camins} />
}

createRoot(document.getElementById('arrel')!).render(
  <StrictMode><Porta><ProveidorCataleg><Aplicacio /></ProveidorCataleg></Porta></StrictMode>,
)
