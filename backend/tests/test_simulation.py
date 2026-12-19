"""« Et avec un autre contrat ? » : la même intervention sous chaque formule, sur la vraie base."""

import os
import sqlite3

import pytest
from test_api import client, confirmer  # noqa: F401

from relais import memoire

PLAN = "PLAN-2026-0182"
ORDRE = [None, "Essentiel", "Confort", "Premium"]


def pompe():
    """La pompe au prix cité par l'auteur de l'idée, retrouvée au catalogue."""
    with memoire.lecture() as conn:
        return dict(conn.execute("SELECT * FROM catalogue_piece WHERE libelle LIKE '%pompe%' AND prix_vente = 126.01").fetchone())


def poser_la_pompe(client):
    piece = pompe()
    dossier = confirmer(client, f"Pompe remplacée, référence {piece['reference']}, une heure sur place, ça marche.", PLAN)
    assert [p["reference"] for p in dossier["ticket"]["pieces"]] == [piece["reference"]]
    assert dossier["ticket"]["duree_heures"] == 1
    return dossier


def simuler(client, dossier_id=PLAN):
    reponse = client.get(f"/api/dossiers/{dossier_id}/simulation")
    assert reponse.status_code == 200, reponse.text
    return reponse.json()["variantes"]


def test_la_meme_pompe_sous_chaque_contrat(client):
    poser_la_pompe(client)
    variantes = simuler(client)
    assert [v["formule"] for v in variantes] == ORDRE
    assert [v["total_ht"] for v in variantes] == pytest.approx([281.01, 212.01, 126.01, 0])
    assert variantes[-1]["nom"] == "Contrat Premium du client"


def test_chaque_ligne_cite_sa_clause_et_le_total_est_leur_somme(client):
    poser_la_pompe(client)
    for variante in simuler(client):
        assert len(variante["lignes"]) == 3
        assert all("documents/" in ligne["regle"]["source"] for ligne in variante["lignes"])
        assert sum(ligne["montant"] for ligne in variante["lignes"]) == pytest.approx(variante["total_ht"])


def test_le_contrat_reel_garde_la_facture_affichee_et_les_autres_ne_le_citent_pas(client):
    dossier = poser_la_pompe(client)
    reelles = [v for v in simuler(client) if v["actuelle"]]
    assert len(reelles) == 1
    assert reelles[0]["formule"] == dossier["contrat"]["formule"]
    assert reelles[0]["lignes"] == dossier["facture_preparee"]["lignes"]
    assert all("CT-LY-1427" not in ligne["regle"]["texte"]
               for v in simuler(client) if not v["actuelle"] for ligne in v["lignes"])


def test_rien_n_est_enregistre(client):
    poser_la_pompe(client)

    def contenu():
        conn = sqlite3.connect(os.environ["RELAIS_DB"])
        try:
            return list(conn.iterdump())
        finally:
            conn.close()

    avant = contenu()
    simuler(client)
    assert contenu() == avant


def test_des_heures_corrigees_valent_sous_tout_contrat(client):
    """Une quantité corrigée sur la facture affichée est reportée sur la même ligne des autres variantes."""
    dossier = poser_la_pompe(client)
    numero = next(x["id"] for x in dossier["facture_preparee"]["lignes"] if x["reference"])
    reponse = client.post(f"/api/dossiers/{PLAN}/facture/corriger", json={
        "auteur": "Comptabilité", "ligne_id": numero, "champ": "quantite", "valeur": 2, "raison": "Deux pompes posées"})
    assert reponse.status_code == 200, reponse.text
    assert [v["total_ht"] for v in simuler(client)] == pytest.approx([407.02, 338.02, 252.02, 0])


def test_dossier_planifie_sans_compte_rendu(client):
    variantes = simuler(client)
    assert [v["formule"] for v in variantes] == ORDRE
    assert all(v["lignes"] == [] and v["motif"] for v in variantes)


def test_un_contrat_echu_laisse_sans_contrat_comme_cas_reel(client):
    with memoire.lecture() as conn:
        bon = conn.execute(
            """SELECT i.id FROM intervention i JOIN contrat c ON c.id = i.contrat_id
               WHERE i.type = 'depannage' AND i.statut = 'terminee' AND c.date_fin < i.date_intervention LIMIT 1""").fetchone()
    if bon is None:
        pytest.skip("aucun bon rattaché à un contrat échu dans la base")
    assert [v["formule"] for v in simuler(client, bon["id"]) if v["actuelle"]] == [None]


def test_dossier_inconnu(client):
    assert client.get("/api/dossiers/INCONNU/simulation").status_code == 404
