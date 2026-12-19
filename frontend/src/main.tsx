import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, NavLink, Outlet, Route, Routes } from 'react-router-dom'
import { ChoixIdentite, FournisseurIdentite } from './identite.tsx'
import { Accueil } from './pages/Accueil.tsx'
import { PageDossier } from './pages/Dossier.tsx'
import { PagePreuve } from './pages/Preuve.tsx'
import { PageSuivi } from './pages/Suivi.tsx'
import { Technicien } from './pages/Technicien.tsx'
import { Vision } from './pages/Vision.tsx'
import './styles.css'

const PAGES = [
  { vers: '/', nom: 'Dossiers' },
  { vers: '/t', nom: 'Dicter' },
  { vers: '/preuve', nom: 'Preuve' },
  { vers: '/vision', nom: 'Vision' },
]

function Entete() {
  return (
    <header className="border-b border-filet bg-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-5 gap-y-1 px-4 py-2 sm:gap-x-8 sm:px-6">
        <Link to="/" className="flex min-h-11 items-center text-xl font-extrabold text-relais">Relais</Link>
        <nav aria-label="Pages" className="flex gap-3 text-sm sm:gap-6 sm:text-base">
          {PAGES.map(({ vers, nom }) => (
            <NavLink key={vers} to={vers} end className="flex min-h-11 items-center border-b-2 border-transparent text-gris aria-[current=page]:border-relais aria-[current=page]:font-semibold aria-[current=page]:text-encre">
              {nom}
            </NavLink>
          ))}
        </nav>
        <div className="w-full min-w-0 md:ml-auto md:w-auto"><ChoixIdentite /></div>
      </div>
    </header>
  )
}

function PageInconnue() {
  return <p role="alert" className="py-8">Cette page n'existe pas. <Link to="/" className="lien">Revenir aux dossiers</Link></p>
}

function PagesInternes() {
  return <><Entete /><Contenu /></>
}

function Contenu() {
  return (
    <>
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 sm:py-10"><Outlet /></main>
      <footer className="border-t border-filet px-4 py-5 text-center text-sm text-gris">Données 100 % synthétiques</footer>
    </>
  )
}

function Application() {
  return (
    <div className="flex min-h-dvh flex-col">
      <Routes>
        <Route element={<Contenu />}>
          <Route path="/suivi/:jeton" element={<PageSuivi />} />
        </Route>
        <Route element={<PagesInternes />}>
          <Route path="/" element={<Accueil />} />
          <Route path="/t" element={<Technicien />} />
          <Route path="/d/:id" element={<PageDossier />} />
          <Route path="/preuve" element={<PagePreuve />} />
          <Route path="/vision" element={<Vision />} />
          <Route path="*" element={<PageInconnue />} />
        </Route>
      </Routes>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <FournisseurIdentite>
        <Application />
      </FournisseurIdentite>
    </BrowserRouter>
  </StrictMode>,
)
