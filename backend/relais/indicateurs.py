"""Six indicateurs pour le dirigeant, comptés sur les bons et les verdicts de la page de preuve.

L'historique ne dépend que de la base de départ : il est calculé à sa construction, puis lu. Seul le délai de prise des
devis vient des saisies faites dans Relais.
"""

from datetime import date, datetime
from functools import lru_cache
from statistics import median

from relais.memoire import Invalide
from relais.preuve import AGENCES, TYPE_HORS_CONTRAT, douze_derniers_mois, lire_precalcul, proches, rejouer_bons
from relais.regles.tarif import arrondir

ANNEE = "annee"
CIBLE_TAUX = {"valeur": 0.98, "texte": "98 % ou plus"}
CIBLE_DELAI = {"valeur": 0, "texte": "le jour même"}


def lire_indicateurs(conn, agence: str, periode: str) -> dict:
    """`agence` vide : les deux ensemble. `periode` : `annee` ou l'un des douze derniers mois."""
    annee = douze_derniers_mois(conn)
    if periode != ANNEE and periode not in annee:
        raise Invalide(f"Mois hors de la période mesurée : {annee[0]} à {annee[-1]}")
    historique = mesurer_historique()
    mesures = {cle: historique[cle][agence] for cle in CALCULS}
    mesures["delai_devis"] = _mesurer_devis(conn, agence, annee)
    indicateurs = [{"cle": cle, **presentation, **mesures[cle][periode], "serie": _serie(mesures[cle], annee)}
                   for cle, presentation in PRESENTATIONS.items()]
    return {"agence": agence, "periode": periode, "debut": annee[0] if periode == ANNEE else periode,
            "fin": annee[-1] if periode == ANNEE else periode, "indicateurs": indicateurs,
            "recurrence": historique["recurrence"]}


def _serie(mesures: dict[str, dict], annee: list[str]) -> list[dict]:
    return [{"mois": mois} | {cle: valeur for cle, valeur in mesures[mois].items() if cle != "precision"} for mois in annee]


@lru_cache(maxsize=1)
def mesurer_historique() -> dict[str, dict]:
    return lire_precalcul("indicateurs")


def calculer_historique(conn) -> dict[str, dict]:
    """Indicateur, puis agence, puis période ; et la récurrence des écarts. `partiel` : des passages ont moins de six semaines."""
    annee = douze_derniers_mois(conn)
    bons = {(agence, mois): rejouer_bons(conn, agence, mois) for agence in AGENCES for mois in annee}
    periodes = {mois: [mois] for mois in annee} | {ANNEE: annee}
    mesures = {cle: {choix: {} for choix in (*AGENCES, "")} for cle in CALCULS}
    for choix in (*AGENCES, ""):
        for periode, retenus in periodes.items():
            concernes = [bon for agence in AGENCES if choix in (agence, "") for mois in retenus for bon in bons[agence, mois]]
            partiel = not all(bon["clos"] for bon in concernes)
            for cle, calcul in CALCULS.items():
                mesures[cle][choix][periode] = calcul(concernes) | {"partiel": partiel}
    return mesures | {"recurrence": _mesurer_recurrence(bons, annee)}


def _mesurer_recurrence(bons: dict[tuple[str, str], list[dict]], annee: list[str]) -> dict:
    """Seuls les mois entièrement clos pour les deux agences se comparent entre eux."""
    clos = [mois for mois in annee if all(bon["clos"] for agence in AGENCES for bon in bons[agence, mois])]
    series = {agence: [{"mois": mois} | _compter_ecarts(bons[agence, mois]) for mois in clos] for agence in AGENCES}
    return {
        "definition": "Écarts potentiels de chaque mois clos, dans le périmètre de l'offre, sans quantité supposée.",
        "debut": clos[0], "fin": clos[-1],
        "agences": {agence: {"nombre": sum(point["nombre"] for point in serie),
                             "montant": arrondir(sum(point["montant"] for point in serie)), "serie": serie}
                    for agence, serie in series.items()},
    }


def _compter_ecarts(bons: list[dict]) -> dict:
    sommes = [bon["ecart"] - bon["part_supposee"] for bon in bons
              if bon["classement"] == "oublie" and bon["type"] != TYPE_HORS_CONTRAT]
    return {"nombre": sum(arrondir(somme) > 0 for somme in sommes), "montant": arrondir(sum(sommes))}


def _mesure(valeur: float | None, numerateur: int, denominateur: int, precision: str | None = None) -> dict:
    return {"etat": "non mesurable" if valeur is None else "mesuré", "valeur": valeur, "numerateur": numerateur,
            "denominateur": denominateur, "precision": precision}


def _taux(numerateur: int, denominateur: int, precision: str) -> dict:
    valeur = round(numerateur / denominateur, 4) if denominateur else None
    return _mesure(valeur, numerateur, denominateur, precision)


def mesurer_capture(bons: list[dict]) -> dict:
    """Un bon dont le montant est douteux, ou dont la facture est incertaine, n'est compté ni d'un côté ni de l'autre."""
    factures = [bon for bon in bons if _est_facturable(bon) and bon["facture"]]
    oublies = [bon for bon in bons if _est_facturable(bon) and bon["classement"] == "oublie" and not bon["facture"]]
    return _taux(len(factures), len(factures) + len(oublies),
                 "Passages de moins de six semaines et bons à revoir laissés de côté.")


def _est_facturable(bon: dict) -> bool:
    return bon["clos"] and bon["calculable"] and bon["montant_du"] > 0


def mesurer_justesse(bons: list[dict]) -> dict:
    compares = [bon for bon in bons if bon["calculable"] and bon["rapprochement"] == "reference"]
    justes, justes_sans_texte = (sum(proches(bon["montant_facture"], bon[calcul]) for bon in compares)
                                 for calcul in ("montant_du", "montant_du_saisi"))
    return _taux(justes, len(compares), "Factures qui citent leur bon, à 1 € près. Sans les pièces seulement écrites dans "
                                        f"le texte du bon : {justes_sans_texte} sur {len(compares)}.")


def mesurer_pieces(bons: list[dict]) -> dict:
    """L'export ne détaille pas les factures : c'est le total qui dit si la pièce y est."""
    lisibles = [bon for bon in bons if _est_facturable(bon) and bon["classement"] != "a_revoir"]
    return _taux(sum(map(_pieces_facturees, lisibles)), sum(bon["pieces_dues"] for bon in lisibles),
                 "Déduit du total de la facture, dont l'export ne donne pas les lignes. Une pièce incluse au contrat ne "
                 "compte pas.")


def _pieces_facturees(bon: dict) -> int:
    if not bon["facture"]:
        return 0
    return bon["pieces_dues"] if bon["classement"] == "juste" else bon["pieces_dues_saisies"]


def mesurer_delai_facture(bons: list[dict]) -> dict:
    delais = [(date.fromisoformat(bon["date_facture"]) - date.fromisoformat(bon["date"])).days
              for bon in bons if bon["clos"] and bon["rapprochement"] == "reference"]
    return _mesure(float(median(delais)) if delais else None, sum(delai <= 0 for delai in delais), len(delais),
                   "Factures qui citent leur bon, passages de plus de six semaines.")


def mesurer_fuite(bons: list[dict]) -> dict:
    retenus = [bon for bon in bons if bon["classement"] != "exclus"]
    ecarts, a_tort = ([bon for bon in retenus if bon["classement"] == classe] for classe in ("oublie", "a_tort"))
    trop_percu = arrondir(sum(bon["ecart"] for bon in a_tort))
    euros = arrondir(sum(bon["ecart"] for bon in ecarts)) if retenus else None
    precision = ("Écarts à vérifier, pas des sommes récupérables. Trop facturé, non déduit : "
                 f"{f'{trop_percu:.2f}'.replace('.', ',')} € HT sur {len(a_tort)} bons.")
    return _mesure(euros, len(ecarts), len(retenus), precision) | {
        "quantite_supposee": arrondir(sum(bon["part_supposee"] for bon in ecarts))}


CALCULS = {"capture": mesurer_capture, "justesse": mesurer_justesse, "capture_pieces": mesurer_pieces,
           "delai_facture": mesurer_delai_facture, "fuite": mesurer_fuite}
PRESENTATIONS = {
    "capture": {
        "libelle": "Interventions avec facture", "unite": "taux", "cible": CIBLE_TAUX,
        "definition": "Part des passages facturables qui ont une facture."},
    "justesse": {
        "libelle": "Justesse des factures", "unite": "taux", "cible": CIBLE_TAUX,
        "definition": "Part des factures égales au calcul des règles, pièces écrites sur le bon comprises."},
    "capture_pieces": {
        "libelle": "Pièces posées et facturées", "unite": "taux", "cible": CIBLE_TAUX,
        "definition": "Part des pièces posées et facturables que la facture du passage compte."},
    "delai_facture": {
        "libelle": "Délai de facturation", "unite": "jours", "cible": CIBLE_DELAI,
        "definition": "Délai médian entre le passage et sa facture. Compté : les factures du jour même, sur le total."},
    "delai_devis": {
        "libelle": "Prise des demandes de devis", "unite": "heures", "cible": CIBLE_DELAI,
        "definition": "Délai médian avant qu'une personne prenne la demande. Compté : les prises du jour même, sur le total."},
    "fuite": {
        "libelle": "Écarts potentiels à vérifier (HT)", "unite": "euros", "cible": {"valeur": None, "texte": "suivie chaque mois, à réduire"},
        "definition": "Somme HT des écarts potentiels : passages sans facture et pièces absentes du total. Compté : les "
                      "bons en écart, sur les bons classés."},
}


def _mesurer_devis(conn, agence: str, annee: list[str]) -> dict[str, dict]:
    """Aucun export ne date la prise d'une demande : seules les saisies de Relais se mesurent, sans lien avec un mois."""
    demandes = conn.execute(
        """SELECT d.transmise_le, d.pris_le FROM demande_devis d JOIN intervention i ON i.id = d.dossier_id
           WHERE ? IN (i.agence, '')""", (agence,)).fetchall()
    prises = [tuple(map(datetime.fromisoformat, demande)) for demande in demandes if demande["pris_le"]]
    heures = [(prise - transmise).total_seconds() / 3600 for transmise, prise in prises]
    precision = ("Sur l'historique : non mesurable, aucun export ne date la prise d'une demande. Mesuré sur les saisies "
                 f"de Relais : {len(prises)} prises, {len(demandes) - len(prises)} en attente.")
    vide = _mesure(None, 0, 0, precision) | {"partiel": False}
    saisies = _mesure(round(median(heures), 2) if heures else None,
                      sum(transmise.date() == prise.date() for transmise, prise in prises), len(prises), precision)
    return {mois: vide for mois in annee} | {ANNEE: saisies | {"partiel": False}}
