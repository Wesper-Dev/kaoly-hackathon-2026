"""Recalcule les chiffres de docs/CONTRAT.md et docs/ESSAI-30-JOURS.md absents de db/MESURES.md.

uv run --project backend python db/verifier_business.py
"""

import sqlite3
from statistics import median_low

from hypothese_annuelle import PART_ENCAISSEE, bons_de_l_annee, prudent, sans_controles, sans_quantite_supposee, totaliser
from mesurer import MOIS_CLOS
from relais.modele import BASE_DE_DEPART, ouvrir

FORMULES = {"Essential": 299, "Premium": 490}  # € HT par agence et par mois, docs/CONTRAT.md, § 3
LICENCES_LYON, PRIX_LICENCE = 18, 39  # data/documents/deploiement_app_terrain_2025-10.md
NOMS = {"idf": "Paris", "lyon": "Lyon"}


def delai_de_facturation(conn: sqlite3.Connection, agence: str) -> int:
    """Médiane en jours entre le passage et la facture, sur les seules factures émises et rattachées à un bon."""
    return median_low(int(ligne["jours"]) for ligne in conn.execute(
        """SELECT julianday(f.date_facture) - julianday(substr(i.date_intervention, 1, 10)) AS jours
           FROM facture f JOIN intervention i ON i.id = f.intervention_id
           WHERE i.agence = ? AND substr(i.date_intervention, 1, 7) BETWEEN ? AND ?""",
        (agence, MOIS_CLOS[0], MOIS_CLOS[-1])))


def seuil(totaux: dict[str, float], abonnement: float) -> float:
    """Part des sommes dues à encaisser pour rendre tous les trop-perçus et payer l'abonnement."""
    return (abonnement - totaux["a_tort"]) / (totaux["bons"] + totaux["pieces"])


def main() -> None:
    conn = ouvrir(str(BASE_DE_DEPART))
    par_agence = {agence: sans_controles(bons) for agence, bons in bons_de_l_annee(conn).items()}
    for formule, prix in FORMULES.items():
        print(f"{formule} : {12 * prix} € par agence et par an, {24 * prix} € pour deux.")
    print(f"Une agence en Essential, l'autre en Premium : {12 * sum(FORMULES.values())} € par an.")
    annuel = 12 * FORMULES["Premium"]
    print(f"Application de Paris étendue à Lyon : {LICENCES_LYON * PRIX_LICENCE} € par mois.")
    for agence in NOMS:
        print(f"Délai médian du passage à la facture, {NOMS[agence]} : {delai_de_facturation(conn, agence)} jours.")
    print(f"Formule Premium. Contrôles d'étanchéité exclus, {PART_ENCAISSEE:.0%} des sommes dues encaissées, tous les trop-perçus rendus :")
    groupes = {NOMS[agence]: (bons, annuel) for agence, bons in par_agence.items()}
    groupes["Les deux"] = (par_agence["idf"] + par_agence["lyon"], 2 * annuel)
    for nom, (bons, abonnement) in groupes.items():
        totaux = totaliser(bons, avec_doutes=True)
        for cas, retenus in (("sans quantité supposée", sans_quantite_supposee(totaux)), ("une unité par pièce", totaux)):
            print(f"- {nom}, {cas} : {prudent(retenus):.0f} € avant abonnement, {prudent(retenus) - abonnement:.0f} € après ; "
                  f"seuil d'encaissement {seuil(retenus, abonnement):.1%}.")


if __name__ == "__main__":
    main()
