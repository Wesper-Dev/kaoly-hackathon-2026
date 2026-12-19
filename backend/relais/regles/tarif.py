"""Règles de la grille tarifaire."""

from math import ceil

MINUTES_PAR_TRANCHE = 30
TRANCHES_PAR_HEURE = 2
HEURES_MINIMUM = 1
DUREE_PLAUSIBLE_MIN = (5, 480)
TAUX_TVA = 0.20


def heures_facturees(duree_min: float) -> float:
    return max(HEURES_MINIMUM, ceil(duree_min / MINUTES_PAR_TRANCHE) / TRANCHES_PAR_HEURE)


def duree_plausible(duree_min: float | None) -> bool:
    minimum, maximum = DUREE_PLAUSIBLE_MIN
    return duree_min is not None and minimum <= duree_min <= maximum


def arrondir(montant: float) -> float:
    return round(montant + 1e-9, 2)
