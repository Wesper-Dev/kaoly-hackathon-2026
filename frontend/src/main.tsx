import { StrictMode, useEffect, useRef } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, NavLink, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { ChoixIdentite, FournisseurIdentite } from './identite.tsx'
import { Accueil } from './pages/Accueil.tsx'
import { PageAFacturer } from './pages/AFacturer.tsx'
import { PageDirigeant } from './pages/Dirigeant.tsx'
import { PageDossier } from './pages/Dossier.tsx'
import { PageGaranties } from './pages/Garanties.tsx'
import { PagePreuve } from './pages/Preuve.tsx'
import { PageRentabilite } from './pages/Rentabilite.tsx'
import { PageSuivi } from './pages/Suivi.tsx'
import { Technicien } from './pages/Technicien.tsx'
import { Vision } from './pages/Vision.tsx'
import './styles.css'

const PAGES = [
  { vers: '/', nom: 'Accueil' },
  { vers: '/dirigeant', nom: 'Dirigeant' },
  { vers: '/a-facturer', nom: 'À facturer' },
  { vers: '/garanties', nom: 'Garanties' },
  { vers: '/preuve', nom: 'Preuve' },
  { vers: '/rentabilite', nom: 'Rentabilité' },
  { vers: '/vision', nom: 'Vision' },
]

function Entete() {
  const menu = useRef<HTMLElement>(null)
  const { pathname } = useLocation()
  // Sur téléphone, le menu défile : la page ouverte y reste visible.
  useEffect(() => {
    menu.current?.querySelector('[aria-current=page]')?.scrollIntoView({ inline: 'center', block: 'nearest' })
  }, [pathname])
  return (
    <header className="border-b border-filet bg-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-2 px-4 pt-3 sm:px-6">
        <Link to="/" className="flex min-h-11 max-w-40 flex-col sm:max-w-none justify-center leading-tight">
          <span className="text-2xl font-extrabold tracking-tight text-relais">Relais</span>
          <span className="text-xs text-gris">Du compte rendu à la bonne facture</span>
        </Link>
        <nav ref={menu} aria-label="Pages" className="order-last -mx-4 mt-1 flex w-dvw defile gap-5 overflow-x-auto px-4 sm:mx-0 sm:w-full sm:gap-6 sm:px-0">
          {PAGES.map(({ vers, nom }) => (
            <NavLink key={vers} to={vers} end className="flex min-h-11 shrink-0 items-center border-b-2 border-transparent text-gris aria-[current=page]:border-relais aria-[current=page]:font-semibold aria-[current=page]:text-encre">
              {nom}
            </NavLink>
          ))}
        </nav>
        <Link to="/t" className="bouton-plein order-1 min-h-11 w-full sm:order-none sm:ml-auto sm:w-auto">Dicter un compte rendu</Link>
        <ChoixIdentite />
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
      <footer className="border-t border-filet px-4 py-6 text-center text-sm text-gris"><strong>Données fictives</strong> · <span>Données 100 % synthétiques</span></footer>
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
          <Route path="/dirigeant" element={<PageDirigeant />} />
          <Route path="/t" element={<Technicien />} />
          <Route path="/d/:id" element={<PageDossier />} />
          <Route path="/a-facturer" element={<PageAFacturer />} />
          <Route path="/garanties" element={<PageGaranties />} />
          <Route path="/preuve" element={<PagePreuve />} />
          <Route path="/rentabilite" element={<PageRentabilite />} />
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
