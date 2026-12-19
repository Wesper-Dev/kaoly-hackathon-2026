"""Routes HTTP de Relais : chacune valide l'entrée, appelle le métier et renvoie du JSON."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from relais import ia, memoire
from relais.modele import charger_dossier, chercher_dossiers
from relais.preuve import rejouer_mois

INTERFACE = Path(__file__).parents[2] / "frontend" / "dist"

Nom = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Phrase = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class Dictee(BaseModel):
    texte: Phrase
    intervention_id: str


class Confirmation(BaseModel):
    ticket: ia.Ticket
    auteur: Nom


class Signature(BaseModel):
    auteur: Nom


class DemandeCorrection(Signature):
    ligne_id: int
    champ: Literal["quantite", "prix_unitaire"]
    valeur: float = Field(ge=0, allow_inf_nan=False)
    raison: Phrase


@asynccontextmanager
async def demarrage(_):
    memoire.preparer_travail()
    yield


app = FastAPI(title="Relais", version="0.1.0", lifespan=demarrage)


@app.exception_handler(memoire.Introuvable)
@app.exception_handler(memoire.Conflit)
@app.exception_handler(memoire.Invalide)
def refuser(_: Request, erreur: Exception):
    codes = {memoire.Introuvable: 404, memoire.Conflit: 409, memoire.Invalide: 422}
    return JSONResponse({"detail": str(erreur)}, codes[type(erreur)])


@app.exception_handler(RequestValidationError)
def refuser_saisie(_: Request, erreur: RequestValidationError):
    champs = sorted({".".join(str(etape) for etape in e["loc"][1:]) for e in erreur.errors()})
    return JSONResponse({"detail": f"Saisie refusée, à vérifier : {', '.join(champs)}"}, 422)


@app.get("/api/sante")
def sante():
    with memoire.lecture() as conn:
        base = dict(conn.execute("SELECT cle, valeur FROM meta").fetchall())
    return {"etat": "ok", "version": app.version, "date_base": base["date_export"], "mode_ia": ia.mode_configure()}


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
    ticket = ia.comprendre(corps.texte, dossier["machine"], catalogue, ia.references_citees(dossier), frequentes)
    with memoire.ecriture() as conn:
        memoire.noter_dictee(conn, corps.intervention_id, ticket.mode, ticket.motif_secours)
    return ticket


@app.post("/api/dossiers/{dossier_id}/ticket")
def confirmer_ticket(dossier_id: str, corps: Confirmation):
    with memoire.ecriture() as conn:
        memoire.enregistrer_ticket(conn, dossier_id, corps.ticket.model_dump(), corps.auteur)
        return memoire.lire_dossier(conn, dossier_id)


@app.get("/api/dossiers/{dossier_id}/facture")
def lire_facture(dossier_id: str):
    with memoire.lecture() as conn:
        memoire.exiger_dossier(conn, dossier_id)
        return memoire.lire_facture(conn, dossier_id)


@app.post("/api/dossiers/{dossier_id}/facture/valider")
def valider_facture(dossier_id: str, corps: Signature):
    with memoire.ecriture() as conn:
        memoire.valider_facture(conn, dossier_id, corps.auteur)
        return memoire.lire_dossier(conn, dossier_id)


@app.post("/api/dossiers/{dossier_id}/facture/corriger")
def corriger_facture(dossier_id: str, corps: DemandeCorrection):
    with memoire.ecriture() as conn:
        correction = memoire.corriger(conn, dossier_id, **corps.model_dump())
        return {"correction": correction, "dossier": memoire.lire_dossier(conn, dossier_id)}


@app.get("/api/corrections/{correction_id}/qui-dautre")
def qui_dautre(correction_id: int):
    with memoire.lecture() as conn:
        return memoire.qui_dautre(conn, correction_id)


@app.post("/api/dossiers/{dossier_id}/devis/prendre")
def prendre_devis(dossier_id: str, corps: Signature):
    with memoire.ecriture() as conn:
        memoire.prendre(conn, dossier_id, corps.auteur)
        return memoire.lire_dossier(conn, dossier_id)


@app.get("/api/preuve")
def prouver(agence: Literal["lyon", "idf"], mois: Annotated[str, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]):
    """Sans la liste complète des bons, trop lourde pour un téléphone : les exemples suffisent à l'écran."""
    with memoire.lecture() as conn:
        rejeu = rejouer_mois(conn, agence, mois)
    del rejeu["bons"]
    return rejeu


@app.post("/api/demo/reset")
def restaurer_demo():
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
