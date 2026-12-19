import { api, type Dossier, type Paiement } from './api.ts'
import { useEnvoi, useLecture } from './donnees.ts'
import { t } from './langue.ts'
import { LienACopier } from './LienACopier.tsx'
import { enDate } from './libelles.ts'
import { Alerte } from './ui.tsx'

/** L'API relit Stripe toutes les 5 secondes au plus. */
const PERIODE_MS = 5000

export function ExportFacture({ id }: { id: string }) {
  return (
    <div className="mt-5">
      <a className="bouton-clair w-full" href={api.adresseExport(id)} download>{t('Exporter la facture structurée (XML)', 'Export structured invoice (XML)')}</a>
      <p className="mt-2 text-sm text-gris">
        {t('Brouillon au format Factur-X, non transmis à une plateforme agréée. Le SIREN et le numéro de TVA de Brévane, absents des exports, restent à compléter.', 'Draft in Factur-X format, not sent to an approved platform. Brévane’s SIREN and VAT number are missing from the exports and still need to be added.')}
      </p>
    </div>
  )
}

export function PaiementFacture({ dossier }: { dossier: Dossier }) {
  const { donnees: paiement, erreur: erreurLecture, remplacer } = useLecture<Paiement>(api.cheminPaiement(dossier.id), PERIODE_MS)
  const { enCours, erreur, envoyer } = useEnvoi()
  const message = erreur ?? erreurLecture?.message
  return (
    <div className="mt-5" aria-live="polite">
      {paiement?.etat === 'paye' && (
        <p className="rounded-lg bg-relais-clair px-4 py-3 font-semibold text-relais">{t('Payé (mode test)', 'Paid (test mode)')}{paiement.paye_le && t(`, le ${enDate(paiement.paye_le)}`, ` on ${enDate(paiement.paye_le)}`)}</p>
      )}
      {paiement?.etat === 'en_attente' && paiement.url && (
        <><p className="font-semibold">{t('Lien de paiement (mode test) : en attente', 'Payment link (test mode): pending')}</p><LienACopier nom={t('Lien de paiement', 'Payment link')} adresse={paiement.url} /></>
      )}
      {paiement?.etat === 'expire' && <p className="mb-3 text-alerte">{t('Le lien de paiement a expiré.', 'The payment link has expired.')}</p>}
      {(paiement?.etat === 'aucun' || paiement?.etat === 'expire') && (
        <button type="button" className="bouton-clair w-full" disabled={enCours} onClick={() => envoyer(async () => remplacer(await api.creerLienPaiement(dossier.id)))}>
          {t('Créer un lien de paiement (mode test)', 'Create a payment link (test mode)')}
        </button>
      )}
      {message && <div className="mt-3"><Alerte>{message}</Alerte></div>}
    </div>
  )
}
