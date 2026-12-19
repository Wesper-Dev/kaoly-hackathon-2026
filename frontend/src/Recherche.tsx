import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type ResumeDossier } from './api.ts'
import { useLecture, useRetarde } from './donnees.ts'
import { enJour, libelle } from './libelles.ts'
import { Alerte, Chargement } from './ui.tsx'

export function Recherche({ lien }: { lien: (id: string) => string }) {
  const [texte, setTexte] = useState('')
  const [agence, setAgence] = useState('')
  const { donnees, erreur } = useLecture<ResumeDossier[]>(api.cheminRecherche(useRetarde(texte.trim(), 250), agence))

  return (
    <section aria-label="Recherche de dossier">
      <div className="flex flex-col gap-3 sm:flex-row">
        <input
          type="search"
          aria-label="Chercher un dossier"
          placeholder="Client, numéro de bon ou machine"
          className="champ min-h-14 flex-1 text-lg"
          value={texte}
          onChange={(e) => setTexte(e.target.value)}
        />
        <select aria-label="Agence" className="champ min-h-14 sm:w-48" value={agence} onChange={(e) => setAgence(e.target.value)}>
          <option value="">Toutes les agences</option>
          <option value="idf">Île-de-France</option>
          <option value="lyon">Lyon</option>
        </select>
      </div>
      <div className="mt-4">
        {erreur ? <Alerte>{erreur.message}</Alerte> : donnees ? <Resultats dossiers={donnees} lien={lien} /> : <Chargement quoi="des dossiers" />}
      </div>
    </section>
  )
}

function Resultats({ dossiers, lien }: { dossiers: ResumeDossier[]; lien: (id: string) => string }) {
  if (dossiers.length === 0) {
    return <p className="py-8 text-gris">Aucun dossier ne correspond. Essaie le nom du client ou le numéro du bon.</p>
  }
  return (
    <ul className="divide-y divide-filet overflow-hidden rounded-xl border border-filet bg-white">
      {dossiers.map((d) => (
        <li key={d.id}>
          <Link to={lien(d.id)} className="grid gap-x-6 gap-y-1 px-5 py-4 hover:bg-relais-clair sm:grid-cols-[1fr_auto]">
            <span className="min-w-0">
              <span className="block font-semibold">{d.client.nom}</span>
              <span className="block text-sm text-gris">{[d.id, libelle(d.agence), d.machine?.type].filter(Boolean).join(' · ')}</span>
            </span>
            <span className="text-sm sm:text-right">
              <span className="block font-semibold text-relais">{libelle(d.etat)}</span>
              <span className="block text-gris">intervention du {enJour(d.date)}</span>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  )
}
