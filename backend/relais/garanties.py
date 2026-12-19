"""Garanties constructeur : pièces posées sur une machine encore garantie, sans demande déposée au fabricant.

Lecture seule, au jour de l'export. Une pièce compte si elle est de la marque de la machine : les consommables, que
le mémo des achats exclut, n'ont pas de marque au catalogue. Relais prépare la demande, une personne l'envoie.
"""

from datetime import date, timedelta

from fastapi import APIRouter

from relais import memoire
from relais.regles.tarif import arrondir

routeur = APIRouter(prefix="/api", tags=["garanties constructeur"])

# Douze mois avant l'export ; la garantie court depuis la mise en service de la machine.
PIECES_SOUS_GARANTIE = """
SELECT i.id AS dossier, i.agence, c.nom AS client, i.date_intervention AS posee_le, i.symptome, p.provenance,
       p.reference, p.quantite, k.libelle, k.prix_achat, m.id AS machine_id, m.type AS machine, m.modele,
       m.date_mise_en_service AS mise_en_service, n.numero_serie, g.fabricant, g.demarche,
       date(m.date_mise_en_service, '+' || g.duree_mois || ' months') AS fin_garantie,
       EXISTS (SELECT 1 FROM demande_garantie d WHERE d.intervention_id = i.id AND d.reference = p.reference) AS demandee
FROM piece_posee p
JOIN intervention i ON i.id = p.intervention_id
JOIN client c ON c.id = i.client_id
JOIN machine m ON m.id = i.machine_id
LEFT JOIN plaque_machine n ON n.machine_id = m.id
JOIN catalogue_piece k ON k.reference = p.reference AND k.marque = m.marque
JOIN garantie_fabricant g ON g.fabricant = m.marque
WHERE i.statut = 'terminee' AND i.date_intervention >= date(:export, '-12 months')
  AND i.date_intervention >= m.date_mise_en_service AND i.date_intervention < fin_garantie
ORDER BY i.date_intervention, i.id, p.id
"""


@routeur.get("/garanties")
def montrer_garanties():
    with memoire.lecture() as conn:
        return lire_garanties(conn)


def lire_garanties(conn) -> dict:
    meta = dict(conn.execute("SELECT cle, valeur FROM meta").fetchall())
    export = date.fromisoformat(meta["date_export"])
    regle = {"delai_jours": int(meta["garantie_delai_jours"]), "forfait": float(meta["garantie_forfait"]),
             "source": meta["garantie_source"]}
    pieces = [_preparer(ligne, regle, export) for ligne in conn.execute(PIECES_SOUS_GARANTIE, {"export": export.isoformat()})]
    saisies = [piece for piece in pieces if piece["provenance"] == "saisie"]
    non_reclamees = [piece for piece in saisies if not piece["demandee"]]
    reclamables = [piece for piece in non_reclamees if piece["jours_restants"] >= 0]
    return {
        "date": export.isoformat(),
        "regle": regle,
        "reclamables": _totaliser(reclamables),
        "douze_mois": {"eligibles": len(saisies), "non_reclamees": _totaliser(non_reclamees)},
        "acceptation": _mesurer_acceptation(conn),
        "pieces": reclamables,
        "a_confirmer": [piece for piece in pieces if piece["provenance"] == "compte_rendu" and not piece["demandee"]
                        and piece["jours_restants"] >= 0],
    }


def _preparer(ligne, regle: dict, export: date) -> dict:
    limite = date.fromisoformat(ligne["posee_le"]) + timedelta(days=regle["delai_jours"])
    piece = dict(ligne) | {
        "demandee": bool(ligne["demandee"]),
        "montant": arrondir(ligne["quantite"] * ligne["prix_achat"] + regle["forfait"]),
        "limite": limite.isoformat(),
        "jours_restants": (limite - export).days,
    }
    return piece | {"texte": _rediger(piece, regle)}


def _totaliser(pieces: list[dict]) -> dict:
    return {"nombre": len(pieces), "montant": arrondir(sum(piece["montant"] for piece in pieces))}


def _mesurer_acceptation(conn) -> dict:
    """Les demandes tardives sont refusées d'office : elles ne disent rien des chances d'une demande à temps."""
    statuts = dict(conn.execute("SELECT statut, COUNT(*) FROM demande_garantie GROUP BY statut").fetchall())
    acceptees = statuts.get("acceptée", 0)
    tranchees = acceptees + statuts.get("refusée", 0)
    return {"acceptees": acceptees, "tranchees": tranchees,
            "taux": round(acceptees / tranchees, 4) if tranchees else None,
            "hors_delai": statuts.get("refusée (hors délai)", 0), "en_attente": statuts.get("en attente", 0)}


def _rediger(piece: dict, regle: dict) -> str:
    """Le client final n'est pas nommé ; ce que les exports ne disent pas reste à compléter."""
    return f"""Objet : demande de garantie {piece["fabricant"]}, pièce {piece["reference"]}, bon {piece["dossier"]}

Bonjour,

Nous demandons la prise en charge sous garantie de la pièce suivante :

- Pièce remplacée : {piece["libelle"]} (référence {piece["reference"]}), quantité {piece["quantite"]:g}
- Date du remplacement : {_jour(piece["posee_le"])}
- Machine : {piece["machine"]} {piece["fabricant"]}, modèle {piece["modele"] or "à compléter"}
- Mise en service : {_jour(piece["mise_en_service"])}, garantie jusqu'au {_jour(piece["fin_garantie"])}
- Numéro de série : {piece["numero_serie"] or "à compléter"}
- Panne signalée : {piece["symptome"] or "à compléter"}

Montant demandé par avoir : {_euros(piece["montant"])} HT, soit {_euros(piece["quantite"] * piece["prix_achat"])} de prix d'achat et {_euros(regle["forfait"])} de forfait main-d'œuvre.

Cordialement,
Service achats, Brévane Froid & Cuisine"""


def _jour(iso: str) -> str:
    return f"{date.fromisoformat(iso):%d/%m/%Y}"


def _euros(montant: float) -> str:
    return f"{montant:,.2f} €".replace(",", " ").replace(".", ",")
