# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Recalcule l'hypothèse annuelle depuis la base et l'écrit dans db/MESURES.md : uv run db/hypothese_annuelle.py"""

from collections import defaultdict
from datetime import date

from build_db import BASE
from relais.modele import ouvrir
from relais.preuve import rejouer_mois

MESURES = BASE.with_name("MESURES.md")
TITRE = "## Hypothèse annuelle"
DECOTE = 0.30
AGENCES = ("idf", "lyon")
POSTES = {
    "bons": "Bons sans facture retrouvée, hors pièces à quantité supposée",
    "pieces": "Pièces écrites à Lyon, absentes des montants facturés, quantité supposée à 1",
    "a_tort": "Clients sous contrat facturés comme hors contrat, à rendre",
}


def montant(euros: float) -> str:
    return f"{euros:,.0f} €".replace(",", " ")


def douze_derniers_mois(conn) -> list[str]:
    export = date.fromisoformat(conn.execute("SELECT valeur FROM meta WHERE cle = 'date_export'").fetchone()[0])
    rangs = range(export.year * 12 + export.month - 13, export.year * 12 + export.month - 1)
    return [f"{rang // 12}-{rang % 12 + 1:02d}" for rang in rangs]


def repartir(bon: dict, classement: str, euros: float) -> dict[str, float]:
    """Euros d'un bon par poste. Une pièce n'est comptée que dans son poste, jamais aussi avec son bon."""
    if classement == "a_tort":
        return {"a_tort": -euros}
    if classement == "oublie":
        return {"bons": euros - bon["part_supposee"], "pieces": bon["part_supposee"]}
    return {}


def totaliser(bons: list[dict], avec_doutes: bool) -> dict[str, float]:
    totaux = defaultdict(float)
    for bon in bons:
        verdict = (bon["piste"]["classement"], bon["piste"]["euros"]) if avec_doutes else (bon["classement"], bon["ecart"])
        for poste, euros in repartir(bon, *verdict).items():
            totaux[poste] += euros
    return totaux


def section_hypothese(conn) -> list[str]:
    mois = douze_derniers_mois(conn)
    bons = {agence: [bon for m in mois for bon in rejouer_mois(conn, agence, m)["bons"]] for agence in AGENCES}
    complet = {agence: totaliser(bons[agence], avec_doutes=True) for agence in AGENCES}
    sans_doute = {agence: totaliser(bons[agence], avec_doutes=False) for agence in AGENCES}
    ensemble, strict = (_additionner(totaux) for totaux in (complet, sans_doute))
    return [
        TITRE, "",
        "Section écrite par `uv run db/hypothese_annuelle.py`. **Une hypothèse, pas un résultat.**", "",
        f"Interventions de {mois[0]} à {mois[-1]}, montants HT. Un bon de moins de six semaines à la date de l'export",
        "n'est jamais compté comme un écart, ce qui sous-estime l'année. À l'inverse, une facture de Lyon peut partir jusqu'à",
        "85 jours après le passage : quelques écarts d'octobre peuvent encore se résorber.", "",
        "| Écart potentiel | Paris | Lyon | Total | dont sans aucun doute à lever |", "|---|---:|---:|---:|---:|",
        *[f"| {libelle} | {montant(complet['idf'][poste])} | {montant(complet['lyon'][poste])} "
          f"| {montant(ensemble[poste])} | {montant(strict[poste])} |" for poste, libelle in POSTES.items()],
        _ligne_net("Net", ensemble, strict),
        _ligne_net(f"Net après décote de {DECOTE:.0%}", ensemble, strict, 1 - DECOTE),
        _ligne_net(f"Net après décote de {DECOTE:.0%}, sans aucune pièce à quantité supposée", ensemble | {"pieces": 0},
                   strict | {"pieces": 0}, 1 - DECOTE), "",
        "- Le total garde les bons à vérifier (machine non identifiée, durée impossible, absence) avec leur classement",
        "  probable. La dernière colonne les retire ; elle retire aussi la moitié des sommes à rendre, d'où un net plus haut.",
        f"- La décote de {DECOTE:.0%} est un choix, pas une mesure. Aucun poste ne prouve une somme récupérable.", ""]


def _additionner(par_agence: dict[str, dict]) -> dict[str, float]:
    return {poste: sum(totaux[poste] for totaux in par_agence.values()) for poste in POSTES}


def _ligne_net(libelle: str, ensemble: dict, strict: dict, part: float = 1) -> str:
    return f"| **{libelle}** | | | {montant(part * sum(ensemble.values()))} | {montant(part * sum(strict.values()))} |"


if __name__ == "__main__":
    section = "\n".join(section_hypothese(ouvrir(str(BASE))))
    MESURES.write_text(MESURES.read_text(encoding="utf-8").split(TITRE)[0] + section, encoding="utf-8")
    print(section)
