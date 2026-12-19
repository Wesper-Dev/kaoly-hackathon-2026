"""Point d'entrée du moteur : lire le passage, appliquer le ticket, établir la facture."""

from dataclasses import replace

from relais.passage import Passage, PiecePosee, est_facture_conforme, lire_passage, piece_au_catalogue
from relais.regles.facture import STATUTS_A_VENIR, appliquer_corrections, etablir_facture


def calculer_facture(conn, dossier_id: str, ticket: dict | None = None, corrections: list[dict] = ()) -> dict:
    passage = lire_passage(conn, dossier_id)
    if ticket is not None:
        passage = _appliquer_ticket(conn, passage, ticket)
    if est_facture_conforme(conn, dossier_id):
        corrections = _corrections_du_dossier(corrections, dossier_id)
    return appliquer_corrections(etablir_facture(passage), corrections)


def _corrections_du_dossier(corrections: list[dict], dossier_id: str) -> list[dict]:
    """Une facture conforme reste jugée au prix de l'époque : les corrections d'autres dossiers ne la touchent pas."""
    return [correction for correction in corrections if correction["dossier_id"] == dossier_id]


def _appliquer_ticket(conn, passage: Passage, ticket: dict) -> Passage:
    """Un compte rendu termine un passage à venir ; il ne rouvre ni une annulation ni une absence du client."""
    pieces = [piece_au_catalogue(conn, piece["reference"], piece.get("quantite"), piece.get("extrait"))
              for piece in ticket.get("pieces", ())]
    heures = ticket.get("duree_heures")
    return replace(passage, pieces=_regrouper_par_reference(pieces),
                   statut="terminee" if passage.statut in STATUTS_A_VENIR else passage.statut,
                   duree_min=passage.duree_min if heures is None else heures * 60)


def _regrouper_par_reference(pieces: list[PiecePosee]) -> tuple[PiecePosee, ...]:
    groupes: dict[str, PiecePosee] = {}
    for piece in pieces:
        deja = groupes.get(piece.reference)
        groupes[piece.reference] = replace(
            piece, quantite=deja.quantite + piece.quantite,
            extrait=" ; ".join(filter(None, (deja.extrait, piece.extrait))) or None,
            quantite_supposee=deja.quantite_supposee or piece.quantite_supposee,
        ) if deja else piece
    return tuple(groupes.values())
