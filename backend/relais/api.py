"""Routes HTTP de Relais : chacune valide l'entrée, appelle le métier et renvoie du JSON.

Aucune authentification : le règlement du hackathon interdit tout mur de connexion. Les écritures ne touchent
qu'une copie de travail ; elles sont signées, bornées et limitées en nombre par adresse.
"""

import hmac
import os
import sqlite3
import time
from collections import deque
from contextlib import asynccontextmanager
from functools import cache
from pathlib import Path
from threading import Thread
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field, StringConstraints, model_validator

from relais import a_facturer, facture_electronique, ia, memoire, paiement, suivi
from relais.export_preuve import exporter_mois
from relais.garanties import routeur as routeur_garanties
from relais.indicateurs import lire_indicateurs, mesurer_historique
from relais.modele import charger_dossier, chercher_dossiers
from relais.photo import routeur as routeur_photo
from relais.preuve import rejouer_mois
from relais.simulation import routeur as routeur_simulation

INTERFACE = Path(__file__).parents[2] / "frontend" / "dist"
ECRITURES_PAR_MINUTE = int(os.environ.get("RELAIS_ECRITURES_PAR_MINUTE", "60"))
MONTANT_MAX = 100_000

ecritures_recentes: deque[tuple[float, tuple[str, bool]]] = deque()

Nom = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Agence = Literal["lyon", "idf"]
Mois = Annotated[str, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]
Phrase = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=ia.TEXTE_MAX)]


class Dictee(BaseModel):
    texte: Phrase
    intervention_id: str


class Confirmation(BaseModel):
    ticket: ia.Ticket
    auteur: Nom


class Signature(BaseModel):
    auteur: Nom


class Validation(Signature):
    points_regles: list[Nom] = Field(default=[], max_length=20)
    empreinte: Nom


class DemandeCorrection(Signature):
    ligne_id: int
    champ: Literal["quantite", "prix_unitaire"]
    valeur: float = Field(ge=0, le=MONTANT_MAX, allow_inf_nan=False)
    raison: Phrase

    @model_validator(mode="after")
    def borner_quantite(self):
        if self.champ == "quantite" and self.valeur > ia.QUANTITE_MAX:
            raise ValueError("quantité trop grande")
        return self


@asynccontextmanager
async def demarrage(_):
    memoire.preparer_travail()
    ecritures_recentes.clear()
    preparer_historique()
    yield


@cache
def preparer_historique() -> None:
    """L'historique demande quelques secondes : calculé une fois par processus, sans retarder le démarrage."""
    calculs = (a_facturer.mesurer_trop_factures, mesurer_historique)
    Thread(target=lambda: [calculer() for calculer in calculs], daemon=True).start()


def limiter_ecritures(requete: Request) -> None:
    """Écritures, et lectures du paiement qui interrogent Stripe ; chacune a son compteur.

    Adresse : dernier élément de X-Forwarded-For, ajouté par l'hébergeur ; les précédents viennent du client.
    """
    lecture_paiement = requete.method == "GET" and requete.url.path.endswith("/paiement")
    if requete.method != "POST" and not lecture_paiement:
        return
    transmises = requete.headers.getlist("x-forwarded-for")
    adresse = transmises[-1].split(",")[-1].strip() if transmises else requete.client.host
    appelant = (adresse, lecture_paiement)
    instant = time.monotonic()
    while ecritures_recentes and ecritures_recentes[0][0] < instant - 60:
        ecritures_recentes.popleft()
    if sum(a == appelant for _, a in ecritures_recentes) >= ECRITURES_PAR_MINUTE:
        raise HTTPException(429, "Trop de demandes en une minute : patienter un peu")
    ecritures_recentes.append((instant, appelant))


app = FastAPI(title="Relais", version="0.1.0", lifespan=demarrage, dependencies=[Depends(limiter_ecritures)])
app.include_router(suivi.routeur)
app.include_router(facture_electronique.routeur)
app.include_router(paiement.routeur)
app.include_router(routeur_photo)
app.include_router(routeur_simulation)
app.include_router(routeur_garanties)
app.include_router(a_facturer.routeur)


@app.exception_handler(memoire.Introuvable)
@app.exception_handler(memoire.Conflit)
@app.exception_handler(memoire.Invalide)
@app.exception_handler(memoire.Interdit)
def refuser(_: Request, erreur: Exception):
    codes = {memoire.Introuvable: 404, memoire.Conflit: 409, memoire.Invalide: 422, memoire.Interdit: 403}
    return JSONResponse({"detail": str(erreur)}, codes[type(erreur)])


@app.exception_handler(sqlite3.OperationalError)
def patienter(_: Request, erreur: sqlite3.OperationalError):
    """Une autre écriture tient la base : passager. Toute autre erreur reste une panne."""
    if getattr(erreur, "sqlite_errorcode", None) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
        raise erreur
    return JSONResponse({"detail": "Réessayez dans un instant"}, 503, {"Retry-After": "1"})


@app.exception_handler(RequestValidationError)
def refuser_saisie(_: Request, erreur: RequestValidationError):
    champs = sorted({".".join(str(etape) for etape in e["loc"][1:]) or "valeurs" for e in erreur.errors()})
    return JSONResponse({"detail": f"Saisie refusée, à vérifier : {', '.join(champs)}"}, 422)


@app.get("/api/sante")
def sante():
    with memoire.lecture() as conn:
        base = dict(conn.execute("SELECT cle, valeur FROM meta").fetchall())
    return {
        "etat": "ok", "version": app.version, "date_base": base["date_export"], "mode_ia": ia.mode_configure(),
        "suivi": "secret de démonstration" if suivi.secret_de_demonstration() else "secret configuré",
        "paiement": "actif (mode test)" if paiement.cle_de_test() else "inactif",
    }


@app.get("/api/dossiers")
def rechercher(q: str = "", agence: str = "", etat: str = ""):
    with memoire.lecture() as conn:
        return chercher_dossiers(conn, q, agence, etat)


@app.get("/api/dossiers/{dossier_id}")
def ouvrir_dossier(dossier_id: str):
    with memoire.lecture() as conn:
        return memoire.lire_dossier(conn, dossier_id)


@app.get("/api/catalogue")
def rechercher_piece(q: str = ""):
    with memoire.lecture() as conn:
        return memoire.chercher_pieces(conn, q)


@app.post("/api/dictee")
def comprendre_dictee(corps: Dictee) -> ia.Ticket:
    with memoire.lecture() as conn:
        memoire.exiger_dossier(conn, corps.intervention_id)
        dossier = charger_dossier(conn, corps.intervention_id)
        catalogue = memoire.lire_catalogue(conn)
        frequentes = memoire.references_frequentes(conn, dossier["machine"])
    ticket = ia.comprendre(corps.texte, dossier["machine"], catalogue, ia.references_citees(dossier), frequentes,
                           dossier["client"])
    with memoire.ecriture() as conn:
        memoire.noter_dictee(conn, corps.intervention_id, ticket.mode, ticket.motif_secours)
    return ticket


@app.post("/api/dossiers/{dossier_id}/ticket")
def confirmer_ticket(dossier_id: str, corps: Confirmation):
    with memoire.ecriture_signee(corps.auteur) as conn:
        memoire.enregistrer_ticket(conn, dossier_id, corps.ticket.model_dump(), corps.auteur)
        return memoire.lire_dossier(conn, dossier_id)


@app.get("/api/dossiers/{dossier_id}/facture")
def lire_facture(dossier_id: str):
    with memoire.lecture() as conn:
        memoire.exiger_dossier(conn, dossier_id)
        return memoire.lire_facture(conn, dossier_id)


@app.post("/api/dossiers/{dossier_id}/facture/valider")
def valider_facture(dossier_id: str, corps: Validation):
    with memoire.ecriture_de_facture(corps.auteur) as conn:
        memoire.valider_facture(conn, dossier_id, corps.auteur, corps.points_regles, corps.empreinte)
        return memoire.lire_dossier(conn, dossier_id)


@app.post("/api/dossiers/{dossier_id}/facture/corriger")
def corriger_facture(dossier_id: str, corps: DemandeCorrection):
    with memoire.ecriture_de_facture(corps.auteur) as conn:
        correction = memoire.corriger(conn, dossier_id, **corps.model_dump())
        return {"correction": correction, "portee": memoire.mesurer_portee(conn, correction["id"]),
                "dossier": memoire.lire_dossier(conn, dossier_id)}


@app.post("/api/dossiers/{dossier_id}/facture/corriger/apercu")
def previsualiser_correction(dossier_id: str, corps: DemandeCorrection):
    with memoire.ecriture_de_facture(corps.auteur) as conn:
        return {"portee": memoire.previsualiser_correction(conn, dossier_id, **corps.model_dump())}


@app.get("/api/corrections/{correction_id}/qui-dautre")
def qui_dautre(correction_id: int):
    with memoire.lecture() as conn:
        return memoire.qui_dautre(conn, correction_id)


@app.get("/api/devis/en-attente")
def lister_devis_en_attente():
    with memoire.lecture() as conn:
        return memoire.lister_devis_en_attente(conn)


@app.post("/api/dossiers/{dossier_id}/devis/prendre")
def prendre_devis(dossier_id: str, corps: Signature):
    with memoire.ecriture_signee(corps.auteur) as conn:
        memoire.prendre(conn, dossier_id, corps.auteur)
        return memoire.lire_dossier(conn, dossier_id)


@app.get("/api/preuve")
def prouver(agence: Agence, mois: Mois):
    """Sans la liste complète des bons, trop lourde pour un téléphone : les exemples suffisent à l'écran."""
    with memoire.lecture() as conn:
        return {cle: valeur for cle, valeur in rejouer_mois(conn, agence, mois).items() if cle != "bons"}


@app.get("/api/indicateurs")
def montrer_indicateurs(agence: Agence | Literal[""] = "",
                        periode: Annotated[str, Query(pattern=r"^(annee|\d{4}-(0[1-9]|1[0-2]))$")] = "annee"):
    with memoire.lecture() as conn:
        return lire_indicateurs(conn, agence, periode)


@app.get("/api/preuve/export.csv")
def exporter_preuve(agence: Agence, mois: Mois):
    with memoire.lecture() as conn:
        contenu = exporter_mois(conn, agence, mois)
    return Response(contenu, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="relais-{agence}-{mois}.csv"'})


@app.post("/api/demo/reset")
def restaurer_demo(x_relais_reset: Annotated[str, Header()] = ""):
    if not memoire.en_demonstration():
        raise HTTPException(403, "Remise à zéro réservée à la démonstration")
    jeton = os.environ.get("RELAIS_RESET_JETON")
    if jeton and not hmac.compare_digest(x_relais_reset.encode(), jeton.encode()):
        raise HTTPException(403, "Remise à zéro protégée : en-tête X-Relais-Reset absent ou incorrect")
    memoire.restaurer()
    return {"etat": "ok"}


@app.get("/{chemin:path}", include_in_schema=False)
def servir_interface(chemin: str):
    """Fichiers de l'interface construite ; toute autre adresse ouvre l'application."""
    racine = INTERFACE.resolve()
    fichier = (racine / chemin).resolve()
    if chemin.startswith("api/") or not (racine / "index.html").is_file():
        raise HTTPException(404, "Adresse inconnue")
    return FileResponse(fichier if fichier.is_file() and fichier.is_relative_to(racine) else racine / "index.html")
