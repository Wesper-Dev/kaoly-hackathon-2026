"""Un passage chez un client, avec tout ce que les règles ont besoin de savoir, et sa lecture en base."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Tarif:
    montant: float
    source: str


@dataclass(frozen=True)
class PiecePosee:
    reference: str
    libelle: str
    quantite: float
    prix_unitaire: float
    source: str
    extrait: str | None = None
    quantite_supposee: bool = False


@dataclass(frozen=True)
class ContratApplicable:
    id: str
    formule: str
    debut: date
    fin: date | None
    source: str
    via: str
    inclus: dict[str, bool]
    source_formule: str


@dataclass(frozen=True)
class Passage:
    id: str
    agence: str
    type: str
    statut: str
    jour: date
    duree_min: float | None
    contrat: ContratApplicable | None
    tarifs: dict[str, Tarif]
    pieces: tuple[PiecePosee, ...]


def lire_passage(conn, dossier_id: str) -> Passage:
    ligne = conn.execute("SELECT * FROM intervention WHERE id = ?", (dossier_id,)).fetchone()
    if ligne is None:
        raise LookupError(f"dossier inconnu : {dossier_id}")
    return Passage(
        id=ligne["id"], agence=ligne["agence"], type=ligne["type"], statut=ligne["statut"],
        jour=date.fromisoformat(ligne["date_intervention"]), duree_min=ligne["duree_min"],
        contrat=lire_contrat(conn, ligne["contrat_id"], ligne["contrat_via"]),
        tarifs=lire_tarifs(conn, ligne["agence"]),
        pieces=lire_pieces(conn, dossier_id),
    )


def est_facture_conforme(conn, dossier_id: str) -> bool:
    """Facture déjà émise et jugée conforme, sans compte rendu ni correction depuis dans ce dossier."""
    return conn.execute("SELECT etat FROM intervention WHERE id = ?", (dossier_id,)).fetchone()["etat"] == "facture"


def lire_contrat(conn, contrat_id: str | None, via: str | None) -> ContratApplicable | None:
    if contrat_id is None:
        return None
    ligne = conn.execute(
        """SELECT c.*, f.deplacement, f.main_oeuvre, f.pieces, f.controle, f.source AS source_formule
           FROM contrat c JOIN formule_contrat f ON f.formule = c.formule WHERE c.id = ?""",
        (contrat_id,),
    ).fetchone()
    return ContratApplicable(
        id=ligne["id"], formule=ligne["formule"], debut=date.fromisoformat(ligne["date_debut"]),
        fin=date.fromisoformat(ligne["date_fin"]) if ligne["date_fin"] else None,
        source=f"{ligne['fichier_source']}, ligne {ligne['ligne_source']}", via=via,
        inclus={cle: bool(ligne[cle]) for cle in ("deplacement", "main_oeuvre", "pieces", "controle")},
        source_formule=ligne["source_formule"],
    )


def lire_tarifs(conn, agence: str) -> dict[str, Tarif]:
    lignes = conn.execute("SELECT prestation, montant, source FROM tarif WHERE agence = ?", (agence,))
    return {ligne["prestation"]: Tarif(ligne["montant"], ligne["source"]) for ligne in lignes}


def lire_pieces(conn, dossier_id: str) -> tuple[PiecePosee, ...]:
    lignes = conn.execute(
        """SELECT p.reference, p.quantite, p.extrait, p.provenance, c.libelle, c.prix_vente,
                  c.fichier_source, c.ligne_source
           FROM piece_posee p JOIN catalogue_piece c ON c.reference = p.reference
           WHERE p.intervention_id = ? ORDER BY p.id""",
        (dossier_id,),
    )
    return tuple(
        PiecePosee(ligne["reference"], ligne["libelle"], ligne["quantite"], ligne["prix_vente"],
                   source_catalogue(ligne), ligne["extrait"], ligne["provenance"] == "compte_rendu")
        for ligne in lignes
    )


def piece_au_catalogue(conn, reference: str, quantite: float | None, extrait: str | None) -> PiecePosee:
    ligne = conn.execute("SELECT * FROM catalogue_piece WHERE reference = ?", (reference,)).fetchone()
    if ligne is None:
        raise ValueError(f"pièce absente du catalogue : {reference}")
    return PiecePosee(reference, ligne["libelle"], 1 if quantite is None else quantite, ligne["prix_vente"],
                      source_catalogue(ligne), extrait, quantite is None)


def source_catalogue(ligne) -> str:
    return f"{ligne['fichier_source']}, ligne {ligne['ligne_source']}"
