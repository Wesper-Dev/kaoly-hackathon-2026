"""Rapproche les factures de Lyon sans référence de bon : même client, date plausible, montant le plus proche."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

DELAI_MAXIMUM_JOURS = 75


@dataclass(frozen=True)
class FactureSansReference:
    numero: str
    client_id: str
    date_facture: str
    montant: float


@dataclass(frozen=True)
class Bon:
    id: str
    client_id: str
    date_intervention: str
    montants_possibles: tuple[float, ...]


def rapprocher(factures: list[FactureSansReference], bons: list[Bon]) -> dict[str, tuple[str, float]]:
    """Numéro de facture -> (bon, écart en euros). Chaque facture et chaque bon ne servent qu'une fois."""
    associations, bons_pris = {}, set()
    for ecart, _, numero, bon_id in sorted(_paires_plausibles(factures, bons)):
        if numero not in associations and bon_id not in bons_pris:
            associations[numero] = (bon_id, ecart)
            bons_pris.add(bon_id)
    return associations


def _paires_plausibles(factures: list[FactureSansReference], bons: list[Bon]):
    par_client = defaultdict(list)
    for bon in bons:
        par_client[bon.client_id].append(bon)
    for facture in factures:
        for bon in par_client[facture.client_id]:
            delai = (date.fromisoformat(facture.date_facture) - date.fromisoformat(bon.date_intervention)).days
            if 0 <= delai <= DELAI_MAXIMUM_JOURS:
                ecart = min(abs(facture.montant - montant) for montant in bon.montants_possibles)
                yield round(ecart, 2), delai, facture.numero, bon.id
