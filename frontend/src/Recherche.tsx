import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type ResumeDossier } from './api.ts'
import { useLecture, useRetarde } from './donnees.ts'
import { t } from './langue.ts'
import { enJour, libelle } from './libelles.ts'
import { Alerte, Chargement, Etat, EtatVide } from './ui.tsx'

export function Recherche({ lien }: { lien: (id: string) => string }) {
  const [texte, setTexte] = useState('')
  const [agence, setAgence] = useState('')
  const { donnees, erreur } = useLecture<ResumeDossier[]>(api.cheminRecherche(useRetarde(texte.trim(), 250), agence))

  return (
    <section aria-label={t('Recherche de dossier', 'Job search')}>
      <div className="flex flex-col gap-2 sm:flex-row sm:gap-4">
        <input
          type="search"
          aria-label={t('Chercher un dossier', 'Find a job')}
          placeholder={t('Client, numéro de bon ou machine', 'Customer, job sheet number or machine')}
          className="champ flex-1"
          value={texte}
          onChange={(e) => setTexte(e.target.value)}
        />
        <select aria-label={t('Agence', 'Branch')} className="champ sm:w-52" value={agence} onChange={(e) => setAgence(e.target.value)}>
          <option value="">{t('Toutes les agences', 'All branches')}</option>
          <option value="idf">{t('Île-de-France', 'Île-de-France')}</option>
          <option value="lyon">{t('Lyon', 'Lyon')}</option>
        </select>
      </div>
      <div className="mt-4">
        {erreur ? <Alerte>{erreur.message}</Alerte> : donnees ? <Resultats dossiers={donnees} lien={lien} /> : <Chargement quoi={t('des dossiers', 'jobs')} />}
      </div>
    </section>
  )
}

function Resultats({ dossiers, lien }: { dossiers: ResumeDossier[]; lien: (id: string) => string }) {
  if (dossiers.length === 0) {
    return <EtatVide>{t('Aucun dossier ne correspond. Essaie le nom du client ou le numéro du bon.', 'No matching jobs. Try the customer name or job sheet number.')}</EtatVide>
  }
  return (
    <ul className="liste">
      {dossiers.map((d) => (
        <li key={d.id}>
          <Link to={lien(d.id)} className="ligne-dossier items-center">
            <span className="min-w-0">
              <span className="block font-bold">{d.client.nom}</span>
              <span className="note mt-1 block">{[d.id, libelle(d.agence), d.machine?.type].filter(Boolean).join(' · ')}</span>
            </span>
            <span className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 text-sm md:flex-col md:items-end">
              <Etat code={d.etat} />
              <span className="note">{t(`intervention du ${enJour(d.date)}`, `job on ${enJour(d.date)}`)}</span>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  )
}
