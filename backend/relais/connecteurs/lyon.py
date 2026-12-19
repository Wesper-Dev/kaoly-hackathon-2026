"""Adapter Lyon : EBP (clients, factures) et bons papier ressaisis (passages)."""

import re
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
from relais.modele import Client, Facture, Intervention, Salarie

AGENCE = "lyon"
CLIENTS = "crm/clients_lyon_ebp.csv"
INTERVENTIONS = "interventions/interventions_lyon.csv"
FACTURES = "finance/factures_lyon_ebp.csv"
TYPES = {"DEP": "depannage", "RETOUR": "revisite", "PREV": "preventive", "CTRL FLUIDE": "controle_etancheite",
         "INSTAL": "installation", "VISITE": "visite_devis"}
CANAUX = {"TEL": "telephone", "MAIL": "email", "WhatsApp": "whatsapp"}
METIERS_DE_TERRAIN = ("Technicien", "Chef d'équipe", "Monteur")
MACHINE = re.compile(r"EQ-\d{6}")
DUREE = re.compile(r"(\d+)h(\d*)")


def lire(data: Path, depuis: str, catalogue: set[str]) -> Lot:
    clients, salaries = lire_clients(data), lire_salaries(data, AGENCE)
    passages = lire_interventions(data, depuis, salaries)
    planifies, planning = lire_planning(data, AGENCE)
    saisies = lire_pieces_saisies(data, AGENCE, {passage.id for passage in passages})
    return Lot(
        clients=clients, salaries=salaries,
        contrats=lire_contrats(data, AGENCE, {client.id for client in clients}), machines=lire_machines(data, AGENCE),
        interventions=passages + planifies, planning=planning,
        pieces=saisies + pieces_ecrites_non_saisies(passages, saisies, catalogue),
        factures=lire_factures(data, depuis),
    )


def minutes(texte: str | None) -> float | None:
    """Durée en minutes à partir de « 1h16 » ou « 58 »."""
    if not texte:
        return None
    heures = DUREE.fullmatch(texte)
    return int(heures[1]) * 60 + int(heures[2] or 0) if heures else nombre(re.sub(r"[^\d,.-]", "", texte))


def lire_clients(data: Path) -> list[Client]:
    return [
        Client(ligne["Code"], AGENCE, ligne["Nom"], ligne["Catégorie"], ligne["Adresse 1"], ligne["CP"],
               ligne["Ville"], CLIENTS, numero)
        for numero, ligne in lire_csv(data, CLIENTS, ";")
    ]


def technicien(initiales: str | None, date_passage: str, salaries: list[Salarie]) -> str | None:
    """Matricule si les initiales désignent une seule personne de terrain présente ce jour-là, sinon rien."""
    candidats = [
        salarie.id for salarie in salaries
        if salarie.initiales == initiales and salarie.poste.startswith(METIERS_DE_TERRAIN)
        and salarie.date_entree <= date_passage <= (salarie.date_sortie or date_passage)
    ]
    return candidats[0] if len(candidats) == 1 else None


def lire_interventions(data: Path, depuis: str, salaries: list[Salarie]) -> list[Intervention]:
    passages = [_intervention(numero, ligne, salaries) for numero, ligne in lire_csv(data, INTERVENTIONS, ";")]
    return [passage for passage in passages if passage.date_intervention >= depuis]


def _intervention(numero: int, ligne: dict, salaries: list[Salarie]) -> Intervention:
    machine = MACHINE.search(ligne["Matériel"] or "")
    date_passage = jour(ligne["Date interv"])
    return Intervention(
        id=ligne["N° bon"], agence=AGENCE, client_id=ligne["Code client"], machine_id=machine[0] if machine else None,
        machine_texte=None if machine else ligne["Matériel"], type=TYPES[ligne["Type"]], priorite=ligne["Prio"],
        canal=CANAUX.get(ligne["Canal"], ligne["Canal"]), symptome=ligne["Panne signalée"],
        technicien_id=technicien(ligne["Tech"], date_passage, salaries), technicien_source=ligne["Tech"],
        date_demande=jour(ligne["Date demande"]), date_intervention=date_passage, duree_min=minutes(ligne["Durée"]),
        statut=ligne["Etat"].lower().replace(" ", "_"), resultat=(ligne["Résultat"] or "").replace(" ", "_") or None,
        compte_rendu=ligne["Observations"], date_saisie=jour(ligne["Saisi le"]),
        fichier_source=INTERVENTIONS, ligne_source=numero,
    )


def lire_factures(data: Path, depuis: str) -> list[Facture]:
    factures = [
        Facture(ligne["N° pièce"], AGENCE, ligne["Code client"], ligne["Nature"].lower(), jour(ligne["Date"]),
                nombre(ligne["Total HT"]), nombre(ligne["Total TTC"]), jour(ligne["Réglée le"]), ligne["Réf. bon"],
                FACTURES, numero)
        for numero, ligne in lire_csv(data, FACTURES, ";")
    ]
    return [facture for facture in factures if facture.date_facture >= depuis]
