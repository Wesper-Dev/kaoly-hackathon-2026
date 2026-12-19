"""Recalcule les chiffres du README absents de db/MESURES.md : uv run --project backend python db/verifier_readme.py"""

import sqlite3
from collections import Counter

from mesurer import MOIS_CLOS, pourcentage
from relais.modele import BASE_DE_DEPART, ouvrir
from relais.passage import lire_passage
from relais.preuve import _hors_contrat, proches, rejouer_bons
from relais.regles.facture import MOTIFS_SANS_FACTURE, etablir_facture

MOIS_DE_PREUVE = "2026-04"


def rejouer(conn) -> list[dict]:
    return [bon for mois in MOIS_CLOS for bon in rejouer_bons(conn, "lyon", mois)]


def sans_facture(bons: list[dict]) -> int:
    return sum(bon["classement"] == "oublie" and bon["facture"] is None for bon in bons)


def masquer_les_rapprochements() -> sqlite3.Connection:
    """Copie en mémoire où les factures sans référence de bon ne sont plus rattachées à un bon."""
    origine, copie = ouvrir(str(BASE_DE_DEPART)), sqlite3.connect(":memory:")
    origine.backup(copie)
    copie.row_factory = sqlite3.Row
    copie.execute("UPDATE facture SET intervention_id = NULL WHERE rapprochement = 'client_date_montant'")
    return copie


def main() -> None:
    conn = ouvrir(str(BASE_DE_DEPART))
    bons = rejouer(conn)
    print(f"Lyon, {MOIS_CLOS[0]} à {MOIS_CLOS[-1]}")
    print(f"- Bons signalés sans facture : {sans_facture(rejouer(masquer_les_rapprochements()))} avant rapprochement, "
          f"{sans_facture(bons)} après.")

    concernes = [bon for bon in bons if bon["type"] not in MOTIFS_SANS_FACTURE]
    calculables = [bon for bon in concernes if bon["calculable"]]
    print(f"- Bons calculables : {pourcentage(len(calculables), len(concernes))}.")
    sans_alerte = [bon for bon in calculables if not etablir_facture(lire_passage(conn, bon["id"]))["a_verifier"]]
    print(f"- Bons calculables sans aucune alerte, quantité supposée comprise : {pourcentage(len(sans_alerte), len(concernes))}.")

    desaccords = [bon for bon in calculables if bon["sous_contrat"] and bon["rapprochement"] == "reference"
                  and not proches(bon["montant_facture"], bon["montant_du_saisi"])]
    tarif_hors_contrat = [bon for bon in desaccords
                          if proches(bon["montant_facture"], _hors_contrat(lire_passage(conn, bon["id"])))]
    print(f"- Désaccords sous contrat facturés au tarif hors contrat, à 1 € près : "
          f"{pourcentage(len(tarif_hors_contrat), len(desaccords))}.")

    statuts = Counter(ligne["statut"] for ligne in conn.execute(
        "SELECT statut FROM intervention WHERE agence = 'lyon' AND date_intervention LIKE ? || '-%'", (MOIS_DE_PREUVE,)))
    print(f"Lyon, {MOIS_DE_PREUVE} : {statuts['terminee']} interventions terminées, {statuts['client_absent']} clients absents.")


if __name__ == "__main__":
    main()
