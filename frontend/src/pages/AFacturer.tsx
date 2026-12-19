import { useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import type { ResumeDossier } from '../api.ts'
import { useLecture } from '../donnees.ts'
import { t } from '../langue.ts'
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

const enBons = (nombre: number) => enNombre(nombre) + t(nombre > 1 ? ' bons' : ' bon', nombre === 1 ? ' job sheet' : ' job sheets')
const enDelai = (jours: number) => (jours === 0 ? t('dernier jour', 'last day') : jours === 1 ? t('reste 1 jour', '1 day left') : t(`reste ${jours} jours`, `${jours} days left`))

export function PageAFacturer() {
  const [agence, setAgence] = useState('')
  return (
    <>
      <Titre aide={t("Brévane fixe un délai de six semaines pour facturer. Pour chaque bon, vérifie d'abord si une facture existe déjà.", 'Brévane allows six weeks to invoice. For each job sheet, first check whether an invoice already exists.')}>
        {t('Bons à vérifier avant la clôture', 'Job sheets to check before closing')}
      </Titre>
      <label className="filtre">
        {t('Agence', 'Branch')}
        <select className="champ md:w-auto" value={agence} onChange={(e) => setAgence(e.target.value)}>
          {AGENCES.map((a) => <option key={a} value={a}>{a ? libelle(a) : t('Les deux agences', 'Both branches')}</option>)}
        </select>
      </label>
      <div key={agence} className="mt-6 space-y-8 md:space-y-10">
        <SansFacture agence={agence} />
        <TropFactures agence={agence} />
      </div>
    </>
  )
}

function SansFacture({ agence }: { agence: string }) {
  const { donnees: file, erreur } = useLecture<File>('/a-facturer?' + new URLSearchParams({ agence }))
  if (erreur) return <Alerte>{erreur.message}</Alerte>
  if (!file) return <Chargement quoi={t('des bons sans facture', 'job sheets without an invoice')} />
  const urgents = file.dossiers.filter((bon) => bon.jours_restants <= file.urgence_jours)
  const suivants = file.dossiers.filter((bon) => bon.jours_restants > file.urgence_jours)
  return (
    <>
      <div>
        <dl className="indicateurs">
          <Chiffre nom={t(`À ${file.urgence_jours} jours ou moins`, `${file.urgence_jours} days or less left`)} {...file.urgent}>{t("à traiter d'abord", 'to handle first')}</Chiffre>
          <Chiffre nom={t('Potentiel total, urgences comprises', 'Total potential, urgent included')} {...file.total}>{t('sans facture rattachée, à vérifier', 'no linked invoice, to check')}</Chiffre>
          <Chiffre nom={t('Dont à confirmer', 'Of which to confirm')} {...file.a_confirmer}>{t('un point reste à régler sur ces bons avant de facturer', 'one point to settle before invoicing')}</Chiffre>
        </dl>
        <p className="note mt-3">
          {t(`Montants hors taxes, calculés par les règles. Délais comptés au ${enJour(file.aujourdhui)}, date des données. Limite : ${file.delai_jours} jours après l'intervention.`, `Amounts excl. VAT, calculated by the rules. Time left as of ${enJour(file.aujourdhui)}, the date of the data. Limit: ${file.delai_jours} days after the job.`)}
        </p>
      </div>
      <Bons titre={t('Bons à vérifier en priorité', 'Job sheets to check first')} bons={urgents} vide={t(`Aucun bon à ${file.urgence_jours} jours ou moins de la limite.`, `No job sheets within ${file.urgence_jours} days of the limit.`)} urgent />
      <Bons titre={t('Ensuite', 'Next')} bons={suivants} vide={t('Aucun autre bon en attente.', 'No other job sheets waiting.')} />
    </>
  )
}

function Chiffre({ nom, nombre, montant, children }: Total & { nom: string; children: ReactNode }) {
  return (
    <div className="indicateur">
      <dt>{nom}</dt>
      <dd>{enEuros(montant)}</dd>
      <dd>{enBons(nombre)}, {children}</dd>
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
        <button type="button" className="bouton-clair mt-4" onClick={() => setTout(true)}>{t(`Afficher les ${enNombre(lignes.length)}`, `Show all ${enNombre(lignes.length)}`)}</button>
      )}
    </>
  )
}

function Ligne({ id, droite, children }: { id: string; droite: ReactNode; children: ReactNode }) {
  return (
    <li>
      <Link to={'/d/' + encodeURIComponent(id)} className="ligne-dossier">
        <span className="min-w-0 break-words">{children}</span>
        <span className="flex flex-wrap items-baseline justify-between gap-x-4 md:block md:text-right">{droite}</span>
      </Link>
    </li>
  )
}

function LigneBon({ bon, urgent }: { bon: Bon; urgent: boolean }) {
  return (
    <Ligne id={bon.id} droite={<>
      <span className="block font-bold">{enEuros(bon.montant)} {t('HT', 'excl. VAT')}</span>
      <span className={'pastille mt-1 font-bold ' + (urgent ? 'bg-relais-clair text-relais' : 'bg-papier text-gris')}>{enDelai(bon.jours_restants)}</span>
    </>}>
      <span className="block font-bold">{bon.client.nom}</span>
      <span className="note mt-1 block">{[bon.id, libelle(bon.agence), libelle(bon.type)].join(' · ')}</span>
      <span className="note mt-1 block">{t(`Passage du ${enJour(bon.date)}, à facturer avant le ${enJour(bon.echeance)} inclus. Responsable : ${bon.responsable.nom}`, `Visit on ${enJour(bon.date)}, invoice by ${enJour(bon.echeance)}. Assigned to: ${bon.responsable.nom}`)}</span>
      {bon.points.map((point) => <span key={point} className="mt-2 block border-l-2 border-relais pl-2 text-note font-semibold text-alerte">{t('À confirmer : ', 'To confirm: ')}{point}</span>)}
    </Ligne>
  )
}

function TropFactures({ agence }: { agence: string }) {
  const { donnees, erreur } = useLecture<{ total: Total; dossiers: TropFacture[] }>('/a-facturer/trop-factures?' + new URLSearchParams({ agence }))
  return (
    <section aria-label={t('Factures à vérifier avant relance', 'Invoices to check before chasing payment')}>
      <h2 className="titre-section">{t('Factures à vérifier avant relance', 'Invoices to check before chasing payment')}</h2>
      <p className="mt-2 mb-4 max-w-prose text-gris">
        {t("Factures non réglées, possiblement trop élevées : le client est sous contrat, le montant est celui d'un client sans contrat.", 'Unpaid invoices, possibly too high: the customer has a contract but was charged the non-contract rate.')}
        {donnees && donnees.total.nombre > 0 && t(` ${enNombre(donnees.total.nombre)} à vérifier, ${enEuros(donnees.total.montant)} HT en trop au calcul.`, ` ${enNombre(donnees.total.nombre)} to check, ${enEuros(donnees.total.montant)} excl. VAT potentially overbilled.`)}
      </p>
      {erreur && <Alerte>{erreur.message}</Alerte>}
      {!donnees && !erreur && <Chargement quoi={t('des factures à corriger', 'invoices to correct')} />}
      {donnees?.dossiers.length === 0 && <EtatVide>{t('Aucune facture à corriger ici.', 'No invoices to correct here.')}</EtatVide>}
      {donnees && donnees.dossiers.length > 0 && <Liste lignes={donnees.dossiers.map((bon) => <LigneTropFacture key={bon.id} {...bon} />)} />}
    </section>
  )
}

function LigneTropFacture({ id, agence, client, facture, date_facture, montant_facture, montant_du, ecart }: TropFacture) {
  return (
    <Ligne id={id} droite={<>
      <span className="block font-bold">{enEuros(ecart)} {t('HT en trop ?', 'excl. VAT overbilled?')}</span>
      <span className="note mt-1 block">{t(`facturé ${enEuros(montant_facture)}, calculé ${enEuros(montant_du)}`, `invoiced ${enEuros(montant_facture)}, calculated ${enEuros(montant_du)}`)}</span>
    </>}>
      <span className="block font-bold">{client}</span>
      <span className="note mt-1 block">{[id, libelle(agence), t(`${facture} du ${enJour(date_facture)}`, `${facture} dated ${enJour(date_facture)}`)].join(' · ')}</span>
    </Ligne>
  )
}
