import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ErreurApi, type Contrat, type Dossier, type Doute, type FacturePreparee, type LigneFacture, type Portee } from './api.ts'
import { AutreContrat } from './AutreContrat.tsx'
import { useEnvoi } from './donnees.ts'
import { useAuteur, useComptabilite } from './identite.tsx'
import { t } from './langue.ts'
import { enDate, enEuros, enJour, enNombre, enPeriode, libelle } from './libelles.ts'
import { ExportFacture, PaiementFacture } from './SuiteFacture.tsx'
import { Alerte, Attention, ModeSecours, PointsAVerifier, tousVerifies } from './ui.tsx'

type Props = { dossier: Dossier; surChangement: (dossier: Dossier) => void }

export function Facture({ dossier, surChangement: remplacer, paiementActif }: Props & { paiementActif: boolean }) {
  const facture = dossier.facture_preparee
  const preparee = facture !== null && facture.lignes.length > 0
  const [lue, setLue] = useState<string | null>(null)
  if (preparee && lue === null) setLue(facture.empreinte)

  /** Ce que cette personne vient de faire elle-même n'est pas à relire ; ce que fait quelqu'un d'autre l'est. */
  function surChangement(nouveau: Dossier) {
    setLue(nouveau.facture_preparee?.empreinte ?? null)
    remplacer(nouveau)
  }

  return (
    <section className="feuille @container" aria-labelledby="facture">
      <h2 id="facture" className="titre-section">{t('Facture préparée', 'Draft invoice')}</h2>
      {dossier.ticket?.mode === 'secours' && <div className="mt-3"><ModeSecours motif={dossier.ticket.motif_secours} /></div>}
      {facture?.bloquee && <div className="mt-3"><Attention>{!rienAFacturer(facture) && <strong>{t('Facture bloquée. ', 'Invoice on hold. ')}</strong>}{facture.motif}</Attention></div>}
      {facture && facture.a_verifier.length > 0 && !estValidable(dossier) && <Doutes doutes={facture.a_verifier} />}
      {!preparee && (
        <p className="mt-2 text-gris">
          {t('Pas encore de facture.', 'No invoice yet.')} {dossier.prochaine_action?.role === 'technicien' && <Link className="lien" to={'/t?dossier=' + encodeURIComponent(dossier.id)}>{t('Dicter le compte rendu', 'Dictate the job report')}</Link>}
        </p>
      )}
      {facture && preparee && (
        <>
          <p className="note mt-2">{t('Ouvre une ligne pour vérifier le tarif et ce que couvre le contrat.', 'Open a line to check the rate and what the contract covers.')}</p>
          <ul className="mt-3 divide-y divide-filet border-y border-filet">
            {facture.lignes.map((ligne) => (
              <Ligne key={ligne.id + (ligne.reference ?? ligne.libelle)} ligne={ligne} dossier={dossier} corrigeable={dossier.etat === 'facture_a_valider'} surChangement={surChangement} />
            ))}
          </ul>
          <Totaux total_ht={facture.total_ht} tva={facture.tva} total_ttc={facture.total_ttc} />
          {estValidable(dossier) && lue !== null && lue !== facture.empreinte
            ? <FactureChangee total_ht={facture.total_ht} surRelecture={() => setLue(facture.empreinte)} />
            : <Validation dossier={dossier} surChangement={surChangement} />}
          {facture.validee_par && <ExportFacture id={dossier.id} />}
          {facture.validee_par && paiementActif && facture.total_ttc > 0 && <PaiementFacture dossier={dossier} />}
          <AutreContrat key={facture.empreinte} id={dossier.id} />
        </>
      )}
      {dossier.facture_historique && <FactureDOrigine {...dossier.facture_historique} />}
    </section>
  )
}

function Doutes({ doutes }: { doutes: Doute[] }) {
  return (
    <div className="mt-3">
      <Attention>
        <strong>{t('À vérifier', 'To check')}</strong>
        <ul>{doutes.map(({ code, texte }) => <li key={code}>{texte}</li>)}</ul>
      </Attention>
    </div>
  )
}

function Totaux({ total_ht, tva, total_ttc }: { total_ht: number; tva: number; total_ttc: number }) {
  return (
    <dl className="solde grid min-w-0 grid-cols-[minmax(0,1fr)_auto] items-baseline gap-x-2 gap-y-1 py-4 text-right sm:gap-x-6 [&>dt]:text-left [&>dt:first-child]:font-bold">
      <dt>{t('Total HT', 'Total excl. VAT')}</dt><dd className="total text-[length:min(var(--text-total),10.75cqi)] whitespace-nowrap">{enEuros(total_ht)}</dd>
      <dt className="text-gris">{t('TVA', 'VAT')}</dt><dd className="text-gris">{enEuros(tva)}</dd>
      <dt className="text-gris">{t('Total TTC', 'Total incl. VAT')}</dt><dd className="text-gris">{enEuros(total_ttc)}</dd>
    </dl>
  )
}

/** Tout est compris dans le contrat : il reste à une personne de le confirmer. */
export const rienAFacturer = (facture: FacturePreparee) => facture.lignes.length > 0 && facture.total_ht === 0

function estValidable({ etat, facture_preparee: facture }: Dossier): boolean {
  if (etat !== 'facture_a_valider' || !facture || facture.lignes.length === 0) return false
  return !facture.bloquee || rienAFacturer(facture)
}

function Validation({ dossier, surChangement }: Props) {
  const auteur = useAuteur()
  const [verifies, setVerifies] = useState<string[]>([])
  const { estComptable } = useComptabilite()
  const { enCours, erreur, envoyer } = useEnvoi()
  const facture = dossier.facture_preparee!
  if (facture.validee_par) {
    return (
      <p className="mt-4 border-l-4 border-relais bg-relais-clair px-4 py-3 font-semibold text-relais">
        {t('Facture validée par', 'Invoice approved by')} {facture.validee_par}{facture.validee_le && t(`, le ${enDate(facture.validee_le)}`, ` on ${enDate(facture.validee_le)}`)}
      </p>
    )
  }
  if (!estValidable(dossier)) return null
  const points = facture.a_verifier.map((doute) => doute.texte)
  const aVerifier = !tousVerifies(points, verifies)
  const codesRegles = facture.a_verifier.filter((doute) => verifies.includes(doute.texte)).map((doute) => doute.code)

  async function valider() {
    try {
      surChangement(await api.valider(dossier.id, { auteur, points_regles: codesRegles, empreinte: facture.empreinte }))
    } catch (refus) {
      if (!(refus instanceof ErreurApi) || refus.statut !== 409) throw refus
      surChangement(await api.lire<Dossier>(api.cheminDossier(dossier.id)))
      setVerifies([])
      throw new Error(refus.message + t('. Le dossier vient d’être rechargé : relis-le avant de valider.', '. The job has just been reloaded: review it before approving.'))
    }
  }

  return (
    <div className="mt-4 space-y-3">
      {points.length > 0 && <PointsAVerifier points={points} verifies={verifies} changer={setVerifies} />}
      {!estComptable && <ReserveComptabilite />}
      {estComptable && aVerifier && <p className="text-alerte">{t('Coche chaque point à vérifier pour valider.', 'Tick every item to check before approving.')}</p>}
      {estComptable && (
        <>
          <button type="button" className="bouton-plein w-full" disabled={enCours || aVerifier} onClick={() => envoyer(valider)}>
            {rienAFacturer(facture) ? t('Confirmer : rien à facturer', 'Confirm: nothing to invoice') : t('Valider la facture', 'Approve invoice')}
          </button>
          <p className="text-sm text-gris">{t(`La validation sera enregistrée au nom de ${auteur}. Aucun envoi au client.`, `Approval will be recorded under ${auteur}. Nothing is sent to the customer.`)}</p>
        </>
      )}
      {erreur && <Alerte>{erreur}</Alerte>}
    </div>
  )
}

function FactureChangee({ total_ht, surRelecture }: { total_ht: number; surRelecture: () => void }) {
  return (
    <div className="mt-4 space-y-3" role="alert">
      <Attention><strong>{t('La facture a changé pendant ta lecture.', 'The invoice changed while you were reading it.')}</strong> {t(`Son total est maintenant de ${enEuros(total_ht)} HT. Relis les lignes avant de valider.`, `The total is now ${enEuros(total_ht)} excl. VAT. Review the lines before approving.`)}</Attention>
      <button type="button" className="bouton-clair w-full" onClick={surRelecture}>{t("J'ai relu la facture", "I've reviewed the invoice")}</button>
    </div>
  )
}

function ReserveComptabilite() {
  const { devenirComptable } = useComptabilite()
  return (
    <div className="space-y-2">
      <p className="font-semibold">{t('Réservé à la comptabilité', 'Accounting only')}</p>
      <button type="button" className="bouton-clair w-full py-2" onClick={devenirComptable}>{t('Continuer en tant que Comptabilité', 'Continue as Accounting')}</button>
    </div>
  )
}

function FactureDOrigine({ numero, total_ht, date }: NonNullable<Dossier['facture_historique']>) {
  const [visible, setVisible] = useState(false)
  if (!visible) {
    return <button type="button" className="bouton-clair mt-5 w-full" onClick={() => setVisible(true)}>{t("Révéler la facture d'origine", 'Show the original invoice')}</button>
  }
  return (
    <div className="solde mt-6 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-2 py-4">
      <p>{t("Réellement facturé à l'époque", 'Actually invoiced at the time')} <span className="block text-sm text-gris">{t(`${numero}, le ${enJour(date)}`, `${numero}, ${enJour(date)}`)}</span></p>
      <p className="chiffre ml-auto whitespace-nowrap">{enEuros(total_ht)} <span className="text-base font-normal">{t('HT', 'excl. VAT')}</span></p>
    </div>
  )
}

type PropsLigne = Props & { ligne: LigneFacture; corrigeable: boolean }

function Ligne({ ligne, dossier, corrigeable, surChangement }: PropsLigne) {
  const { estComptable } = useComptabilite()
  const [ouverte, setOuverte] = useState(false)
  const [correction, setCorrection] = useState(false)
  return (
    <li>
      <button type="button" aria-expanded={ouverte} onClick={() => setOuverte(!ouverte)} className="flex min-h-14 w-full items-center gap-2 py-3 text-left hover:bg-relais-clair aria-expanded:text-relais sm:gap-3">
        <svg aria-hidden="true" viewBox="0 0 12 12" className={'size-3 shrink-0 text-relais transition-transform ' + (ouverte ? 'rotate-90' : '')}><path d="M3 1l6 5-6 5z" fill="currentColor" /></svg>
        <span className="min-w-0 flex-1">
          <span className="block font-semibold">{ligne.libelle}</span>
          <span className="block text-sm text-gris tabular-nums">{enNombre(ligne.quantite)} × {enEuros(ligne.prix_unitaire)}</span>
        </span>
        <span className="shrink-0 text-right text-lg font-bold whitespace-nowrap">{enEuros(ligne.montant)}</span>
      </button>
      {ouverte && (
        <div className="border-l-2 border-relais bg-papier px-3 py-4 sm:px-5">
          <ReglePourquoi ligne={ligne} dossier={dossier} />
          {ligne.correction && (
            <p className="mt-3 rounded-lg bg-papier px-4 py-3">
              {t(
                `${libelle(ligne.correction.champ)} corrigé par ${ligne.correction.auteur}, le ${enDate(ligne.correction.date)} (avant : ${enNombre(ligne.correction.ancienne_valeur)}). Raison : ${ligne.correction.raison}`,
                `${libelle(ligne.correction.champ)} corrected by ${ligne.correction.auteur} on ${enDate(ligne.correction.date)} (was ${enNombre(ligne.correction.ancienne_valeur)}). Reason: ${ligne.correction.raison}`,
              )}
            </p>
          )}
          {corrigeable && !estComptable && <div className="mt-4"><ReserveComptabilite /></div>}
          {corrigeable && estComptable && !correction && <button type="button" className="bouton-clair mt-4" onClick={() => setCorrection(true)}>{t('Corriger cette ligne', 'Correct this line')}</button>}
          {corrigeable && estComptable && correction && (
            <Correction ligne={ligne} dossierId={dossier.id} surAbandon={() => setCorrection(false)} surEnregistrement={(d) => { setCorrection(false); surChangement(d) }} />
          )}
        </div>
      )}
    </li>
  )
}

function ReglePourquoi({ ligne, dossier: { machine, contrat } }: { ligne: LigneFacture; dossier: Dossier }) {
  const raisons = [
    { nom: t('Règle', 'Rule'), texte: ligne.regle.texte, source: `${ligne.regle.source} · ${ligne.regle.code}` },
    { nom: t('Machine', 'Machine'), texte: [machine?.type, machine?.marque].filter(Boolean).join(', ') || t('Non identifiée', 'Not identified'), source: machine?.source },
    { nom: t('Contrat', 'Contract'), texte: phraseContrat(contrat), source: contrat?.source },
    { nom: t('Tarif', 'Rate'), texte: t(`${enEuros(ligne.prix_unitaire)} HT l'unité`, `${enEuros(ligne.prix_unitaire)} excl. VAT per unit`), source: ligne.regle.source },
    { nom: t('Compte rendu', 'Job report'), texte: ligne.extrait_dictee ? t(`« ${ligne.extrait_dictee} »`, `“${ligne.extrait_dictee}”`) : t('Pas de mention particulière', 'Nothing specific mentioned') },
  ]
  return (
    <dl className="grid grid-cols-1 gap-x-4 gap-y-1 sm:grid-cols-[8rem_minmax(0,1fr)] sm:gap-y-2 [&_dt]:text-note [&_dt]:font-semibold">
      {raisons.map(({ nom, texte, source }) => (
        <div key={nom} className="contents">
          <dt className="text-gris">{nom}</dt>
          <dd className="mb-2 min-w-0 last:mb-0">{texte}{source && <span className="note mt-1 block">{source}</span>}</dd>
        </div>
      ))}
    </dl>
  )
}

function phraseContrat(contrat: Contrat | null): string {
  if (!contrat) return t("Aucun contrat à la date de l'intervention", 'No contract on the date of the job')
  const contratDate = `${contrat.formule}, ${enPeriode(contrat.debut, contrat.fin)}`
  return contrat.actif ? contratDate : t(`${contratDate} : pas en vigueur le jour de l'intervention`, `${contratDate}: not in force on the day of the job`)
}

const CHAMPS = ['quantite', 'prix_unitaire'] as const

type PropsCorrection = { ligne: LigneFacture; dossierId: string; surAbandon: () => void; surEnregistrement: (dossier: Dossier) => void }

function Correction({ ligne, dossierId, surAbandon, surEnregistrement }: PropsCorrection) {
  const [champ, setChamp] = useState<(typeof CHAMPS)[number]>('quantite')
  const [valeur, setValeur] = useState('')
  const [raison, setRaison] = useState('')
  const auteur = useAuteur()
  const { enCours, erreur, envoyer } = useEnvoi()
  const nombre = Number(valeur.replace(',', '.'))
  const complete = valeur.trim() !== '' && nombre >= 0 && raison.trim() !== ''
  const [portee, setPortee] = useState<Portee | null>(null)

  /** Une correction de prix peut toucher d'autres dossiers : on le dit avant d'écrire. */
  async function enregistrer() {
    const correction = { ligne_id: ligne.id, champ, valeur: nombre, raison: raison.trim(), auteur }
    const mesuree = portee ?? await api.mesurerCorrection(dossierId, correction)
    if (!portee && mesuree.nombre > 0) return setPortee(mesuree)
    surEnregistrement(await api.corriger(dossierId, correction))
  }

  return (
    <form onChange={() => setPortee(null)} onSubmit={(e) => { e.preventDefault(); envoyer(enregistrer) }} className="mt-4 space-y-4 border-t border-filet pt-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="font-semibold">
          {t('Ce qui change', 'What changes')}
          <select className="champ mt-1 font-normal" value={champ} onChange={(e) => setChamp(e.target.value as typeof champ)}>
            {CHAMPS.map((c) => <option key={c} value={c}>{libelle(c)}</option>)}
          </select>
        </label>
        <label className="font-semibold">
          {t('Nouvelle valeur', 'New value')}
          <input className="champ mt-1 font-normal" inputMode="decimal" placeholder={enNombre(ligne[champ])} value={valeur} onChange={(e) => setValeur(e.target.value)} />
        </label>
      </div>
      <label className="block font-semibold">
        {t('Raison', 'Reason')}
        <input className="champ mt-1 font-normal" placeholder={t('Elle servira au prochain dossier', 'It will be used on the next job')} value={raison} onChange={(e) => setRaison(e.target.value)} />
      </label>
      {erreur && <Alerte>{erreur}</Alerte>}
      {portee && <div role="alert"><AutresDossiers {...portee} /></div>}
      <div className="flex flex-wrap gap-3">
        <button type="submit" className="bouton-plein py-2" disabled={enCours || !complete}>{portee ? t('Confirmer pour tous ces dossiers', 'Confirm for all these jobs') : t('Enregistrer la correction', 'Save correction')}</button>
        <button type="button" className="bouton-clair" onClick={surAbandon}>{t('Annuler', 'Cancel')}</button>
      </div>
    </form>
  )
}

function AutresDossiers({ nombre, total_avant, total_apres, ecart }: Portee) {
  const autres = nombre > 1 ? t(`${enNombre(nombre)} autres dossiers`, `${enNombre(nombre)} other jobs`) : t('1 autre dossier', '1 other job')
  return (
    <Attention>
      <strong>{t(`Cette correction s'appliquera aussi à ${autres} à valider.`, `This correction will also apply to ${autres} awaiting approval.`)}</strong>
      <span className="block">{t(`Leur total passe de ${enEuros(total_avant)} à ${enEuros(total_apres)} HT, soit ${enEuros(ecart)}.`, `Their total goes from ${enEuros(total_avant)} to ${enEuros(total_apres)} excl. VAT, a change of ${enEuros(ecart)}.`)}</span>
    </Attention>
  )
}
