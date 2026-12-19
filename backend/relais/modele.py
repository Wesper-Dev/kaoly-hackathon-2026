"""Modèle commun aux deux agences et lecture des dossiers."""

import os
import sqlite3
import unicodedata
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from relais.passage import lire_contrat
from relais.regles import calculer_facture
from relais.regles.contrat import est_en_vigueur

BASE_DE_DEPART = Path(__file__).parents[2] / "db" / "relais.sqlite"

PROCHAINES_ACTIONS = {
    "planifie": ("Faire l'intervention et dicter le compte rendu", "technicien"),
    "en_cours": ("Dicter le compte rendu", "technicien"),
    "en_attente_piece": ("Recevoir la pièce attendue", "technicien"),
    "facture_a_valider": ("Valider la facture", "comptabilite"),
    "facture_validee": ("Émettre la facture validée", "comptabilite"),
    "paye": ("Aucune : facture réglée", "comptabilite"),
    "facture": ("Aucune : facture émise, conforme au calcul", "comptabilite"),
    "clos": ("Aucune : rien à facturer", "comptabilite"),
}
POSTE_COMPTABLE = {"lyon": "Comptable (agence Lyon)", "idf": "Assistante facturation"}


@dataclass(frozen=True)
class Client:
    id: str
    agence: str
    nom: str
    segment: str | None
    adresse: str | None
    code_postal: str | None
    ville: str | None
    fichier_source: str
    ligne_source: int


@dataclass(frozen=True)
class Salarie:
    id: str
    agence: str
    nom: str
    initiales: str | None
    poste: str
    service: str | None
    date_entree: str | None
    date_sortie: str | None
    fichier_source: str
    ligne_source: int


@dataclass(frozen=True)
class Contrat:
    id: str
    agence: str
    client_id: str
    formule: str
    date_debut: str
    date_fin: str | None
    statut: str
    prix_annuel: float | None
    fichier_source: str
    ligne_source: int


@dataclass(frozen=True)
class Machine:
    id: str
    agence: str
    client_id: str
    type: str | None
    marque: str | None
    modele: str | None
    date_mise_en_service: str | None
    localisation: str | None
    contrat_id: str | None
    fichier_source: str
    ligne_source: int


@dataclass(frozen=True, kw_only=True)
class Intervention:
    id: str
    agence: str
    client_id: str
    type: str
    statut: str
    date_intervention: str
    fichier_source: str
    ligne_source: int
    machine_id: str | None = None
    machine_texte: str | None = None
    priorite: str | None = None
    canal: str | None = None
    symptome: str | None = None
    technicien_id: str | None = None
    technicien_source: str | None = None
    date_demande: str | None = None
    duree_min: float | None = None
    resultat: str | None = None
    compte_rendu: str | None = None
    date_saisie: str | None = None
    intervention_origine: str | None = None


@dataclass(frozen=True)
class Planning:
    intervention_id: str
    agence: str
    creneau: str
    piece_attendue: str | None
    note: str | None
    fichier_source: str
    ligne_source: int


@dataclass(frozen=True)
class Piece:
    agence: str
    intervention_id: str
    reference: str
    quantite: float
    provenance: str
    extrait: str | None
    fichier_source: str
    ligne_source: int


@dataclass(frozen=True)
class Facture:
    numero: str
    agence: str
    client_id: str | None
    nature: str
    date_facture: str
    montant_ht: float
    montant_ttc: float
    date_reglement: str | None
    reference_bon: str | None
    fichier_source: str
    ligne_source: int


def ouvrir(chemin: str | None = None) -> sqlite3.Connection:
    cible = Path(chemin or os.environ.get("RELAIS_DB") or BASE_DE_DEPART)
    if not cible.exists():
        raise FileNotFoundError(f"base absente : {cible} (lancer « uv run db/build_db.py »)")
    conn = sqlite3.connect(cible, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.create_function("contient_tous", 2, contient_tous, deterministic=True)
    return conn


def contient_tous(texte: str, mots: str) -> bool:
    cible = sans_accent(texte)
    return all(mot in cible for mot in mots.split())


def sans_accent(texte: str) -> str:
    return unicodedata.normalize("NFD", texte.lower()).encode("ascii", "ignore").decode()


DOSSIERS = """
    SELECT i.*, c.nom AS client_nom, c.ville AS client_ville, m.type AS machine_type, m.marque AS machine_marque,
           m.modele AS machine_modele, m.fichier_source AS machine_fichier, m.ligne_source AS machine_ligne
    FROM intervention i JOIN client c ON c.id = i.client_id LEFT JOIN machine m ON m.id = i.machine_id
"""


TEXTE_CHERCHE = " || ' ' || ".join(
    f"coalesce({colonne}, '')"
    for colonne in ("i.id", "c.nom", "c.ville", "i.machine_texte", "m.id", "m.type", "m.marque", "m.modele"))


def chercher_dossiers(conn, q: str = "", agence: str = "", etat: str = "", limite: int = 30) -> list[dict]:
    conditions, valeurs = ["1"], []
    for colonne, valeur in (("agence", agence), ("etat", etat)):
        if valeur:
            conditions.append(f"i.{colonne} = ?")
            valeurs.append(valeur)
    if q.strip():
        conditions.append(f"contient_tous({TEXTE_CHERCHE}, ?)")
        valeurs.append(sans_accent(q))
    lignes = conn.execute(
        f"{DOSSIERS} WHERE {' AND '.join(conditions)} ORDER BY i.date_intervention DESC, i.id LIMIT ?",
        (*valeurs, limite),
    )
    return [_resume(ligne) for ligne in lignes]


def charger_dossier(conn, dossier_id: str) -> dict:
    ligne = conn.execute(f"{DOSSIERS} WHERE i.id = ?", (dossier_id,)).fetchone()
    if ligne is None:
        raise LookupError(f"dossier inconnu : {dossier_id}")
    facture = _facture_historique(conn, dossier_id)
    evenements = _evenements(conn, ligne)
    return _resume(ligne) | {
        "maj": max(evenement["date"] for evenement in evenements),
        "contrat": _contrat(conn, ligne),
        "responsable": _responsable(conn, ligne),
        "evenements": evenements,
        "planning": _planning(conn, dossier_id),
        "facture_historique": facture,
        "facture_preparee": calculer_facture(conn, dossier_id),
        "demande_devis": None,
    }


def _resume(ligne) -> dict:
    action, role = PROCHAINES_ACTIONS[ligne["etat"]]
    return {
        "id": ligne["id"], "agence": ligne["agence"], "etat": ligne["etat"], "type": ligne["type"],
        "date": ligne["date_intervention"], "maj": ligne["date_saisie"] or ligne["date_intervention"],
        "client": {"id": ligne["client_id"], "nom": ligne["client_nom"], "ville": ligne["client_ville"]},
        "machine": _machine(ligne),
        "prochaine_action": {"libelle": action, "role": role},
    }


def _machine(ligne) -> dict:
    if ligne["machine_id"] is None:
        return {"id": None, "type": ligne["machine_texte"], "marque": None, "modele": None, "source": _source(ligne)}
    return {"id": ligne["machine_id"], "type": ligne["machine_type"], "marque": ligne["machine_marque"],
            "modele": ligne["machine_modele"], "source": f"{ligne['machine_fichier']}, ligne {ligne['machine_ligne']}"}


def _contrat(conn, ligne) -> dict | None:
    contrat = lire_contrat(conn, ligne["contrat_id"], ligne["contrat_via"])
    if contrat is None:
        return None
    actif = est_en_vigueur(contrat, date.fromisoformat(ligne["date_intervention"]))
    return {
        "id": contrat.id, "formule": contrat.formule, "debut": contrat.debut.isoformat(),
        "fin": contrat.fin.isoformat() if contrat.fin else None, "actif": actif, "via": contrat.via,
        "couvre": {prestation: actif and inclus for prestation, inclus in contrat.inclus.items()},
        "source": contrat.source,
    }


def _responsable(conn, ligne) -> dict:
    role = PROCHAINES_ACTIONS[ligne["etat"]][1]
    if role == "technicien":
        personne = conn.execute("SELECT id, nom FROM salarie WHERE id = ?", (ligne["technicien_id"],)).fetchone()
    else:
        personne = conn.execute(
            "SELECT id, nom FROM salarie WHERE agence = ? AND poste = ? AND date_sortie IS NULL ORDER BY id",
            (ligne["agence"], POSTE_COMPTABLE[ligne["agence"]]),
        ).fetchone()
    return {"id": personne["id"], "nom": personne["nom"], "role": role}


def _evenements(conn, ligne) -> list[dict]:
    technicien = conn.execute("SELECT nom FROM salarie WHERE id = ?", (ligne["technicien_id"],)).fetchone()
    auteur = technicien["nom"] if technicien else ligne["technicien_source"]
    faits = [
        ("demande", ligne["date_demande"], ligne["client_nom"], ligne["symptome"]),
        ("intervention", ligne["date_intervention"], auteur, ligne["compte_rendu"] or "Passage planifié"),
        ("saisie", ligne["date_saisie"], None, "Bon papier ressaisi au bureau"),
    ]
    evenements = [{"type": type_, "date": jour, "auteur": qui, "texte": texte, "source": _source(ligne)}
                  for type_, jour, qui, texte in faits if jour]
    factures = conn.execute("SELECT * FROM facture WHERE intervention_id = ?", (ligne["id"],))
    evenements += [{"type": "facture", "date": facture["date_facture"], "auteur": None,
                    "texte": f"Facture {facture['numero']} émise", "source": _source(facture)} for facture in factures]
    return sorted(evenements, key=lambda evenement: evenement["date"])


def _planning(conn, dossier_id: str) -> dict | None:
    ligne = conn.execute("SELECT creneau, piece_attendue, note FROM planning WHERE intervention_id = ?",
                         (dossier_id,)).fetchone()
    return dict(ligne) if ligne else None


def _facture_historique(conn, dossier_id: str) -> dict | None:
    ligne = conn.execute(
        """SELECT numero, montant_ht AS total_ht, date_facture AS date, rapprochement
           FROM facture WHERE intervention_id = ?""", (dossier_id,)).fetchone()
    return dict(ligne) if ligne else None


def _source(ligne) -> str:
    return f"{ligne['fichier_source']}, ligne {ligne['ligne_source']}"
