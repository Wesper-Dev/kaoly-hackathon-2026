# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Recompte les six indicateurs par un autre chemin et signale tout désaccord : uv run db/verifier_indicateurs.py"""

import sys
from datetime import date
from statistics import median

from build_db import BASE
from hypothese_annuelle import montant
from relais.indicateurs import CALCULS, PRESENTATIONS, mesurer_historique
from relais.modele import ouvrir
from relais.preuve import AGENCES, DELAI_DE_CLOTURE, douze_derniers_mois, rejouer_mois

NOMS = {"idf": "Paris", "lyon": "Lyon", "": "Les deux"}
SANS_HISTORIQUE = "non mesurable"


def recompter(conn, agence: str) -> dict[str, tuple]:
    """Depuis la page de preuve et des requêtes directes, sans passer par relais.indicateurs."""
    annee = douze_derniers_mois(conn)
    pages = [rejouer_mois(conn, agence, mois) for mois in annee]
    export = date.fromisoformat(conn.execute("SELECT valeur FROM meta WHERE cle = 'date_export'").fetchone()[0])
    limite = (export - DELAI_DE_CLOTURE).isoformat()
    bons = [bon for page in pages for bon in page["bons"] if bon["date"] < limite and bon["calculable"]]
    dus = [bon for bon in bons if bon["montant_du"] > 0]
    oublies = [bon for bon in dus if bon["classement"] == "oublie" and not bon["facture"]]
    factures = [bon for bon in dus if bon["facture"]]
    justesse = [page["justesse_avec_pieces_retrouvees"]["ensemble"] for page in pages]
    delais = [ligne[0] for ligne in conn.execute(
        """SELECT CAST(julianday(f.date_facture) - julianday(i.date_intervention) AS INTEGER)
           FROM facture f JOIN intervention i ON i.id = f.intervention_id
           WHERE i.agence = ? AND f.rapprochement = 'reference' AND i.statut IN ('terminee', 'client_absent')
             AND i.date_intervention >= ? AND i.date_intervention < ?""", (agence, annee[0], limite))]
    return {
        "capture": (len(factures), len(factures) + len(oublies)),
        "justesse": (sum(x["nombre"] for x in justesse), sum(x["sur"] for x in justesse)),
        "capture_pieces": recompter_pieces(conn, [bon for bon in dus if bon["classement"] != "a_revoir"]),
        "delai_facture": (sum(delai <= 0 for delai in delais), len(delais), median(delais)),
        "fuite": (sum(page["oublie"] for page in pages), sum(len(page["bons"]) for page in pages),
                  round(sum(page["euros"]["oublie"] for page in pages), 2)),
    }


def recompter_pieces(conn, bons: list[dict]) -> tuple[int, int]:
    """Pièces lues dans la table des poses, hors contrats qui les incluent et hors absences du client."""
    posees = {}
    for ligne in conn.execute(
            """SELECT p.intervention_id, p.provenance, coalesce(f.pieces, 0) AS incluses FROM piece_posee p
               JOIN intervention i ON i.id = p.intervention_id LEFT JOIN contrat c ON c.id = i.contrat_id
               LEFT JOIN formule_contrat f ON f.formule = c.formule
               WHERE i.statut = 'terminee' AND i.type IN ('depannage', 'revisite')"""):
        posees.setdefault(ligne["intervention_id"], []).append(ligne)
    facturees = total = 0
    for bon in bons:
        dues = [x for x in posees.get(bon["id"], ()) if not (bon["sous_contrat"] and x["incluses"])]
        total += len(dues)
        if bon["facture"]:
            facturees += sum(bon["classement"] == "juste" or x["provenance"] == "saisie" for x in dues)
    return facturees, total


def desaccords(conn) -> list[str]:
    mesures, ecarts = mesurer_historique(), []
    for agence in AGENCES:
        for cle, attendu in recompter(conn, agence).items():
            mesure = mesures[cle][agence]["annee"]
            trouve = (mesure["numerateur"], mesure["denominateur"], mesure["valeur"])[:len(attendu)]
            if trouve != attendu:
                ecarts.append(f"{NOMS[agence]}, {cle} : indicateur {trouve}, recompte {attendu}")
        for point in mesures["recurrence"]["agences"][agence]["serie"]:
            page = rejouer_mois(conn, agence, point["mois"])
            attendu = round(page["au_contrat"]["montant"] - page["euros"]["oublie_quantite_supposee"], 2)
            if point["montant"] != attendu:
                ecarts.append(f"{NOMS[agence]}, récurrence {point['mois']} : {point['montant']}, recompte {attendu}")
    return ecarts


def afficher(cle: str, mesure: dict) -> str:
    if mesure["valeur"] is None:
        return SANS_HISTORIQUE
    if cle == "fuite":
        return (f"{montant(mesure['valeur'])} dont {montant(mesure['quantite_supposee'])} à quantité supposée, "
                f"{mesure['numerateur']} bons")
    if cle == "delai_facture":
        return f"{mesure['valeur']:.0f} jours ({mesure['numerateur']} le jour même sur {mesure['denominateur']})"
    return f"{100 * mesure['valeur']:.1f} % ({mesure['numerateur']} sur {mesure['denominateur']})".replace(".", ",")


def section_indicateurs(conn) -> list[str]:
    mesures, annee = mesurer_historique(), douze_derniers_mois(conn)
    lignes = [f"| {presentation['libelle']} | " + " | ".join(
        afficher(cle, mesures[cle][agence]["annee"]) if cle in CALCULS else SANS_HISTORIQUE for agence in NOMS)
        + f" | {presentation['cible']['texte']} |" for cle, presentation in PRESENTATIONS.items()]
    return [f"## Indicateurs du dirigeant, {annee[0]} à {annee[-1]}", "",
            "Mêmes bons et mêmes verdicts que la page de preuve, recomptés par `uv run db/verifier_indicateurs.py`.", "",
            "| Indicateur | " + " | ".join(NOMS.values()) + " | Cible proposée |", "|---|---|---|---|---|", *lignes, "",
            *[f"- {p['libelle']} : {p['definition'][0].lower()}{p['definition'][1:]}" for p in PRESENTATIONS.values()],
            "- Les passages de moins de six semaines ne comptent ni dans les captures ni dans le délai. Octobre est donc",
            "  incomplet et novembre n'est pas mesurable pour ces trois indicateurs.",
            "- Prise des devis : aucun export ne la date. Elle ne se mesure que sur les demandes passées par Relais.",
            "- La fuite laisse de côté les bons à revoir, comme la page de preuve. L'hypothèse annuelle, plus bas, les reprend :",
            "  son total est donc plus élevé.", "", *_recurrence(mesures["recurrence"])]


def _recurrence(recurrence: dict) -> list[str]:
    paris, lyon = (recurrence["agences"][agence] for agence in AGENCES)
    return [
        "### Est-ce que ça se reproduit ?", "",
        f"{recurrence['definition']} L'export de Paris commence en décembre 2025 : {len(paris['serie'])} mois clos, pas douze.",
        "", "| Mois | Paris, bons | Paris, euros HT | Lyon, bons | Lyon, euros HT |", "|---|---:|---:|---:|---:|",
        *[f"| {a['mois']} | {a['nombre']} | {montant(a['montant'])} | {b['nombre']} | {montant(b['montant'])} |"
          for a, b in zip(paris["serie"], lyon["serie"], strict=True)],
        f"| **Total** | {paris['nombre']} | {montant(paris['montant'])} | {lyon['nombre']} | {montant(lyon['montant'])} |", ""]


if __name__ == "__main__":
    base = ouvrir(str(BASE))
    print("\n".join(section_indicateurs(base)))
    trouves = desaccords(base)
    print("\n".join(trouves) or "Recompte : aucun désaccord.")
    sys.exit(bool(trouves))
