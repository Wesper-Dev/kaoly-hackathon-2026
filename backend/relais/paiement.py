"""Paiement de la facture validée par Stripe Checkout, en mode test seulement."""

import logging
import os
from time import monotonic as horloge

import httpx
from fastapi import APIRouter, HTTPException, Request

from relais import memoire
from relais.suivi import adresse_de_suivi

SESSIONS = "https://api.stripe.com/v1/checkout/sessions"
CLE_DE_TEST = "sk_test_"
DELAI = 15
RELECTURE_S = 5
ETATS = {"open": "en_attente", "complete": "en_attente", "expired": "expire"}

# Par session Stripe : (instant de lecture, état).
etats_relus: dict[str, tuple[float, str]] = {}

journal = logging.getLogger(__name__)
routeur = APIRouter(prefix="/api/dossiers/{dossier_id}/paiement", tags=["paiement (mode test)"])


@routeur.post("/lien")
def creer_lien(dossier_id: str, requete: Request):
    cle = exiger_cle()
    with memoire.lecture() as conn:
        facture = memoire.exiger_facture_validee(conn, dossier_id)
    if facture["total_ttc"] <= 0:
        raise memoire.Conflit("Rien à payer sur cette facture")
    precedent = relire(cle, dossier_id)
    if precedent["etat"] == "paye":
        raise memoire.Conflit("Facture déjà réglée")
    if precedent["etat"] == "en_attente":
        return precedent
    session = creer_session(cle, dossier_id, facture, precedent["session_id"], adresse_publique(requete))
    with memoire.ecriture() as conn:
        conn.execute("INSERT OR REPLACE INTO paiement (dossier_id, session_id, url, montant_ttc) VALUES (?, ?, ?, ?)",
                     (dossier_id, session["id"], session["url"], facture["total_ttc"]))
        return decrire(lire_paiement(conn, dossier_id), "en_attente")


@routeur.get("")
def lire_etat(dossier_id: str):
    return relire(exiger_cle(), dossier_id)


def cle_de_test() -> str | None:
    cle = os.environ.get("STRIPE_SECRET_KEY", "")
    return cle if cle.startswith(CLE_DE_TEST) else None


def exiger_cle() -> str:
    cle = cle_de_test()
    if cle is None:
        raise HTTPException(503, f"Paiement inactif : il faut une clé Stripe de test ({CLE_DE_TEST}…), toute autre est refusée")
    return cle


def relire(cle: str, dossier_id: str) -> dict:
    """Interroge Stripe toutes les 5 secondes au plus, puis s'en tient à ce qui est enregistré une fois payé."""
    with memoire.lecture() as conn:
        memoire.exiger_dossier(conn, dossier_id)
        paiement = lire_paiement(conn, dossier_id)
    if paiement is None:
        return decrire({"session_id": None, "url": None, "montant_ttc": None, "paye_le": None}, "aucun")
    if paiement["paye_le"]:
        return decrire(paiement, "paye")
    session_id = paiement["session_id"]
    lu_a, etat = etats_relus.get(session_id, (-RELECTURE_S, ""))
    if horloge() - lu_a < RELECTURE_S:
        return decrire(paiement, etat)
    session = appeler_stripe(cle, "GET", f"{SESSIONS}/{session_id}")
    if session["payment_status"] == "paid":
        etats_relus.pop(session_id, None)
        return enregistrer_paiement(dossier_id, session_id)
    etats_relus[session_id] = (horloge(), ETATS[session["status"]])
    return decrire(paiement, ETATS[session["status"]])


def enregistrer_paiement(dossier_id: str, session_id: str) -> dict:
    with memoire.ecriture() as conn:
        a_noter = conn.execute("SELECT 1 FROM paiement WHERE session_id = ? AND paye_le IS NULL", (session_id,)).fetchone()
        if a_noter:
            date = memoire.noter(conn, dossier_id, "paiement", "Stripe", "Paiement reçu (mode test)")
            conn.execute("UPDATE paiement SET paye_le = ? WHERE session_id = ?", (date, session_id))
            memoire.changer_etat(conn, dossier_id, "paye")
        return decrire(lire_paiement(conn, dossier_id), "paye")


def lire_paiement(conn, dossier_id: str) -> dict | None:
    return conn.execute("SELECT session_id, url, montant_ttc, paye_le FROM paiement WHERE dossier_id = ?",
                        (dossier_id,)).fetchone()


def decrire(paiement, etat: str) -> dict:
    return {"etat": etat, "mode": "test", **paiement}


def adresse_publique(requete: Request) -> str:
    """Render fournit l'adresse en HTTPS ; derrière son proxy, la requête ne la donne pas."""
    return (os.environ.get("RENDER_EXTERNAL_URL") or str(requete.base_url)).rstrip("/")


def creer_session(cle: str, dossier_id: str, facture: dict, precedente: str | None, adresse: str) -> dict:
    """Le client qui paie revient sur sa page de suivi. Deux demandes simultanées obtiennent la même session."""
    retour = adresse + adresse_de_suivi(dossier_id)
    return appeler_stripe(cle, "POST", SESSIONS, {
        "mode": "payment",
        "payment_method_types[0]": "card",
        "client_reference_id": dossier_id,
        "line_items[0][quantity]": 1,
        "line_items[0][price_data][currency]": "eur",
        "line_items[0][price_data][unit_amount]": round(facture["total_ttc"] * 100),
        "line_items[0][price_data][product_data][name]": f"Facture du dossier {dossier_id} (mode test)",
        "success_url": retour,
        "cancel_url": retour,
    }, {"Idempotency-Key": f"{dossier_id}-{precedente or facture['validee_le']}"})


def appeler_stripe(cle: str, methode: str, url: str, champs: dict | None = None, entetes: dict | None = None) -> dict:
    try:
        with httpx.Client(timeout=DELAI) as client:
            reponse = client.request(methode, url, data=champs, headers={"Authorization": f"Bearer {cle}", **(entetes or {})})
        reponse.raise_for_status()
        session = reponse.json()
    except (httpx.HTTPError, ValueError) as erreur:
        code = f"HTTP {erreur.response.status_code}, " if isinstance(erreur, httpx.HTTPStatusError) else ""
        journal.warning("Échec de Stripe : %s%s", code, type(erreur).__name__)
        raise HTTPException(502, "Stripe ne répond pas correctement : réessayer dans un instant") from None
    if session["livemode"]:
        raise HTTPException(502, "Stripe a répondu hors du mode test : paiement ignoré")
    return session
