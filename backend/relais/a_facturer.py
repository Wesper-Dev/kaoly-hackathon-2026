"""Deux files pour la comptabilité : bons à facturer avant la limite, factures à corriger avant de relancer.

Rien n'y est perdu ni prouvé : un bon « sans facture rattachée » reste à vérifier. « Aujourd'hui » est la date de l'export.
"""

from datetime import date, timedelta
from functools import lru_cache
from typing import Literal

from fastapi import APIRouter

from relais import memoire
from relais.modele import BASE_DE_DEPART, charger_dossier, ouvrir
from relais.passage import lire_passage
from relais.preuve import AGENCES, DELAI_DE_CLOTURE, _facture_concurrente, douze_derniers_mois, rejouer_bons
from relais.regles.tarif import arrondir

URGENCE_JOURS = 7
FACTURE_POSSIBLE = "Une facture sans référence, même client et même montant, est peut-être celle de ce bon."

Agence = Literal["lyon", "idf", ""]

routeur = APIRouter(prefix="/api/a-facturer", tags=["à facturer"])


@routeur.get("")
def lister_a_facturer(agence: Agence = ""):
    with memoire.lecture() as conn:
        aujourdhui = date.fromisoformat(conn.execute("SELECT valeur FROM meta WHERE cle = 'date_export'").fetchone()["valeur"])
        dossiers = [_decrire(conn, ligne["id"], aujourdhui) for ligne in _sans_facture(conn, agence, aujourdhui)]
    return {
        "agence": agence, "aujourdhui": aujourdhui.isoformat(), "delai_jours": DELAI_DE_CLOTURE.days,
        "urgence_jours": URGENCE_JOURS, "total": _totaliser(dossiers, "montant"),
        "urgent": _totaliser([d for d in dossiers if d["jours_restants"] <= URGENCE_JOURS], "montant"),
        "a_confirmer": _totaliser([d for d in dossiers if d["points"]], "montant"), "dossiers": dossiers,
    }


@routeur.get("/trop-factures")
def lister_trop_factures(agence: Agence = ""):
    """Clients sous contrat facturés comme hors contrat, facture non réglée à la date de l'export."""
    with memoire.lecture() as conn:
        ouverts = {ligne["id"] for ligne in conn.execute("SELECT id FROM intervention WHERE etat = 'facture_a_valider'")}
    dossiers = [bon for bon in mesurer_trop_factures() if bon["id"] in ouverts and agence in (bon["agence"], "")]
    return {"agence": agence, "total": _totaliser(dossiers, "ecart"), "dossiers": dossiers}


def _sans_facture(conn, agence: str, aujourdhui: date) -> list:
    return conn.execute(
        """SELECT i.id FROM intervention i
           WHERE i.etat = 'facture_a_valider' AND i.date_intervention >= ? AND ? IN (i.agence, '')
             AND NOT EXISTS (SELECT 1 FROM facture f WHERE f.intervention_id = i.id)
           ORDER BY i.date_intervention, i.id""", ((aujourdhui - DELAI_DE_CLOTURE).isoformat(), agence)).fetchall()


def _decrire(conn, dossier_id: str, aujourdhui: date) -> dict:
    dossier = charger_dossier(conn, dossier_id)
    facture = memoire.calculer(conn, dossier_id)
    echeance = date.fromisoformat(dossier["date"][:10]) + DELAI_DE_CLOTURE
    points = [doute["texte"] for doute in facture["a_verifier"]]
    if _facture_concurrente(conn, lire_passage(conn, dossier_id), facture["total_ht"]):
        points.append(FACTURE_POSSIBLE)
    return {cle: dossier[cle] for cle in ("id", "agence", "client", "type", "date", "responsable")} | {
        "echeance": echeance.isoformat(), "jours_restants": (echeance - aujourdhui) // timedelta(days=1),
        "montant": facture["total_ht"], "points": points}


@lru_cache(maxsize=1)
def mesurer_trop_factures() -> list[dict]:
    """Lu dans la base de départ, qui ne change jamais. Le plus grand écart d'abord."""
    conn = ouvrir(str(BASE_DE_DEPART))
    impayees = {ligne["numero"] for ligne in conn.execute("SELECT numero FROM facture WHERE date_reglement IS NULL")}
    bons = [bon | {"agence": agence} for agence in AGENCES for mois in douze_derniers_mois(conn)
            for bon in rejouer_bons(conn, agence, mois) if bon["classement"] == "a_tort" and bon["facture"] in impayees]
    conn.close()
    champs = ("id", "agence", "client", "date", "facture", "date_facture", "montant_facture", "montant_du", "ecart")
    return [{cle: bon[cle] for cle in champs} for bon in sorted(bons, key=lambda bon: (-bon["ecart"], bon["id"]))]


def _totaliser(dossiers: list[dict], champ: str) -> dict:
    return {"nombre": len(dossiers), "montant": arrondir(sum(dossier[champ] for dossier in dossiers))}
