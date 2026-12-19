"""Facture d'un passage : des règles composées selon le type d'intervention, sans accès à la base."""

from relais.passage import Passage, PiecePosee
from relais.regles.contrat import decrire, est_en_vigueur, inclut
from relais.regles.registre import REGLES
from relais.regles.tarif import (
    HEURES_MINIMUM,
    TAUX_TVA,
    arrondir,
    duree_plausible,
    heures_facturees,
)

CHAMPS_CORRIGEABLES = ("quantite", "prix_unitaire")
STATUTS_A_VENIR = ("planifiee", "en_cours", "en_attente_piece")


def ligne(passage: Passage, code: str, libelle: str, quantite: float, prix: float,
          source: str = "") -> dict:
    texte, clause = REGLES[code]
    return {
        "reference": None, "libelle": libelle, "quantite": quantite, "prix_unitaire": prix, "montant": arrondir(quantite * prix),
        "regle": {"code": code, "texte": f"{texte} {decrire(passage.contrat, passage.jour)}",
                  "source": " ; ".join(filter(None, (clause, source)))},
        "extrait_dictee": None,
    }


def ligne_incluse(passage: Passage, code: str, libelle: str, quantite: float = 1, source: str = "") -> dict:
    sources = " ; ".join(filter(None, (passage.contrat.source_formule, passage.contrat.source, source)))
    return ligne(passage, code, libelle, quantite, 0.0, sources)


def au_tarif(passage: Passage, code: str, libelle: str, prestation: str, quantite: float = 1) -> dict:
    tarif = passage.tarifs[prestation]
    return ligne(passage, code, libelle, quantite, tarif.montant, tarif.source)


def deplacement(passage: Passage) -> list[dict]:
    if inclut(passage.contrat, passage.jour, "deplacement"):
        return [ligne_incluse(passage, "DEPLACEMENT_INCLUS", "Déplacement")]
    return [au_tarif(passage, "DEPLACEMENT_HORS_CONTRAT", "Déplacement", "deplacement")]


def deplacement_retour(passage: Passage) -> list[dict]:
    return [ligne(passage, "DEPLACEMENT_RETOUR", "Déplacement", 1, 0.0)]


def main_oeuvre(passage: Passage) -> list[dict]:
    if inclut(passage.contrat, passage.jour, "main_oeuvre"):
        return [ligne_incluse(passage, "MO_INCLUSE", "Main-d'œuvre")]
    code = "MO_SOUS_CONTRAT" if est_en_vigueur(passage.contrat, passage.jour) else "MO_HORS_CONTRAT"
    return [au_tarif(passage, code, "Main-d'œuvre", "main_oeuvre", _heures(passage))]


def main_oeuvre_retour(passage: Passage) -> list[dict]:
    if est_en_vigueur(passage.contrat, passage.jour):
        return [ligne_incluse(passage, "MO_RETOUR_INCLUSE", "Main-d'œuvre")]
    return [au_tarif(passage, "MO_HORS_CONTRAT", "Main-d'œuvre", "main_oeuvre", _heures(passage))]


def _heures(passage: Passage) -> float:
    return heures_facturees(passage.duree_min) if duree_plausible(passage.duree_min) else HEURES_MINIMUM


def pieces(passage: Passage) -> list[dict]:
    return [_ligne_piece(passage, piece) for piece in passage.pieces]


def _ligne_piece(passage: Passage, piece: PiecePosee) -> dict:
    if inclut(passage.contrat, passage.jour, "pieces"):
        produite = ligne_incluse(passage, "PIECE_INCLUSE", piece.libelle, piece.quantite, piece.source)
    else:
        produite = ligne(passage, "PIECE_CATALOGUE", piece.libelle, piece.quantite, piece.prix_unitaire, piece.source)
    return produite | {"reference": piece.reference, "extrait_dictee": piece.extrait}


def controle(passage: Passage) -> list[dict]:
    if inclut(passage.contrat, passage.jour, "controle"):
        return [ligne_incluse(passage, "CONTROLE_INCLUS", "Contrôle d'étanchéité")]
    return [au_tarif(passage, "CONTROLE_FORFAIT", "Contrôle d'étanchéité", "controle_etancheite")]


def visite_offerte(passage: Passage) -> list[dict]:
    return [ligne(passage, "VISITE_OFFERTE", "Visite avant devis", 1, 0.0)]


def absence(passage: Passage) -> list[dict]:
    if est_en_vigueur(passage.contrat, passage.jour):
        return [ligne_incluse(passage, "CLIENT_ABSENT_CONTRAT", "Déplacement")]
    return [au_tarif(passage, "DEPLACEMENT_CLIENT_ABSENT", "Déplacement", "deplacement")]


REGLES_PAR_TYPE = {
    "depannage": (deplacement, main_oeuvre, pieces),
    "revisite": (deplacement_retour, main_oeuvre_retour, pieces),
    "controle_etancheite": (controle,),
    "visite_devis": (visite_offerte,),
}
MOTIFS_SANS_FACTURE = {
    "preventive": "Visite préventive : payée avec l'abonnement, jamais au passage.",
    "installation": "Installation : facturée d'après le devis signé, pas d'après la grille.",
}


def etablir_facture(passage: Passage) -> dict:
    motif = _motif_sans_calcul(passage)
    if motif:
        return _totaliser([], motif, [])
    regles = (absence,) if passage.statut == "client_absent" else REGLES_PAR_TYPE[passage.type]
    lignes = [produite for regle in regles for produite in regle(passage)]
    for numero, produite in enumerate(lignes, start=1):
        produite["id"] = numero
    return _totaliser(lignes, _motif_de_blocage(passage, lignes), _doutes(passage, lignes))


def _motif_sans_calcul(passage: Passage) -> str | None:
    if passage.statut in STATUTS_A_VENIR:
        return "Intervention pas encore terminée."
    if passage.statut == "annulee":
        return "Intervention annulée."
    return MOTIFS_SANS_FACTURE.get(passage.type)


def _motif_de_blocage(passage: Passage, lignes: list[dict]) -> str | None:
    if sum(produite["montant"] for produite in lignes) == 0:
        return f"Rien à facturer. {decrire(passage.contrat, passage.jour)}"
    if _main_oeuvre_facturee(lignes) and not duree_plausible(passage.duree_min):
        return "Durée absente ou impossible : confirmer les heures avant de facturer."
    return None


def _main_oeuvre_facturee(lignes: list[dict]) -> bool:
    return any(produite["regle"]["code"] in ("MO_HORS_CONTRAT", "MO_SOUS_CONTRAT") for produite in lignes)


def _doutes(passage: Passage, lignes: list[dict]) -> list[dict]:
    doutes = []
    if _main_oeuvre_facturee(lignes) and not duree_plausible(passage.duree_min):
        doutes.append(_doute("DUREE_INVALIDE", "Durée absente ou impossible, une heure minimum retenue."))
    if est_en_vigueur(passage.contrat, passage.jour) and passage.contrat.via == "client":
        doutes.append(_doute("MACHINE_NON_IDENTIFIEE",
                             "Machine non identifiée : vérifier qu'elle est rattachée au contrat du client."))
    if passage.statut == "client_absent" and passage.type != "depannage" and lignes[0]["montant"]:
        doutes.append(_doute("ABSENCE_HORS_DEPANNAGE",
                             "Les conditions prévoient le seul déplacement ; les factures passées comptent davantage."))
    if passage.statut == "client_absent" and passage.pieces:
        doutes.append(_doute("PIECE_SUR_ABSENCE",
                             "Pièce déclarée posée alors que le client est noté absent : elle n'est pas facturée."))
    if any(piece.quantite_supposee for piece in passage.pieces):
        doutes.append(_doute("QUANTITE_SUPPOSEE", "Quantité de pièce non écrite : une seule est comptée."))
    return doutes


def _doute(code: str, texte: str) -> dict:
    return {"code": code, "texte": texte}


def _totaliser(lignes: list[dict], motif: str | None, doutes: list[dict]) -> dict:
    total_ht = arrondir(sum(produite["montant"] for produite in lignes))
    tva = arrondir(total_ht * TAUX_TVA)
    return {"total_ht": total_ht, "tva": tva, "total_ttc": arrondir(total_ht + tva),
            "bloquee": motif is not None, "motif": motif, "a_verifier": doutes, "lignes": lignes}


def appliquer_corrections(facture: dict, corrections) -> dict:
    lignes = [dict(produite) for produite in facture["lignes"]]
    motif, doutes = facture["motif"], facture["a_verifier"]
    for correction in corrections:
        valeur = _valeur_corrigee(correction)
        for produite in filter(lambda candidate: _concerne(correction, candidate), lignes):
            produite["correction"] = {"champ": correction["champ"], "ancienne_valeur": produite[correction["champ"]],
                                      **{cle: correction.get(cle) for cle in ("raison", "auteur", "date")}}
            produite[correction["champ"]] = valeur
            produite["montant"] = arrondir(produite["quantite"] * produite["prix_unitaire"])
            if correction["champ"] == "quantite" and _main_oeuvre_facturee([produite]):
                doutes = [doute for doute in doutes if doute["code"] != "DUREE_INVALIDE"]
                motif = None
    return _totaliser(lignes, motif, doutes)


def _concerne(correction: dict, produite: dict) -> bool:
    """La source nomme la ligne du catalogue, donc la référence exacte : plusieurs pièces portent le même libellé."""
    return (correction["regle_code"], correction["regle_source"]) == (
        produite["regle"]["code"], produite["regle"]["source"])


def _valeur_corrigee(correction: dict) -> float:
    if correction["champ"] not in CHAMPS_CORRIGEABLES:
        raise ValueError(f"champ non corrigeable : {correction['champ']}")
    valeur = float(correction["valeur"])
    if valeur < 0:
        raise ValueError("une quantité ou un prix ne peut pas être négatif")
    return valeur
