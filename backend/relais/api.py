"""API de Relais. Version d'amorçage : exemples figés de la bonne forme (PRET_B.md)."""

from copy import deepcopy

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Relais", version="0.1.0")

TICKET = {
    "mode": "secours",
    "pieces": [{"reference": "COMP-KAL-100", "libelle": "Compresseur hermétique Kalda 100", "quantite": 1,
                "confiance": 0.9, "extrait": "compresseur hermétique remplacé réf COMP-KAL-100"}],
    "pieces_a_commander": [{"reference": "JOINT-UNI-100", "libelle": "Joint de porte magnétique", "quantite": 1,
                            "confiance": 0.5, "extrait": "joint de porte à commander"}],
    "duree_heures": 1.0,
    "resolu": True,
    "demande_devis": {"objet": "Remplacement de la vitrine réfrigérée"},
    "a_confirmer": ["quantité non dite pour Compresseur hermétique Kalda 100"],
}
FACTURE = {
    "total_ht": 1244.52, "tva": 248.9, "total_ttc": 1493.42, "bloquee": False, "motif": None,
    "etat": "a_valider", "validee_par": None, "validee_le": None,
    "lignes": [
        {"id": 1, "libelle": "Main-d'œuvre", "quantite": 1, "prix_unitaire": 86.0, "montant": 86.0,
         "regle": {"code": "MO_HORS_CONTRAT", "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum.",
                   "source": "documents/grille_tarifaire_2026.md"},
         "extrait_dictee": None},
        {"id": 2, "libelle": "Compresseur hermétique Kalda 100", "quantite": 1, "prix_unitaire": 1158.52,
         "montant": 1158.52,
         "regle": {"code": "PIECE_CATALOGUE", "texte": "Pièce au prix de vente du catalogue.",
                   "source": "stock/catalogue_pieces.csv"},
         "extrait_dictee": "compresseur hermétique remplacé réf COMP-KAL-100"},
    ],
}
DOSSIER = {
    "id": "LY25-0646", "agence": "lyon", "etat": "facture_a_valider", "maj": "2026-12-19T12:30:00",
    "client": {"id": "411LY1880", "nom": "Grand Hôtel Ambre Nord 3", "ville": "Lyon"},
    "machine": {"id": None, "type": "la vitrine réfrigérée sous-sol", "marque": None,
                "source": "interventions/interventions_lyon.csv"},
    "contrat": None,
    "responsable": {"id": "E152", "nom": "Comptable (agence Lyon)", "role": "comptabilite"},
    "evenements": [{"type": "intervention", "date": "2025-03-04T00:00:00", "auteur": "RMA",
                    "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
                    "source": "interventions/interventions_lyon.csv"}],
    "prochaine_action": {"libelle": "Valider la facture", "role": "comptabilite"},
    "facture_historique": {"numero": "LY-F2025-00651", "total_ht": 86.0},
    "facture_preparee": FACTURE,
    "demande_devis": {"objet": "Remplacement de la vitrine réfrigérée", "etat": "transmise",
                      "pris_par": None, "pris_le": None},
    "ticket": TICKET,
}
CORRECTION = {
    "id": 1, "dossier_id": "LY25-0646", "ligne_id": 2, "regle_code": "PIECE_CATALOGUE",
    "champ": "quantite", "valeur": 2, "ancienne_valeur": 1, "raison": "Deux compresseurs posés",
    "auteur": "Comptable Lyon", "date": "2026-12-19T12:31:00",
}


class Dictee(BaseModel):
    texte: str
    intervention_id: str


class Confirmation(BaseModel):
    ticket: dict
    auteur: str


class Signature(BaseModel):
    auteur: str


class Corriger(BaseModel):
    ligne_id: int
    champ: str
    valeur: float | str
    raison: str
    auteur: str


@app.get("/api/sante")
def sante():
    return {"etat": "ok", "version": app.version, "date_base": "2026-12-01", "mode_ia": "secours"}


@app.get("/api/dossiers")
def dossiers(q: str = "", agence: str = "", etat: str = ""):
    return [{k: DOSSIER[k] for k in ("id", "agence", "etat", "maj", "client", "machine", "prochaine_action")}]


@app.get("/api/dossiers/{dossier_id}")
def dossier(dossier_id: str):
    return {**DOSSIER, "id": dossier_id}


@app.post("/api/dictee")
def dictee(corps: Dictee):
    return TICKET


@app.post("/api/dossiers/{dossier_id}/ticket")
def confirmer(dossier_id: str, corps: Confirmation):
    return {**DOSSIER, "id": dossier_id}


@app.get("/api/dossiers/{dossier_id}/facture")
def facture(dossier_id: str):
    return FACTURE


@app.post("/api/dossiers/{dossier_id}/facture/valider")
def valider(dossier_id: str, corps: Signature):
    d = deepcopy(DOSSIER)
    d.update(id=dossier_id, etat="facture_validee")
    d["facture_preparee"].update(etat="validee", validee_par=corps.auteur, validee_le=d["maj"])
    return d


@app.post("/api/dossiers/{dossier_id}/facture/corriger")
def corriger(dossier_id: str, corps: Corriger):
    return {"correction": CORRECTION, "dossier": {**DOSSIER, "id": dossier_id}}


@app.get("/api/corrections/{correction_id}/qui-dautre")
def qui_dautre(correction_id: int):
    return {"correction": CORRECTION, "nombre": 1, "euros_en_jeu": 1158.52,
            "dossiers": [{"id": "LY25-0646", "client": "Grand Hôtel Ambre Nord 3", "agence": "lyon",
                          "total_actuel": 1244.52, "total_corrige": 2403.04, "ecart": 1158.52}]}


@app.post("/api/dossiers/{dossier_id}/devis/prendre")
def prendre(dossier_id: str, corps: Signature):
    d = deepcopy(DOSSIER)
    d["id"] = dossier_id
    d["demande_devis"].update(etat="prise", pris_par=corps.auteur, pris_le=d["maj"])
    return d


@app.get("/api/preuve")
def preuve(agence: str, mois: str):
    return {"total": 3, "exclus": {"preventive": 1}, "juste": 1, "oublie": 1, "a_tort": 0, "a_revoir": 0,
            "euros": {"oublie": 1158.52},
            "exemples": [{"id": "LY25-0646", "classement": "oublie", "ecart": 1158.52}]}


@app.post("/api/demo/reset")
def reset():
    return {"etat": "ok"}
