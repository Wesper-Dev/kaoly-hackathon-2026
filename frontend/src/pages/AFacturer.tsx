import { useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import type { ResumeDossier } from '../api.ts'
import { useLecture } from '../donnees.ts'
import { enEuros, enJour, enNombre, libelle } from '../libelles.ts'
import { Alerte, Chargement, EtatVide, Titre } from '../ui.tsx'

type Total = { nombre: number; montant: number }
type Bon = Pick<ResumeDossier, 'id' | 'agence' | 'client' | 'type' | 'date'> & {
  echeance: string
  jours_restants: number
  montant: number
  points: string[]
  responsable: { nom: string }
}
type File = {
  aujourdhui: string
  delai_jours: number
  urgence_jours: number
  total: Total
  urgent: Total
  a_confirmer: Total
  dossiers: Bon[]
}
type TropFacture = {
  id: string
  agence: string
  client: string
  facture: string
  date_facture: string
  montant_facture: number
  montant_du: number
  ecart: number
}

const AGENCES = ['', 'lyon', 'idf']
const PREMIERS = 20

const enBons = (nombre: number) => enNombre(nombre) + (nombre > 1 ? ' bons' : ' bon')
const enDelai = (jours: number) => (jours === 0 ? 'dernier jour' : jours === 1 ? 'reste 1 jour' : `reste ${jours} jours`)

export function PageAFacturer() {
  const [agence, setAgence] = useState('')
  return (
    <>
      <Titre aide="Des bons terminés, sans facture rattachée, à vérifier. Passé six semaines, Brévane ne les facture plus (règle de clôture de la comptabilité).">
        À facturer avant la limite
      </Titre>
      <label className="flex items-center gap-3 font-semibold">
        Agence
        <select className="champ w-auto" value={agence} onChange={(e) => setAgence(e.target.value)}>
          {AGENCES.map((a) => <option key={a} value={a}>{a ? libelle(a) : 'Les deux agences'}</option>)}
        </select>
      </label>
      <div key={agence} className="mt-6 space-y-12">
        <SansFacture agence={agence} />
        <TropFactures agence={agence} />
      </div>
    </>
  )
}

function SansFacture({ agence }: { agence: string }) {
  const { donnees: file, erreur } = useLecture<File>('/a-facturer?' + new URLSearchParams({ agence }))
  if (erreur) return <Alerte>{erreur.message}</Alerte>
  if (!file) return <Chargement quoi="des bons sans facture" />
  const urgents = file.dossiers.filter((bon) => bon.jours_restants <= file.urgence_jours)
  const suivants = file.dossiers.filter((bon) => bon.jours_restants > file.urgence_jours)
  return (
    <>
      <div>
        <dl className="grid gap-4 md:grid-cols-3">
          <Chiffre nom={`À ${file.urgence_jours} jours ou moins`} {...file.urgent}>à traiter d'abord</Chiffre>
          <Chiffre nom="Encore dans le délai" {...file.total}>sans facture rattachée, à vérifier</Chiffre>
          <Chiffre nom="Dont à confirmer" {...file.a_confirmer}>un point reste à régler sur ces bons avant de facturer</Chiffre>
        </dl>
        <p className="mt-3 text-sm text-gris">
          Montants hors taxes, calculés par les règles. Délais comptés au {enJour(file.aujourdhui)}, date des données. Limite : {file.delai_jours} jours après l'intervention.
        </p>
      </div>
      <Bons titre="À facturer en premier" bons={urgents} vide={`Aucun bon à ${file.urgence_jours} jours ou moins de la limite.`} urgent />
      <Bons titre="Ensuite" bons={suivants} vide="Aucun autre bon en attente." />
    </>
  )
}

function Chiffre({ nom, nombre, montant, children }: Total & { nom: string; children: ReactNode }) {
  return (
    <div className="feuille">
      <dt className="font-semibold">{nom}</dt>
      <dd className="mt-1 text-3xl font-bold tracking-tight tabular-nums">{enEuros(montant)}</dd>
      <dd className="mt-2 text-gris">{enBons(nombre)}, {children}</dd>
    </div>
  )
}

function Bons({ titre, bons, vide, urgent = false }: { titre: string; bons: Bon[]; vide: string; urgent?: boolean }) {
  return (
    <section aria-label={titre}>
      <h2 className="titre-section mb-4">{titre}</h2>
      {bons.length === 0 ? <EtatVide>{vide}</EtatVide> : <Liste lignes={bons.map((bon) => <LigneBon key={bon.id} bon={bon} urgent={urgent} />)} />}
    </section>
  )
}

function Liste({ lignes }: { lignes: ReactNode[] }) {
  const [tout, setTout] = useState(false)
  return (
    <>
      <ul className="liste">{tout ? lignes : lignes.slice(0, PREMIERS)}</ul>
      {!tout && lignes.length > PREMIERS && (
        <button type="button" className="bouton-clair mt-4" onClick={() => setTout(true)}>Afficher les {enNombre(lignes.length)}</button>
      )}
    </>
  )
}

function Ligne({ id, droite, children }: { id: string; droite: ReactNode; children: ReactNode }) {
  return (
    <li>
      <Link to={'/d/' + encodeURIComponent(id)} className="grid gap-x-6 gap-y-2 px-5 py-4 transition-colors hover:bg-relais-clair sm:grid-cols-[1fr_auto]">
        <span className="min-w-0 break-words">{children}</span>
        <span className="tabular-nums sm:text-right">{droite}</span>
      </Link>
    </li>
  )
}

function LigneBon({ bon, urgent }: { bon: Bon; urgent: boolean }) {
  return (
    <Ligne id={bon.id} droite={<>
      <span className="block font-semibold">{enEuros(bon.montant)} HT</span>
      <span className={'pastille mt-1 ' + (urgent ? 'bg-alerte-clair text-alerte' : 'bg-papier text-gris')}>{enDelai(bon.jours_restants)}</span>
    </>}>
      <span className="block font-semibold">{bon.client.nom}</span>
      <span className="block text-sm text-gris">{[bon.id, libelle(bon.agence), libelle(bon.type)].join(' · ')}</span>
      <span className="block text-sm text-gris">Passage du {enJour(bon.date)}, à facturer avant le {enJour(bon.echeance)} inclus. Responsable : {bon.responsable.nom}</span>
      {bon.points.map((point) => <span key={point} className="mt-1 block text-sm text-alerte">À confirmer : {point}</span>)}
    </Ligne>
  )
}

function TropFactures({ agence }: { agence: string }) {
  const { donnees, erreur } = useLecture<{ total: Total; dossiers: TropFacture[] }>('/a-facturer/trop-factures?' + new URLSearchParams({ agence }))
  return (
    <section aria-label="À corriger avant de relancer">
      <h2 className="titre-section">À corriger avant de relancer</h2>
      <p className="mt-1 mb-4 max-w-2xl text-gris">
        Factures non réglées, possiblement trop élevées : le client est sous contrat, le montant est celui d'un client sans contrat.
        {donnees && donnees.total.nombre > 0 && ` ${enNombre(donnees.total.nombre)} à vérifier, ${enEuros(donnees.total.montant)} HT en trop au calcul.`}
      </p>
      {erreur && <Alerte>{erreur.message}</Alerte>}
      {!donnees && !erreur && <Chargement quoi="des factures à corriger" />}
      {donnees?.dossiers.length === 0 && <EtatVide>Aucune facture à corriger ici.</EtatVide>}
      {donnees && donnees.dossiers.length > 0 && <Liste lignes={donnees.dossiers.map((bon) => <LigneTropFacture key={bon.id} {...bon} />)} />}
    </section>
  )
}

function LigneTropFacture({ id, agence, client, facture, date_facture, montant_facture, montant_du, ecart }: TropFacture) {
  return (
    <Ligne id={id} droite={<>
      <span className="block font-semibold">{enEuros(ecart)} HT en trop ?</span>
      <span className="block text-sm text-gris">facturé {enEuros(montant_facture)}, calculé {enEuros(montant_du)}</span>
    </>}>
      <span className="block font-semibold">{client}</span>
      <span className="block text-sm text-gris">{[id, libelle(agence), `${facture} du ${enJour(date_facture)}`].join(' · ')}</span>
    </Ligne>
  )
}
