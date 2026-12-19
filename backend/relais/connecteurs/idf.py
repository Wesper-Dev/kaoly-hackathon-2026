"""Adapter Île-de-France : Sellsy (clients), application terrain (passages), Sage (factures)."""

from pathlib import Path

from relais.connecteurs.commun import (
    Lot,
    jour,
    lire_contrats,
    lire_csv,
    lire_machines,
    lire_pieces_saisies,
    lire_planning,
    lire_salaries,
    nombre,
    pieces_ecrites_non_saisies,
)
from relais.modele import Client, Facture, Intervention

AGENCE = "idf"
CLIENTS = "crm/clients_idf_sellsy.csv"
INTERVENTIONS = "interventions/interventions_idf.csv"
FACTURES = "finance/factures_idf_sage.csv"


def lire(data: Path, depuis: str, catalogue: set[str]) -> Lot:
    clients = lire_clients(data)
    passages = lire_interventions(data, depuis)
    planifies, planning = lire_planning(data, AGENCE)
    saisies = lire_pieces_saisies(data, AGENCE, {passage.id for passage in passages})
    return Lot(
        clients=clients, salaries=lire_salaries(data, AGENCE),
        contrats=lire_contrats(data, AGENCE, {client.id for client in clients}), machines=lire_machines(data, AGENCE),
        interventions=passages + planifies, planning=planning,
        pieces=saisies + pieces_ecrites_non_saisies(passages, saisies, catalogue),
        factures=lire_factures(data, depuis),
    )


def lire_clients(data: Path) -> list[Client]:
    return [
        Client(ligne["id_client"], AGENCE, ligne["raison_sociale"], ligne["segment"], ligne["adresse"],
               ligne["code_postal"], ligne["ville"], CLIENTS, numero)
        for numero, ligne in lire_csv(data, CLIENTS)
    ]


def lire_interventions(data: Path, depuis: str) -> list[Intervention]:
    """326 passages figurent deux fois à l'identique dans l'export : seule la première ligne est gardée."""
    passages = {}
    for numero, ligne in lire_csv(data, INTERVENTIONS):
        passage = _intervention(numero, ligne)
        if passage.date_intervention >= depuis:
            passages.setdefault(passage.id, passage)
    return list(passages.values())


def _intervention(numero: int, ligne: dict) -> Intervention:
    return Intervention(
        id=ligne["intervention_id"], agence=AGENCE, client_id=ligne["client_ref"], machine_id=ligne["equipement_id"],
        type=ligne["type"], priorite=ligne["priorite"], canal=ligne["canal"], symptome=ligne["symptome_client"],
        technicien_id=ligne["technicien"], technicien_source=ligne["technicien"],
        date_demande=jour(ligne["date_demande"]),
        date_intervention=jour(ligne["debut_intervention"] or ligne["date_demande"]),
        duree_min=nombre(ligne["duree_sur_site_min"]), statut=ligne["statut"], resultat=ligne["resultat"],
        compte_rendu=ligne["compte_rendu"], intervention_origine=ligne["intervention_origine"],
        fichier_source=INTERVENTIONS, ligne_source=numero,
    )


def lire_factures(data: Path, depuis: str) -> list[Facture]:
    return [
        Facture(ligne["numero"], AGENCE, ligne["client_ref"], ligne["nature"], ligne["date_facture"],
                nombre(ligne["montant_ht"]), nombre(ligne["montant_ttc"]), ligne["date_reglement"],
                ligne["intervention_id"], FACTURES, numero)
        for numero, ligne in lire_csv(data, FACTURES) if ligne["date_facture"] >= depuis
    ]
