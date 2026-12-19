import { api, type Dossier, type Paiement } from './api.ts'
import { useEnvoi, useLecture } from './donnees.ts'
import { LienACopier } from './LienACopier.tsx'
import { enDate } from './libelles.ts'
import { Alerte } from './ui.tsx'

/** Chaque lecture interroge Stripe : inutile d'aller au rythme du dossier. */
const PERIODE_MS = 3000

export function ExportFacture({ id }: { id: string }) {
  return (
    <div className="mt-5">
      <a className="bouton-clair w-full" href={api.adresseExport(id)} download>Exporter la facture structurée (XML)</a>
      <p className="mt-2 text-sm text-gris">
        Brouillon au format Factur-X, non transmis à une plateforme agréée. Le SIREN et le numéro de TVA de Brévane, absents des exports, restent à compléter.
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
        <p className="rounded-lg bg-relais-clair px-4 py-3 font-semibold text-relais">Payé (mode test){paiement.paye_le && `, le ${enDate(paiement.paye_le)}`}</p>
      )}
      {paiement?.etat === 'en_attente' && paiement.url && (
        <><p className="font-semibold">Lien de paiement (mode test) : en attente</p><LienACopier nom="Lien de paiement" adresse={paiement.url} /></>
      )}
      {paiement?.etat === 'expire' && <p className="mb-3 text-alerte">Le lien de paiement a expiré.</p>}
      {(paiement?.etat === 'aucun' || paiement?.etat === 'expire') && (
        <button type="button" className="bouton-clair w-full" disabled={enCours} onClick={() => envoyer(async () => remplacer(await api.creerLienPaiement(dossier.id)))}>
          Créer un lien de paiement (mode test)
        </button>
      )}
      {message && <div className="mt-3"><Alerte>{message}</Alerte></div>}
    </div>
  )
}
