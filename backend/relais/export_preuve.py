"""Export comptable d'un mois rejoué : un bon par ligne, pour tout revoir dans un tableur français."""

import csv
import io
from codecs import BOM_UTF8

from relais.preuve import LIBELLES, TYPE_HORS_CONTRAT, rejouer_bons
from relais.regles.facture import MOTIFS_SANS_FACTURE
from relais.regles.tarif import arrondir

DEBUTS_DE_FORMULE = ("=", "+", "-", "@")
MOTIFS_HORS_CALCUL = MOTIFS_SANS_FACTURE | {
    "rien_a_facturer": "Rien à facturer selon le contrat et la grille, aucune facture émise.",
    "retard_normal": "Bon de moins de six semaines, pas encore facturé.",
}
RAPPROCHEMENTS = {"reference": "référence du bon", "client_date_montant": "client, date et montant", None: ""}
COLONNES = ("Bon", "Date", "Client", "Type", "Verdict", "Motif", "Facture", "Facture retrouvée par", "Montant émis HT",
            "Montant calculé HT", "Écart HT", "Quantité supposée", "Dont quantité supposée HT",
            "Au périmètre du contrat", "Compte rendu")


def exporter_mois(conn, agence: str, mois: str) -> str:
    """Tous les bons du mois, même hors calcul. La marque initiale fait lire les accents à Excel."""
    sortie = io.StringIO()
    tableau = csv.writer(sortie, delimiter=";")
    tableau.writerow(COLONNES)
    tableau.writerows(_decrire(bon) for bon in rejouer_bons(conn, agence, mois))
    return BOM_UTF8.decode() + sortie.getvalue()


def _decrire(bon: dict) -> tuple[str, ...]:
    """Écart : calculé moins émis. Positif, il manque une somme ; négatif, le client a trop payé."""
    emis = bon["montant_facture"]
    return (
        bon["id"], bon["date"], neutraliser(bon["client"]), bon["type"].replace("_", " "), LIBELLES[bon["classement"]],
        MOTIFS_HORS_CALCUL.get(bon["motif"], bon["motif"]), bon["facture"] or "", RAPPROCHEMENTS[bon["rapprochement"]],
        "" if emis is None else _decimal(emis), _decimal(bon["montant_du"]),
        _decimal(arrondir(bon["montant_du"] - (emis or 0))), "oui" if bon["part_supposee"] else "non",
        _decimal(bon["part_supposee"]), "non" if bon["type"] == TYPE_HORS_CONTRAT else "oui",
        neutraliser(bon["compte_rendu"] or ""),
    )


def neutraliser(texte: str) -> str:
    """Un texte saisi sur le terrain ne doit pas devenir une formule à l'ouverture du tableur."""
    return f"'{texte}" if texte.startswith(DEBUTS_DE_FORMULE) else texte


def _decimal(montant: float) -> str:
    return f"{montant:.2f}".replace(".", ",")
