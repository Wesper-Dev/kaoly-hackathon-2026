"""Règles des conditions de contrat : quel contrat s'applique, et ce qu'il inclut."""

from datetime import date

from relais.passage import ContratApplicable


def est_en_vigueur(contrat: ContratApplicable | None, jour: date) -> bool:
    return contrat is not None and contrat.debut <= jour and (contrat.fin is None or jour <= contrat.fin)


def inclut(contrat: ContratApplicable | None, jour: date, prestation: str) -> bool:
    return est_en_vigueur(contrat, jour) and contrat.inclus[prestation]


def decrire(contrat: ContratApplicable | None, jour: date) -> str:
    if contrat is None:
        return f"Aucun contrat au {jour:%d/%m/%Y}."
    if not est_en_vigueur(contrat, jour):
        return f"Contrat {contrat.id} non en vigueur au {jour:%d/%m/%Y}."
    fin = f" jusqu'au {contrat.fin:%d/%m/%Y}" if contrat.fin else ""
    return f"Contrat {contrat.id}, formule {contrat.formule}, depuis le {contrat.debut:%d/%m/%Y}{fin}."
