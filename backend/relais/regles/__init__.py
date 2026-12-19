"""Point d'entrée du moteur : lire le passage, appliquer le ticket, établir la facture."""

from dataclasses import replace

from relais.passage import Passage, lire_passage, piece_au_catalogue
from relais.regles.facture import appliquer_corrections, etablir_facture


def calculer_facture(conn, dossier_id: str, ticket: dict | None = None, corrections: list[dict] = ()) -> dict:
    passage = lire_passage(conn, dossier_id)
    if ticket is not None:
        passage = _appliquer_ticket(conn, passage, ticket)
    return appliquer_corrections(etablir_facture(passage), corrections)


def _appliquer_ticket(conn, passage: Passage, ticket: dict) -> Passage:
    pieces = tuple(piece_au_catalogue(conn, piece["reference"], piece.get("quantite"), piece.get("extrait"))
                   for piece in ticket.get("pieces", ()))
    heures = ticket.get("duree_heures")
    return replace(passage, statut="terminee", pieces=pieces,
                   duree_min=passage.duree_min if heures is None else heures * 60)
