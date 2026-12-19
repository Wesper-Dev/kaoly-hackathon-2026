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
    <header className="bg-papier">
      <div className="cadre grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-2 pt-3 sm:grid-cols-[minmax(0,1fr)_auto_auto] lg:gap-x-8 lg:pt-4">
        <Link to="/" className="flex min-h-cible w-fit max-w-full flex-col justify-center gap-1 leading-tight lg:flex-row lg:items-baseline lg:gap-4">
          <span className="font-titre text-marque leading-none font-bold tracking-[-0.055em] italic">Relais</span>
          <span className="max-w-40 text-xs text-gris md:max-w-none lg:text-note">Du compte rendu à la bonne facture</span>
        </Link>
        <nav ref={menu} aria-label="Pages" className="menu-pages">
          {PAGES.map(({ vers, nom }) => (
            <NavLink key={vers} to={vers} end className="flex min-h-cible min-w-cible shrink-0 items-center border-b-3 border-transparent pt-1 text-note font-semibold text-gris hover:text-relais aria-[current=page]:border-relais aria-[current=page]:text-relais">
              {nom}
            </NavLink>
          ))}
        </nav>
        <Link to="/t" className="bouton-plein order-1 col-span-full sm:order-none sm:col-span-1">Dicter un compte rendu</Link>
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
      <main className="cadre min-w-0 flex-1 pt-4 pb-6 md:py-10"><Outlet /></main>
      <footer className="cadre note before:mb-4 before:block before:border-t before:border-filet"><strong>Données fictives</strong> · <span>Données 100 % synthétiques</span></footer>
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
