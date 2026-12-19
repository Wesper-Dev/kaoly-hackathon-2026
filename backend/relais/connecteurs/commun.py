"""Lecture des fichiers partagés par les deux agences et conversions de formats."""

import csv
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from relais.modele import (
    Client,
    Contrat,
    Facture,
    Intervention,
    Machine,
    Piece,
    Planning,
    Salarie,
)

SITES = {"Gennevilliers": "idf", "Vénissieux": "lyon"}
REFERENCE_PIECE = re.compile(r"[A-Z]{4,5}-[A-Z]{3}-\d{3}")
POSE = re.compile(r"remplac|chang", re.IGNORECASE)


@dataclass
class Lot:
    """Tout ce qu'une agence apporte au modèle commun."""

    clients: list[Client] = field(default_factory=list)
    salaries: list[Salarie] = field(default_factory=list)
    contrats: list[Contrat] = field(default_factory=list)
    machines: list[Machine] = field(default_factory=list)
    interventions: list[Intervention] = field(default_factory=list)
    planning: list[Planning] = field(default_factory=list)
    pieces: list[Piece] = field(default_factory=list)
    factures: list[Facture] = field(default_factory=list)


def lire_csv(data: Path, chemin: str, separateur: str = ",") -> Iterator[tuple[int, dict]]:
    with open(data / chemin, encoding="utf-8-sig", newline="") as flux:
        lecteur = csv.DictReader(flux, delimiter=separateur)
        for ligne in lecteur:
            yield lecteur.line_num, {cle: (valeur or "").strip() or None for cle, valeur in ligne.items()}


def nombre(texte: str | None) -> float | None:
    return float("".join(texte.split()).replace(",", ".")) if texte else None


def jour(texte: str | None) -> str | None:
    """Date ISO à partir de 2026-04-02, 02/04/2026 ou 02/04/26, heure ignorée."""
    if not texte:
        return None
    brut = texte.split("T")[0].split(" ")[0]
    if "/" not in brut:
        return date.fromisoformat(brut).isoformat()
    annee = "%Y" if len(brut.split("/")[2]) == 4 else "%y"
    return datetime.strptime(brut, f"%d/%m/{annee}").date().isoformat()


def lire_salaries(data: Path, agence: str) -> list[Salarie]:
    fichier = "rh/salaries.csv"
    return [
        Salarie(ligne["matricule"], agence, f"{ligne['prenom']} {ligne['nom']}", ligne["initiales"], ligne["poste"],
                ligne["service"], ligne["date_entree"], ligne["date_sortie"], fichier, numero)
        for numero, ligne in lire_csv(data, fichier) if SITES[ligne["site"]] == agence
    ]


def lire_contrats(data: Path, agence: str, clients: set[str]) -> list[Contrat]:
    fichier = "contrats/contrats_maintenance.csv"
    return [
        Contrat(ligne["contrat_id"], agence, ligne["client_ref"], ligne["formule"], jour(ligne["date_debut"]),
                jour(ligne["date_fin"]), ligne["statut"], nombre(ligne["prix_annuel_ht"]), fichier, numero)
        for numero, ligne in lire_csv(data, fichier) if ligne["client_ref"] in clients
    ]


def lire_machines(data: Path, agence: str) -> list[Machine]:
    fichier = "parc/parc_equipements.csv"
    return [
        Machine(ligne["equipement_id"], agence, ligne["client_ref"], ligne["type"], ligne["marque"], ligne["modele"],
                jour(ligne["date_mise_en_service"]), ligne["localisation"], ligne["contrat_id"],
                fichier, numero)
        for numero, ligne in lire_csv(data, fichier) if SITES[ligne["agence"]] == agence
    ]


def lire_planning(data: Path, agence: str) -> tuple[list[Intervention], list[Planning]]:
    fichier = "interventions/interventions_planifiees.csv"
    passages, creneaux = [], []
    for numero, ligne in lire_csv(data, fichier):
        if SITES[ligne["agence"]] != agence:
            continue
        passages.append(Intervention(
            id=ligne["planif_id"], agence=agence, client_id=ligne["client_ref"], machine_id=ligne["equipement_id"],
            type=ligne["type"], priorite=ligne["priorite"], technicien_id=ligne["technicien"],
            technicien_source=ligne["technicien"], date_intervention=ligne["date_prevue"], statut=ligne["statut"],
            intervention_origine=ligne["intervention_origine"], fichier_source=fichier, ligne_source=numero))
        creneaux.append(Planning(ligne["planif_id"], agence, ligne["creneau_prevu"], ligne["piece_attendue"],
                                 ligne["notes_dispatch"], fichier, numero))
    return passages, creneaux


def lire_pieces_saisies(data: Path, agence: str, passages: set[str]) -> list[Piece]:
    fichier = "interventions/pieces_utilisees.csv"
    return [
        Piece(agence, ligne["intervention_id"], ligne["ref_piece"], nombre(ligne["quantite"]), "saisie", None,
              fichier, numero)
        for numero, ligne in lire_csv(data, fichier) if ligne["intervention_id"] in passages
    ]


def pieces_ecrites_non_saisies(interventions: list[Intervention], saisies: list[Piece],
                               catalogue: set[str]) -> list[Piece]:
    """Pièces que le compte rendu dit posées et qui manquent au fichier des pièces. Quantité non écrite : une."""
    deja_saisies = {(piece.intervention_id, piece.reference) for piece in saisies}
    return [
        Piece(passage.agence, passage.id, reference, 1, "compte_rendu", passage.compte_rendu,
              passage.fichier_source, passage.ligne_source)
        for passage in interventions if _piece_posee(passage)
        for reference in sorted(set(REFERENCE_PIECE.findall(passage.compte_rendu.upper())) & catalogue)
        if (passage.id, reference) not in deja_saisies
    ]


def _piece_posee(passage: Intervention) -> bool:
    return passage.resultat == "resolu" and bool(passage.compte_rendu and POSE.search(passage.compte_rendu))
