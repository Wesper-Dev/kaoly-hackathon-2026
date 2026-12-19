"""Suivi client : une page en lecture seule, ouverte par un lien signé, sans montant ni note interne."""

import hashlib
import hmac
import os
from datetime import date

from fastapi import APIRouter

from relais import memoire

SECRET_DE_DEMONSTRATION = "relais-demonstration-secret-public"

ETATS = {
    "planifie": "Passage planifié",
    "en_cours": "Intervention en cours",
    "en_attente_piece": "En attente d'une pièce",
    "facture_a_valider": "Intervention terminée",
    "facture_validee": "Facture vérifiée",
    "facture": "Dossier terminé",
    "clos": "Dossier terminé",
    "paye": "Facture réglée",
}
PROCHAINES_ETAPES = {
    "en_cours": "Le technicien termine son intervention",
    "en_attente_piece": "Nouveau passage du technicien dès réception de la pièce",
    "facture_a_valider": "Votre facture est en préparation",
    "facture_validee": "Votre facture est vérifiée : la comptabilité doit l'émettre",
}
RIEN_A_REGLER = "Intervention vérifiée, rien à régler"
# Les événements absents de cette liste (ressaisie, correction) restent internes.
ETAPES = {
    "demande": "Demande reçue",
    "intervention": "Passage du technicien",
    "facture": "Facture émise",
    "compte_rendu": "Compte rendu du technicien enregistré",
    "devis": "Demande de devis transmise",
    "prise_en_charge": "Demande de devis prise en charge",
    "validation": "Facture vérifiée",
    "paiement": "Paiement reçu",
}
PASSAGES_SANS_INTERVENTION = {
    "annulee": "Passage annulé",
    "client_absent": "Passage du technicien, sans rencontre sur place",
}
PASSAGE_A_VENIR = ("planifie", "en_cours", "en_attente_piece")

routeur = APIRouter(prefix="/api", tags=["suivi client"])


@routeur.post("/dossiers/{dossier_id}/suivi/lien")
def creer_lien(dossier_id: str):
    with memoire.lecture() as conn:
        memoire.exiger_dossier(conn, dossier_id)
    return {"adresse": adresse_de_suivi(dossier_id), "secret_de_demonstration": secret_de_demonstration()}


@routeur.get("/suivi/{jeton}")
def suivre(jeton: str):
    dossier_id = dossier_du_jeton(jeton)
    with memoire.lecture() as conn:
        statut = conn.execute("SELECT statut FROM intervention WHERE id = ?", (dossier_id,)).fetchone()["statut"]
        return vue_client(memoire.lire_dossier(conn, dossier_id), statut)


def secret_de_demonstration() -> bool:
    return not os.environ.get("RELAIS_SECRET")


def adresse_de_suivi(dossier_id: str) -> str:
    return f"/suivi/{dossier_id}-{signer(dossier_id)}"


def signer(dossier_id: str) -> str:
    secret = os.environ.get("RELAIS_SECRET") or SECRET_DE_DEMONSTRATION
    return hmac.new(secret.encode(), f"suivi:{dossier_id}".encode(), hashlib.sha256).hexdigest()[:32]


def dossier_du_jeton(jeton: str) -> str:
    dossier_id, _, signature = jeton.rpartition("-")
    if not hmac.compare_digest(signature.encode(), signer(dossier_id).encode()):
        raise memoire.Introuvable("Lien de suivi inconnu")
    return dossier_id


def vue_client(dossier: dict, statut: str) -> dict:
    return {
        "dossier": dossier["id"],
        "client": dossier["client"]["nom"],
        "machine": dossier["machine"]["type"],
        "etat": RIEN_A_REGLER if dossier["etat"] == "facture_validee" and rien_a_regler(dossier) else ETATS[dossier["etat"]],
        "derniere_etape": derniere_etape(dossier, statut),
        "prochaine_etape": prochaine_etape(dossier),
        "responsable": dossier["responsable"]["nom"],
        "devis": suivi_du_devis(dossier["demande_devis"]),
        "maj": dossier["maj"],
    }


def rien_a_regler(dossier: dict) -> bool:
    return dossier["facture_preparee"]["total_ht"] == 0


def derniere_etape(dossier: dict, statut: str) -> dict | None:
    a_venir = {"intervention"} if dossier["etat"] in PASSAGE_A_VENIR else set()
    faites = [e for e in dossier["evenements"] if e["type"] in ETAPES.keys() - a_venir]
    if not faites:
        return None
    libelles = ETAPES | {"intervention": PASSAGES_SANS_INTERVENTION.get(statut, ETAPES["intervention"])}
    if rien_a_regler(dossier):
        libelles["validation"] = "Intervention vérifiée"
    return {"libelle": libelles[faites[-1]["type"]], "date": faites[-1]["date"]}


def prochaine_etape(dossier: dict) -> str | None:
    if dossier["etat"] == "planifie":
        debut, fin = dossier["planning"]["creneau"].split("-")
        return f"Passage du technicien prévu le {date.fromisoformat(dossier['date']):%d/%m/%Y}, entre {debut} et {fin}"
    if dossier["etat"] == "facture_a_valider" and dossier["ticket"] and dossier["ticket"]["pieces_a_commander"]:
        return "Commande de la pièce, puis nouveau passage du technicien"
    if dossier["etat"] in ("facture_a_valider", "facture_validee") and rien_a_regler(dossier):
        return "Vérification de l'intervention" if dossier["etat"] == "facture_a_valider" else None
    return PROCHAINES_ETAPES.get(dossier["etat"])


def suivi_du_devis(devis: dict | None) -> str | None:
    if devis is None:
        return None
    return f"Demande suivie par {devis['pris_par']}" if devis["pris_par"] else "Demande transmise au service devis"
