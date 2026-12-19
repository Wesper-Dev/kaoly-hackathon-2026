import { StrictMode, useEffect, useRef } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, NavLink, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { ChoixIdentite, FournisseurIdentite } from './identite.tsx'
import { choisirLangue, langue, t } from './langue.ts'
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
  { vers: '/', nom: t('Accueil', 'Home') },
  { vers: '/dirigeant', nom: t('Dirigeant', 'Owner') },
  { vers: '/a-facturer', nom: t('À facturer', 'To invoice') },
  { vers: '/garanties', nom: t('Garanties', 'Warranties') },
  { vers: '/preuve', nom: t('Preuve', 'Proof') },
  { vers: '/rentabilite', nom: t('Rentabilité', 'Profitability') },
  { vers: '/vision', nom: t('Vision', 'Vision') },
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
          <span className="max-w-40 text-xs text-gris md:max-w-none lg:text-note">{t('Du compte rendu à la bonne facture', 'From job report to the right invoice')}</span>
        </Link>
        <nav ref={menu} aria-label={t('Pages', 'Pages')} className="menu-pages">
          {PAGES.map(({ vers, nom }) => (
            <NavLink key={vers} to={vers} end className="flex min-h-cible min-w-cible shrink-0 items-center border-b-3 border-transparent pt-1 text-note font-semibold text-gris hover:text-relais aria-[current=page]:border-relais aria-[current=page]:text-relais">
              {nom}
            </NavLink>
          ))}
        </nav>
        <Link to="/t" className="bouton-plein order-1 col-span-full sm:order-none sm:col-span-1">{t('Dicter un compte rendu', 'Dictate a job report')}</Link>
        <div className="flex min-w-0 items-start justify-end gap-2 max-[22rem]:flex-col max-[22rem]:items-end max-[22rem]:gap-0">
          <ChoixIdentite />
          <button type="button" className="flex min-h-cible min-w-cible shrink-0 items-center justify-center text-note font-semibold text-gris hover:text-relais" aria-label={t('Passer en anglais', 'Switch to French')} onClick={() => choisirLangue(langue === 'en' ? 'fr' : 'en')}>
            {t('EN', 'FR')}
          </button>
        </div>
      </div>
    </header>
  )
}

function PageInconnue() {
  return <p role="alert" className="py-8">{t("Cette page n'existe pas.", "This page doesn't exist.")}{' '}<Link to="/" className="lien">{t('Revenir aux dossiers', 'Back to jobs')}</Link></p>
}

function PagesInternes() {
  return <><Entete /><Contenu /></>
}

function Contenu() {
  return (
    <>
      <main className="cadre min-w-0 flex-1 pt-4 pb-6 md:py-10"><Outlet /></main>
      <footer className="cadre note before:mb-4 before:block before:border-t before:border-filet"><strong>{t('Données fictives', 'Fictional data')}</strong> · <span>{t('Données 100 % synthétiques', '100% synthetic data')}</span></footer>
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

document.documentElement.lang = langue

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <FournisseurIdentite>
        <Application />
      </FournisseurIdentite>
    </BrowserRouter>
  </StrictMode>,
)
