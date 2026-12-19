"""Rejeu d'un mois clos : partir des interventions, recalculer, comparer aux factures émises."""

import json
from dataclasses import asdict, dataclass, replace
from datetime import date, timedelta

from relais.connecteurs.rapprochement import DELAI_MAXIMUM_JOURS
from relais.modele import BASE_DE_DEPART, ouvrir
from relais.passage import Passage, lire_passage
from relais.regles.contrat import est_en_vigueur
from relais.regles.facture import MOTIFS_SANS_FACTURE, etablir_facture
from relais.regles.tarif import arrondir

TOLERANCE_EUROS = 1
DELAI_DE_CLOTURE = timedelta(weeks=6)
DOUTES_A_REVOIR = {"DUREE_INVALIDE", "MACHINE_NON_IDENTIFIEE", "ABSENCE_HORS_DEPANNAGE"}
EXEMPLES_PAR_CLASSE = 5
TYPE_HORS_CONTRAT = "controle_etancheite"  # Exclu de l'offre Relais, docs/CONTRAT.md § 2.
AGENCES = ("idf", "lyon")
CLASSES = ("juste", "oublie", "a_tort", "a_revoir")
LIBELLES = {"juste": "juste", "oublie": "écart potentiel", "a_tort": "facturé à tort", "a_revoir": "à revoir",
            "exclus": "hors calcul"}


@dataclass(frozen=True)
class FactureEmise:
    numero: str
    montant: float
    rapprochement: str
    ecart_rapprochement: float | None


@dataclass(frozen=True)
class Classement:
    classement: str
    motif: str
    euros: float = 0.0


def proches(a: float, b: float) -> bool:
    return abs(a - b) <= TOLERANCE_EUROS


def classer(du: float, du_saisi: float, hors_contrat: float, facture: FactureEmise | None, clos: bool) -> Classement:
    """du : montant calculé ; du_saisi : sans les pièces seulement écrites ; hors_contrat : contrat ignoré."""
    if facture is None:
        return _classer_sans_facture(du, clos)
    if facture.rapprochement != "reference" and facture.ecart_rapprochement > TOLERANCE_EUROS:
        return Classement("a_revoir", "facture sans référence, rapprochée avec un écart", facture.montant)
    if proches(facture.montant, du):
        return Classement("juste", "facture égale au calcul", facture.montant)
    if du > du_saisi and proches(facture.montant, du_saisi):
        return Classement("oublie", "écart potentiel : pièce écrite sur le bon, absente du total facturé",
                          arrondir(du - facture.montant))
    if facture.montant > du and proches(facture.montant, hors_contrat):
        return Classement("a_tort", "facturé comme hors contrat, client sous contrat", arrondir(facture.montant - du))
    return Classement("a_revoir", "montant émis inexpliqué", facture.montant)


def _classer_sans_facture(du: float, clos: bool) -> Classement:
    if du == 0:
        return Classement("exclus", "rien_a_facturer")
    if not clos:
        return Classement("exclus", "retard_normal")
    return Classement("oublie", "écart potentiel : aucune facture retrouvée", du)


def _date_export(conn) -> date:
    return date.fromisoformat(conn.execute("SELECT valeur FROM meta WHERE cle = 'date_export'").fetchone()[0])


def douze_derniers_mois(conn) -> list[str]:
    export = _date_export(conn)
    rangs = range(export.year * 12 + export.month - 13, export.year * 12 + export.month - 1)
    return [f"{rang // 12}-{rang % 12 + 1:02d}" for rang in rangs]


def rejouer_bons(conn, agence: str, mois: str) -> list[dict]:
    """Tous les bons du mois avec leur verdict, y compris les exclus."""
    export = _date_export(conn)
    return [_rejouer_bon(conn, ligne, export) for ligne in _interventions_faites(conn, agence, mois)]


def rejouer_mois(conn, agence: str, mois: str) -> dict:
    bons = rejouer_bons(conn, agence, mois)
    retenus = [bon for bon in bons if bon["classement"] != "exclus"]
    return {
        "agence": agence, "mois": mois, "total": len(bons), "exclus": _compter_exclus(bons),
        **{classe: len(_de_classe(bons, classe)) for classe in CLASSES},
        "oublie_quantite_supposee": len([bon for bon in _de_classe(bons, "oublie") if bon["part_supposee"]]),
        **_par_perimetre(_de_classe(bons, "oublie")),
        "euros": _euros(bons), "couverture": _couverture(bons),
        "justesse": _justesse(retenus, "montant_du_saisi"),
        "justesse_avec_pieces_retrouvees": _justesse(retenus, "montant_du"),
        "faux_positifs_ecartes": _resumer_faux_positifs(bons), "exemples": _exemples(bons), "bons": retenus,
    }


def _interventions_faites(conn, agence: str, mois: str):
    return conn.execute(
        """SELECT i.id, i.compte_rendu, c.nom AS client, f.numero, f.montant_ht, f.date_facture, f.rapprochement,
                  f.ecart_rapprochement
           FROM intervention i JOIN client c ON c.id = i.client_id LEFT JOIN facture f ON f.intervention_id = i.id
           WHERE i.agence = ? AND i.date_intervention LIKE ? || '-%' AND i.statut IN ('terminee', 'client_absent')
           ORDER BY i.id""",
        (agence, mois),
    ).fetchall()


def _rejouer_bon(conn, ligne, export: date) -> dict:
    passage = lire_passage(conn, ligne["id"])
    facture = FactureEmise(ligne["numero"], ligne["montant_ht"], ligne["rapprochement"],
                           ligne["ecart_rapprochement"]) if ligne["numero"] else None
    calcul = etablir_facture(passage)
    doutes = [doute["texte"] for doute in calcul["a_verifier"] if doute["code"] in DOUTES_A_REVOIR]
    saisi = etablir_facture(_sans_pieces_ecrites(passage))
    du, du_saisi = calcul["total_ht"], saisi["total_ht"]
    clos = export - passage.jour > DELAI_DE_CLOTURE
    piste = _classer_passage(conn, passage, du, du_saisi, facture, clos)
    resultat = Classement("a_revoir", doutes[0], facture.montant if facture else du) if doutes else piste
    return {
        "id": passage.id, "client": ligne["client"], "type": passage.type, "date": passage.jour.isoformat(),
        "classement": resultat.classement, "motif": resultat.motif, "ecart": resultat.euros, "montant_du": du,
        "montant_du_saisi": du_saisi, "part_supposee": arrondir(du - du_saisi), "piste": asdict(piste),
        "montant_facture": facture.montant if facture else None,
        "facture": facture.numero if facture else None, "date_facture": ligne["date_facture"],
        "pieces_dues": _pieces_dues(calcul), "pieces_dues_saisies": _pieces_dues(saisi),
        "rapprochement": facture.rapprochement if facture else None, "calculable": not doutes, "clos": clos,
        "sous_contrat": est_en_vigueur(passage.contrat, passage.jour), "compte_rendu": ligne["compte_rendu"],
    }


def _classer_passage(conn, passage: Passage, du: float, du_saisi: float, facture: FactureEmise | None,
                     clos: bool) -> Classement:
    """Classement avant de tenir compte des doutes ; pour un bon douteux, ce n'est qu'une piste."""
    if passage.type in MOTIFS_SANS_FACTURE and facture is None:
        return Classement("exclus", passage.type)
    resultat = classer(du, du_saisi, _hors_contrat(passage), facture, clos)
    if resultat.classement == "oublie" and facture is None and _facture_concurrente(conn, passage, du):
        return Classement("a_revoir", "une facture sans référence du même montant, attribuée à un autre bon", du)
    return resultat


def _facture_concurrente(conn, passage: Passage, du: float) -> bool:
    """Une facture sans référence, même client et même montant, aurait pu être celle de ce bon."""
    limite = passage.jour + timedelta(days=DELAI_MAXIMUM_JOURS)
    return conn.execute(
        """SELECT 1 FROM intervention voisin JOIN facture f ON f.intervention_id = voisin.id
           WHERE voisin.client_id = (SELECT client_id FROM intervention WHERE id = ?)
             AND f.rapprochement = 'client_date_montant' AND abs(f.montant_ht - ?) <= ?
             AND f.date_facture BETWEEN ? AND ?""",
        (passage.id, du, TOLERANCE_EUROS, passage.jour.isoformat(), limite.isoformat()),
    ).fetchone() is not None


def _pieces_dues(calcul: dict) -> int:
    """Références facturables : une pièce incluse au contrat ne compte pas."""
    return sum(ligne["reference"] is not None and ligne["montant"] > 0 for ligne in calcul["lignes"])


def _sans_pieces_ecrites(passage: Passage) -> Passage:
    return replace(passage, pieces=tuple(piece for piece in passage.pieces if not piece.quantite_supposee))


def _hors_contrat(passage: Passage) -> float:
    return etablir_facture(replace(_sans_pieces_ecrites(passage), contrat=None))["total_ht"]


def _de_classe(bons: list[dict], classe: str) -> list[dict]:
    return [bon for bon in bons if bon["classement"] == classe]


def _compter_exclus(bons: list[dict]) -> dict[str, int]:
    motifs = [bon["motif"] for bon in _de_classe(bons, "exclus")]
    return {motif: motifs.count(motif) for motif in sorted(set(motifs))}


def _euros(bons: list[dict]) -> dict[str, float]:
    oublies = _de_classe(bons, "oublie")
    sommes = {classe: _somme(_de_classe(bons, classe)) for classe in CLASSES}
    supposee = arrondir(sum(bon["part_supposee"] for bon in oublies))
    return sommes | {
        "oublie_quantite_ecrite": arrondir(sommes["oublie"] - supposee), "oublie_quantite_supposee": supposee,
        "oublie_bons": _somme([bon for bon in oublies if bon["facture"] is None]),
        "oublie_pieces": _somme([bon for bon in oublies if bon["facture"]]),
    }


def _par_perimetre(ecarts: list[dict]) -> dict[str, dict]:
    """Écarts potentiels, selon que le contrat de Relais couvre ou non ce type de passage."""
    perimetres = {"hors_contrat": [bon for bon in ecarts if bon["type"] == TYPE_HORS_CONTRAT],
                  "au_contrat": [bon for bon in ecarts if bon["type"] != TYPE_HORS_CONTRAT]}
    return {cle: {"nombre": len(bons), "montant": _somme(bons)} for cle, bons in perimetres.items()}


def _somme(bons: list[dict]) -> float:
    return arrondir(sum(bon["ecart"] for bon in bons))


def _couverture(bons: list[dict]) -> dict:
    """Part des bons relevant de la grille que le moteur calcule sans demander de revue."""
    concernes = [bon for bon in bons if bon["type"] not in MOTIFS_SANS_FACTURE]
    return _taux([bon["calculable"] for bon in concernes])


def _justesse(bons: list[dict], calcul: str) -> dict:
    """Accord à 1 € près. Factures à référence seulement : les autres sont choisies par montant."""
    compares = [bon for bon in bons if bon["calculable"] and bon["rapprochement"] == "reference"]
    return {
        cle: _taux([proches(bon["montant_facture"], bon[calcul]) for bon in compares
                    if bon["sous_contrat"] in contrats])
        for cle, contrats in (("ensemble", (True, False)), ("hors_contrat", (False,)), ("sous_contrat", (True,)))
    }


def _taux(verdicts: list[bool]) -> dict:
    return {"nombre": sum(verdicts), "sur": len(verdicts),
            "taux": round(sum(verdicts) / len(verdicts), 4) if verdicts else None}


def _faux_positifs(bons: list[dict]) -> list[dict]:
    """Bons que la seule jointure par référence aurait déclarés oubliés, et dont une facture plausible existe."""
    return [bon for bon in _de_classe(bons, "juste") if bon["rapprochement"] != "reference"]


def _resumer_faux_positifs(bons: list[dict]) -> dict:
    ecartes = _faux_positifs(bons)
    return {"nombre": len(ecartes), "euros": _somme(ecartes)}


def _exemples(bons: list[dict]) -> list[dict]:
    ecartes = [bon | {"classement": "faux_positif_ecarte",
                      "motif": "facture sans référence de bon, rapprochée par client, date et montant"}
               for bon in _faux_positifs(bons)]
    familles = [_de_classe(bons, classe) for classe in ("oublie", "a_tort", "a_revoir")] + [ecartes]
    return [bon for famille in familles
            for bon in sorted(famille, key=lambda bon: (-bon["ecart"], bon["id"]))[:EXEMPLES_PAR_CLASSE]]


def calculer_trop_factures(conn) -> list[dict]:
    """Clients sous contrat facturés comme hors contrat, facture non réglée. Le plus grand écart d'abord."""
    impayees = {ligne["numero"] for ligne in conn.execute("SELECT numero FROM facture WHERE date_reglement IS NULL")}
    bons = [bon | {"agence": agence} for agence in AGENCES for mois in douze_derniers_mois(conn)
            for bon in rejouer_bons(conn, agence, mois) if bon["classement"] == "a_tort" and bon["facture"] in impayees]
    champs = ("id", "agence", "client", "date", "facture", "date_facture", "montant_facture", "montant_du", "ecart")
    return [{cle: bon[cle] for cle in champs} for bon in sorted(bons, key=lambda bon: (-bon["ecart"], bon["id"]))]


def lire_precalcul(cle: str) -> dict | list:
    """Résultat écrit par db/build_db.py : quelques secondes de calcul épargnées à un petit serveur."""
    conn = ouvrir(str(BASE_DE_DEPART))
    contenu = conn.execute("SELECT contenu FROM precalcul WHERE cle = ?", (cle,)).fetchone()["contenu"]
    conn.close()
    return json.loads(contenu)
