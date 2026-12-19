"""Et avec un autre contrat ? La même intervention recalculée avec chaque formule, sans rien enregistrer."""

from dataclasses import replace

from fastapi import APIRouter

from relais import memoire
from relais.passage import ContratApplicable, Passage, lire_passage
from relais.regles import _appliquer_ticket
from relais.regles.contrat import est_en_vigueur
from relais.regles.facture import appliquer_corrections, etablir_facture

PRESTATIONS = ("deplacement", "main_oeuvre", "pieces", "controle")

routeur = APIRouter(prefix="/api", tags=["simulation"])


@routeur.get("/dossiers/{dossier_id}/simulation")
def simuler(dossier_id: str):
    with memoire.lecture() as conn:
        memoire.exiger_dossier(conn, dossier_id)
        return {"dossier": dossier_id, "variantes": simuler_contrats(conn, dossier_id)}


def simuler_contrats(conn, dossier_id: str) -> list[dict]:
    """Le contrat réel du dossier garde sa facture affichée ; les autres variantes sont calculées à côté."""
    passage, ticket = lire_passage(conn, dossier_id), memoire.lire_ticket(conn, dossier_id)
    if ticket:
        passage = _appliquer_ticket(conn, passage, ticket)
    reelle = passage.contrat.formule if est_en_vigueur(passage.contrat, passage.jour) else None
    quantites = _quantites_corrigees(conn, passage)
    variantes = []
    for contrat in (None, *_contrats_simules(conn, passage)):
        formule = contrat and contrat.formule
        facture = (memoire.lire_facture(conn, dossier_id) if formule == reelle
                   else _calculer(conn, replace(passage, contrat=contrat), quantites))
        variantes.append({
            "formule": formule, "nom": f"Contrat {formule} du client" if formule else "Sans contrat",
            "actuelle": formule == reelle,
            **{cle: facture[cle] for cle in ("total_ht", "tva", "total_ttc", "motif", "a_verifier", "lignes")},
        })
    return variantes


def _contrats_simules(conn, passage: Passage) -> list[ContratApplicable]:
    """Un contrat fictif par formule, de la moins à la plus couvrante ; il ne cite jamais le contrat réel."""
    formules = conn.execute(
        "SELECT * FROM formule_contrat ORDER BY deplacement + main_oeuvre + pieces + controle, formule").fetchall()
    return [ContratApplicable(id="simulé", formule=f["formule"], debut=passage.jour, fin=None, source="", via="simulation",
                              inclus={cle: bool(f[cle]) for cle in PRESTATIONS}, source_formule=f["source"])
            for f in formules]


def _quantites_corrigees(conn, passage: Passage) -> dict[int, dict]:
    """Corrections de quantité du dossier, par numéro de ligne : des heures corrigées valent sous tout contrat."""
    facture = etablir_facture(passage)
    numeros = {(x["regle"]["code"], x["regle"]["source"]): x["id"] for x in facture["lignes"]}
    return {numeros[c["regle_code"], c["regle_source"]]: c
            for c in memoire.corrections_applicables(conn, passage.id, facture) if c["champ"] == "quantite"}


def _calculer(conn, passage: Passage, quantites: dict[int, dict]) -> dict:
    facture = etablir_facture(passage)
    prix = [c for c in memoire.corrections_applicables(conn, passage.id, facture) if c["champ"] == "prix_unitaire"]
    reportees = [quantites[x["id"]] | {"regle_code": x["regle"]["code"], "regle_source": x["regle"]["source"]}
                 for x in facture["lignes"] if x["id"] in quantites]
    return appliquer_corrections(facture, prix + reportees)
