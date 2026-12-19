"""Compare la lecture de 20 comptes rendus en parole libre aux réponses attendues.

Avec sa propre clé (appels payants, 20 lectures par passage) :
    LLM_PROVIDER=anthropic LLM_API_KEY=... LLM_MODEL=claude-sonnet-5-5 \\
        uv run --project backend python db/mesurer_dictee.py --passages 2
Sans ces variables, c'est le mode secours qui est mesuré, sans aucun appel.

La mesure à l'aveugle portait sur la révision 9c5b3b9. Pour la refaire sur ce code :
    git worktree add ../relais-9c5b3b9 9c5b3b9
    PYTHONPATH=../relais-9c5b3b9/backend uv run --project backend python db/mesurer_dictee.py
"""

import argparse
import csv
import json
import os
import time
from collections import Counter
from pathlib import Path
from statistics import median

from relais import ia, memoire
from relais.modele import ouvrir

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "backend/tests/donnees/neufs20.jsonl"
TOLERANCE_HEURES = 0.02
ESSAIS_DE_CONNEXION = 4
ACCEPTES = {"ok", "choix prévu"}


def lire_csv(chemin: str, separateur: str = ",") -> list[dict]:
    with (RACINE / "data" / chemin).open(encoding="utf-8-sig", newline="") as fichier:
        return list(csv.DictReader(fichier, delimiter=separateur))


def charger_machines() -> dict[str, dict]:
    parc = {ligne["equipement_id"]: ligne for ligne in lire_csv("parc/parc_equipements.csv")}
    bons = {ligne["N° bon"]: ligne["Matériel"] for ligne in lire_csv("interventions/interventions_lyon.csv", ";")}
    return {bon: {"id": machine, "type": parc[machine]["type"], "marque": parc[machine]["marque"]}
            for bon, machine in bons.items() if machine in parc}


def charger_catalogue() -> list[dict]:
    return [{"reference": p["ref"], "libelle": p["libelle"], "famille": p["ref"].split("-")[0], "marque": p["marque"]}
            for p in lire_csv("stock/catalogue_pieces.csv")]


def juger_pieces(attendues: list, recues: list) -> list[str]:
    """Une pièce attendue s'écrit [référence, quantité], ou [référence, quantité, "choix"] si la dictée est ambiguë."""
    if not attendues:
        return ["ok"] if not recues else ["EN TROP"]
    if not recues:
        return ["manquée"]
    reference, quantite, *ambigue = attendues[0]
    piece = next((p for p in recues if p.reference == reference), recues[0])
    verdicts = ["EN TROP"] if len(recues) > 1 else []
    if piece.reference is None:
        proposee = reference in [choix.reference for choix in piece.choix]
        verdicts.append(("choix prévu" if ambigue else "à choisir") if proposee else "absente des choix")
    elif piece.reference != reference:
        verdicts.append("FAUSSE référence " + piece.reference)
    if piece.quantite != quantite:
        verdicts.append(f"quantité {piece.quantite} au lieu de {quantite}")
    return verdicts or ["ok"]


def lire(texte: str, machine: dict, catalogue: list[dict], frequentes: list[str], totaux: Counter) -> tuple[ia.Ticket, float]:
    """Une coupure de connexion est rejouée, hors score et hors temps."""
    for _ in range(ESSAIS_DE_CONNEXION):
        debut = time.monotonic()
        ticket = ia.comprendre(texte, machine, catalogue, (), frequentes)
        duree = time.monotonic() - debut
        if ticket.mode == "ia" or "injoignable" not in (ticket.motif_secours or ""):
            break
        totaux["coupures de connexion rejouées"] += 1
    return ticket, duree


def comparer(bon: dict, ticket: ia.Ticket, totaux: Counter) -> list[str]:
    posees = juger_pieces(bon["pieces"], ticket.pieces)
    commandees = juger_pieces(bon["commander"], ticket.pieces_a_commander)
    totaux["fausses références"] += any(v.startswith("FAUSSE") for v in posees + commandees)
    totaux["pièces non posées facturées"] += "EN TROP" in posees
    heures, attendues = ticket.duree_heures, bon["heures"]
    justes = {
        "pièces posées": set(posees) <= ACCEPTES,
        "pièces à commander": set(commandees) <= ACCEPTES,
        "durée": heures == attendues if None in (heures, attendues) else abs(heures - attendues) <= TOLERANCE_HEURES,
        "résolu": ticket.resolu == bon["resolu"],
        "devis": bool(ticket.demande_devis) == (bon["devis"] == "oui"),
    }
    totaux.update(f"justes : {champ}" for champ, juste in justes.items() if juste)
    return [champ for champ, juste in justes.items() if not juste]


def mesurer(bons: list[dict], conn) -> None:
    machines, catalogue, totaux, durees = charger_machines(), charger_catalogue(), Counter(), []
    totaux.update({"fausses références": 0, "pièces non posées facturées": 0})
    for bon in bons:
        machine = machines[bon["id"]]
        ticket, duree = lire(bon["texte"], machine, catalogue, memoire.references_frequentes(conn, machine), totaux)
        durees.append(duree)
        totaux[f"lus en mode {ticket.mode}"] += 1
        if erreurs := comparer(bon, ticket, totaux):
            print(f"  {bon['id']} : {', '.join(erreurs)}")
        else:
            totaux["comptes rendus sans erreur"] += 1
    for libelle, nombre in sorted(totaux.items()):
        print(f"{libelle} : {nombre}")
    print(f"secondes : {median(durees):.1f} en médiane, {max(durees):.1f} au plus")


def main() -> None:
    arguments = argparse.ArgumentParser(description="Mesure la lecture des 20 comptes rendus")
    arguments.add_argument("--passages", type=int, default=1)
    passages = arguments.parse_args().passages
    bons = [json.loads(ligne) for ligne in CORPUS.read_text(encoding="utf-8").splitlines()]
    conn = ouvrir(str(RACINE / "db/relais.sqlite"))
    for passage in range(1, passages + 1):
        print(f"== Passage {passage}, {os.environ.get('LLM_MODEL') or 'mode secours'}, {len(bons)} comptes rendus")
        mesurer(bons, conn)


if __name__ == "__main__":
    main()
