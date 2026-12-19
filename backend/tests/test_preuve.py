"""Rejeu d'un mois clos : le classement, puis les totaux sur les vraies données."""

import pytest
from relais.modele import ouvrir
from relais.preuve import FactureEmise, classer, rejouer_mois

MOIS = "2026-04"


@pytest.fixture(scope="module")
def preuve():
    conn = ouvrir()
    yield rejouer_mois(conn, "lyon", MOIS)
    conn.close()


def emise(montant, rapprochement="reference", ecart=0.0):
    return FactureEmise("F1", montant, rapprochement, ecart)


@pytest.mark.parametrize("du, du_saisi, hors_contrat, facture, attendu", [
    (155, 155, 155, emise(155.4), "juste"),
    (1244.52, 86, 86, emise(86), "oublie"),
    (155, 155, 155, None, "oublie"),
    (0, 0, 155, emise(155), "a_tort"),
    (155, 155, 155, emise(120), "a_revoir"),
    (155, 155, 155, emise(155, "client_date_montant", 40.0), "a_revoir"),
    (0, 0, 155, None, "exclus"),
])
def test_classement(du, du_saisi, hors_contrat, facture, attendu):
    assert classer(du, du_saisi, hors_contrat, facture, clos=True).classement == attendu


def test_un_bon_recent_sans_facture_est_un_retard_normal():
    assert classer(155, 155, 155, None, clos=False).classement == "exclus"


def test_aucun_oubli_explicable_par_une_facture_sans_reference(preuve):
    conn = ouvrir()
    oublies = [bon for bon in preuve["bons"] if bon["classement"] == "oublie" and bon["facture"] is None]
    assert oublies
    for bon in oublies:
        concurrentes = conn.execute(
            """SELECT f.numero FROM intervention oublie JOIN facture f ON f.client_id = oublie.client_id
               WHERE oublie.id = ? AND f.rapprochement = 'client_date_montant' AND abs(f.montant_ht - ?) <= 1
                 AND julianday(f.date_facture) - julianday(oublie.date_intervention) BETWEEN 0 AND 75""",
            (bon["id"], bon["montant_du"])).fetchall()
        assert concurrentes == [], bon["id"]


def test_chaque_bon_est_classe_une_seule_fois(preuve):
    classes = sum(preuve[cle] for cle in ("juste", "oublie", "a_tort", "a_revoir"))
    assert classes + sum(preuve["exclus"].values()) == preuve["total"]


def test_le_rejeu_part_des_interventions(preuve):
    conn = ouvrir()
    attendu = conn.execute("""SELECT count(*) FROM intervention WHERE agence = 'lyon'
        AND statut IN ('terminee', 'client_absent') AND substr(date_intervention, 1, 7) = ?""", (MOIS,)).fetchone()[0]
    assert preuve["total"] == attendu


def test_couverture_et_justesse_sont_separees(preuve):
    assert 0 < preuve["couverture"]["taux"] <= 1
    assert preuve["justesse"]["hors_contrat"]["taux"] > 0.95


def test_un_faux_positif_ecarte_est_montre(preuve):
    ecartes = [e for e in preuve["exemples"] if e["classement"] == "faux_positif_ecarte"]
    assert ecartes and all(abs(e["montant_du"] - e["montant_facture"]) <= 1 for e in ecartes)


def test_la_facture_a_tort_connue_est_retrouvee(preuve):
    assert "LY26-1260" in [bon["id"] for bon in preuve["bons"] if bon["classement"] == "a_tort"]


def test_les_quantites_supposees_sont_comptees_a_part(preuve):
    euros = preuve["euros"]
    assert euros["oublie_quantite_ecrite"] + euros["oublie_quantite_supposee"] == pytest.approx(euros["oublie"])
    assert euros["oublie_quantite_supposee"] == pytest.approx(5751.73)
    assert preuve["oublie_quantite_supposee"] == 35


def test_les_controles_hors_du_contrat_sont_comptes_a_part(preuve):
    assert preuve["hors_contrat"] == {"nombre": 2, "montant": 270.0}
    assert preuve["au_contrat"] == {"nombre": 52, "montant": 8988.87}
    assert (preuve["oublie"], preuve["euros"]["oublie"]) == (54, 9258.87)


def test_un_ecart_est_potentiel_jamais_certain(preuve):
    motifs = {bon["motif"] for bon in preuve["bons"] if bon["classement"] == "oublie"}
    assert motifs == {"écart potentiel : aucune facture retrouvée",
                      "écart potentiel : pièce écrite sur le bon, absente du total facturé"}


def test_la_justesse_existe_en_deux_versions(preuve):
    saisies, completes = preuve["justesse"], preuve["justesse_avec_pieces_retrouvees"]
    assert (saisies["ensemble"]["nombre"], completes["ensemble"]["nombre"]) == (231, 208)
    assert saisies["ensemble"]["sur"] == completes["ensemble"]["sur"] == 248
