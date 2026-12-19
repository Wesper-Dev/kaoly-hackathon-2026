# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Recalcule l'hypothèse annuelle depuis la base et l'écrit dans db/MESURES.md : uv run db/hypothese_annuelle.py"""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date

from build_db import BASE
from relais.modele import ouvrir
from relais.preuve import TYPE_HORS_CONTRAT, rejouer_mois

MESURES = BASE.with_name("MESURES.md")
TITRE = "## Hypothèse annuelle"
DECOTE = 0.30
PART_ENCAISSEE = 0.70
MOIS_DE_PREUVE = "2026-04"
AGENCES = ("idf", "lyon")
POSTES = {
    "bons": "Bons sans facture retrouvée, hors pièces à quantité supposée",
    "pieces": "Pièces écrites à Lyon, absentes des montants facturés, quantité supposée à 1",
    "a_tort": "Clients sous contrat facturés comme hors contrat, à rendre",
}


def montant(euros: float, decimales: int = 0) -> str:
    return f"{euros:,.{decimales}f} €".replace(",", " ").replace(".", ",")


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


def bons_de_l_annee(conn) -> dict[str, list[dict]]:
    mois = douze_derniers_mois(conn)
    return {agence: [bon for m in mois for bon in rejouer_mois(conn, agence, m)["bons"]] for agence in AGENCES}


def sans_controles(bons: list[dict]) -> list[dict]:
    return [bon for bon in bons if bon["type"] != TYPE_HORS_CONTRAT]


def ecarts_recents(bons: list[dict]) -> list[dict]:
    """Bons déjà facturés, trop récents pour être clos, et pourtant comptés."""
    return [bon for bon in bons if not bon["clos"] and bon["piste"]["classement"] in ("oublie", "a_tort")]


def sans_quantite_supposee(totaux: dict[str, float]) -> dict[str, float]:
    return totaux | {"pieces": 0}


def net(totaux: dict[str, float]) -> float:
    return sum(totaux.values())


def apres_decote(totaux: dict[str, float]) -> float:
    return (1 - DECOTE) * net(totaux)


def prudent(totaux: dict[str, float]) -> float:
    return PART_ENCAISSEE * (totaux["bons"] + totaux["pieces"]) + totaux["a_tort"]


SCENARIOS = {f"Net après décote de {DECOTE:.0%}": apres_decote,
             f"Prudent : {PART_ENCAISSEE:.0%} des sommes dues encaissées, 100% des trop-perçus rendus": prudent}


def section_hypothese(conn) -> list[str]:
    par_agence = bons_de_l_annee(conn)
    tous = par_agence["idf"] + par_agence["lyon"]
    return [TITRE, "", "Section écrite par `uv run db/hypothese_annuelle.py`. **Une hypothèse, pas un résultat.**", "",
            *_perimetre(conn, tous), *_tableau_par_agence(par_agence, tous), *_fourchette_controles(par_agence, tous),
            *_limites(par_agence["lyon"])]


def _perimetre(conn, bons: list[dict]) -> list[str]:
    mois, recents = douze_derniers_mois(conn), ecarts_recents(bons)
    return [
        f"Interventions de {mois[0]} à {mois[-1]}, montants HT. Un bon de moins de six semaines à la date de l'export n'est",
        "pas compté tant qu'il n'a pas de facture : elle peut encore partir. S'il en a déjà une, il est comparé comme les",
        f"autres ; c'est le cas de {len(recents)} bons en écart. Une facture de Lyon peut aussi partir jusqu'à 85 jours après le",
        "passage : quelques écarts d'octobre peuvent encore se résorber.", ""]


def _tableau_par_agence(par_agence: dict[str, list[dict]], tous: list[dict]) -> list[str]:
    colonnes = [totaliser(bons, avec_doutes=True) for bons in (par_agence["idf"], par_agence["lyon"], tous)]
    colonnes.append(totaliser(tous, avec_doutes=False))
    supposees = [sans_quantite_supposee(totaux) for totaux in colonnes]
    return [
        "| Écart potentiel | Paris | Lyon | Total | dont sans aucun doute à lever |", "|---|---:|---:|---:|---:|",
        *[_ligne(libelle, [totaux[poste] for totaux in colonnes]) for poste, libelle in POSTES.items()],
        _ligne("**Net**", map(net, colonnes)),
        *[ligne for libelle, calcul in SCENARIOS.items() for ligne in (
            _ligne(f"**{libelle}**", map(calcul, colonnes)),
            _ligne(f"**{libelle}, sans aucune pièce à quantité supposée**", map(calcul, supposees)))], ""]


def _fourchette_controles(par_agence: dict[str, list[dict]], tous: list[dict]) -> list[str]:
    en_ecart = {agence: [bon for bon in bons if bon["type"] == TYPE_HORS_CONTRAT and bon["piste"]["classement"] == "oublie"]
                for agence, bons in par_agence.items()}
    euros = {agence: montant(sum(bon["piste"]["euros"] for bon in bons)) for agence, bons in en_ecart.items()}
    avec, sans = (totaliser(bons, avec_doutes=True) for bons in (tous, sans_controles(tous)))
    return [
        "Les contrôles d'étanchéité sont hors du périmètre de départ du contrat (`docs/CONTRAT.md`), mais comptés ci-dessus :",
        f"{sum(map(len, en_ecart.values()))} bons sans facture retrouvée, {euros['lyon']} à Lyon et {euros['idf']} à Paris. "
        "Fourchette, les deux agences réunies :", "",
        "| Scénario | Contrôles | Sans quantité supposée | Avec une unité par quantité supposée |", "|---|---|---:|---:|",
        *[f"| {libelle} | {controles} | {montant(calcul(sans_quantite_supposee(totaux)))} | {montant(calcul(totaux))} |"
          for libelle, calcul in SCENARIOS.items() for controles, totaux in (("comptés", avec), ("exclus", sans))], ""]


def _limites(bons_de_lyon: list[dict]) -> list[str]:
    du_mois = [bon for bon in bons_de_lyon if bon["date"].startswith(MOIS_DE_PREUVE)]
    sur_le_mois, sur_l_annee = (-totaliser(du_mois, avec_doutes)["a_tort"] for avec_doutes in (False, True))
    return [
        "- **Le mois affiché et l'année ne comptent pas pareil.** Le mois laisse de côté les bons à vérifier (machine non",
        "  identifiée, durée impossible, absence). L'année les reprend avec leur classement probable. Pour Lyon en",
        f"  {MOIS_DE_PREUVE}, les trop-perçus passent ainsi de {montant(sur_le_mois, 2)} (le mois) à "
        f"{montant(sur_l_annee, 2)} (l'année).",
        "- La dernière colonne du premier tableau retire ces bons, comme le mois. Elle retire aussi la moitié des sommes à",
        "  rendre, d'où un net plus haut.",
        f"- La décote de {DECOTE:.0%} réduit aussi les trop-perçus à rendre. Le scénario prudent ne le fait pas.",
        "- Ces taux sont des choix, pas des mesures. Aucun poste ne prouve une somme récupérable. L'abonnement et le temps",
        "  de contrôle ne sont pas déduits.", ""]


def _ligne(libelle: str, euros: Iterable[float]) -> str:
    return f"| {libelle} | " + " | ".join(map(montant, euros)) + " |"


if __name__ == "__main__":
    section = "\n".join(section_hypothese(ouvrir(str(BASE))))
    MESURES.write_text(MESURES.read_text(encoding="utf-8").split(TITRE)[0] + section, encoding="utf-8")
    print(section)