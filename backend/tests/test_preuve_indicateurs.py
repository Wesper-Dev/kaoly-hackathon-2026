"""Les six indicateurs du dirigeant : mêmes bons et mêmes verdicts que la page de preuve."""

import pytest
from relais import memoire
from relais.indicateurs import calculer_historique, lire_indicateurs
from relais.preuve import calculer_trop_factures, lire_precalcul, rejouer_bons, rejouer_mois

CLES = ["capture", "justesse", "capture_pieces", "delai_facture", "delai_devis", "fuite"]
AVRIL = "2026-04"


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAIS_DB", str(tmp_path / "travail.sqlite"))
    memoire.preparer_travail()
    with memoire.ecriture() as conn:
        yield conn


def indicateur(conn, cle, agence="lyon", periode=AVRIL):
    return next(x for x in lire_indicateurs(conn, agence, periode)["indicateurs"] if x["cle"] == cle)


@pytest.mark.parametrize("agence", ["lyon", "idf", ""])
def test_la_forme_est_complete(conn, agence):
    reponse = lire_indicateurs(conn, agence, "annee")
    assert (reponse["debut"], reponse["fin"]) == ("2025-12", "2026-11")
    assert [x["cle"] for x in reponse["indicateurs"]] == CLES
    for x in reponse["indicateurs"]:
        assert x["definition"] and x["libelle"] and x["cible"]["texte"]
        assert len(x["serie"]) == 12
        for point in [x, *x["serie"]]:
            assert point["etat"] == ("non mesurable" if point["valeur"] is None else "mesuré")


@pytest.mark.parametrize("cle, calculer", [
    ("indicateurs", calculer_historique), ("trop_factures", calculer_trop_factures)])
def test_la_base_contient_le_calcul_a_jour(conn, cle, calculer):
    """En échec après un changement de règle : reconstruire la base, uv run db/build_db.py"""
    assert lire_precalcul(cle) == calculer(conn)


def test_les_champs_lus_par_l_ecran_sont_figes(conn):
    reponse = lire_indicateurs(conn, "lyon", "annee")
    assert reponse.keys() == {"agence", "periode", "debut", "fin", "indicateurs", "recurrence"}
    communs = {"etat", "valeur", "numerateur", "denominateur", "partiel"}
    for x in reponse["indicateurs"]:
        propres = {"quantite_supposee"} if x["cle"] == "fuite" else set()
        assert x.keys() == communs | propres | {"cle", "libelle", "unite", "cible", "definition", "precision", "serie"}
        assert all(point.keys() == communs | propres | {"mois"} for point in x["serie"])


def test_la_fuite_est_celle_de_la_page_de_preuve(conn):
    preuve, fuite = rejouer_mois(conn, "lyon", AVRIL), indicateur(conn, "fuite")
    assert (fuite["valeur"], fuite["quantite_supposee"]) == (9258.87, 5751.73)
    assert (fuite["numerateur"], fuite["denominateur"]) == (preuve["oublie"], 403)


def test_les_bons_non_captures_sont_les_ecarts_sans_facture(conn):
    sans_facture = [bon for bon in rejouer_bons(conn, "lyon", AVRIL)
                    if bon["classement"] == "oublie" and bon["facture"] is None]
    capture = indicateur(conn, "capture")
    assert capture["denominateur"] - capture["numerateur"] == len(sans_facture) == 27


def test_la_justesse_est_celle_de_la_preuve(conn):
    attendue, justesse = rejouer_mois(conn, "lyon", AVRIL)["justesse_avec_pieces_retrouvees"], indicateur(conn, "justesse")
    assert (justesse["numerateur"], justesse["denominateur"]) == (
        attendue["ensemble"]["nombre"], attendue["ensemble"]["sur"]) == (208, 248)


def test_une_piece_ecrite_absente_du_total_n_est_pas_capturee(conn):
    pieces = indicateur(conn, "capture_pieces")
    assert 27 <= pieces["denominateur"] - pieces["numerateur"]
    assert 0 < pieces["valeur"] < 1


@pytest.mark.parametrize("cle", ["capture", "justesse", "capture_pieces", "fuite"])
def test_l_annee_est_la_somme_des_mois_et_des_agences(conn, cle):
    par_agence = [indicateur(conn, cle, agence, "annee") for agence in ("lyon", "idf")]
    ensemble = indicateur(conn, cle, "", "annee")
    for compte in ("numerateur", "denominateur"):
        assert ensemble[compte] == sum(x[compte] for x in par_agence) == sum(x[compte] for x in ensemble["serie"])


def test_un_mois_trop_recent_n_est_pas_mesurable(conn):
    for cle in ("capture", "capture_pieces", "delai_facture"):
        assert indicateur(conn, cle, "lyon", "2026-11")["etat"] == "non mesurable"


def test_les_mois_incomplets_sont_signales(conn):
    serie = indicateur(conn, "fuite", "", "annee")["serie"]
    assert [point["mois"] for point in serie if point["partiel"]] == ["2026-10", "2026-11"]


def test_le_delai_de_facture_est_en_jours(conn):
    lyon, paris = (indicateur(conn, "delai_facture", agence, "annee") for agence in ("lyon", "idf"))
    assert paris["valeur"] < lyon["valeur"] <= 85
    assert lyon["numerateur"] <= lyon["denominateur"]


def test_le_delai_des_devis_vient_des_saisies_de_relais(conn):
    vide = indicateur(conn, "delai_devis", "lyon", "annee")
    assert vide["etat"] == "non mesurable" and "non mesurable" in vide["precision"]
    conn.execute("""INSERT INTO demande_devis VALUES
        ('LY25-0646', 'vitrine', '2026-12-19T08:00:00.000+00:00', 'A', '2026-12-19T10:00:00.000+00:00'),
        ('LY26-1346', 'vitrine', '2026-12-18T08:00:00.000+00:00', 'A', '2026-12-19T08:00:00.000+00:00'),
        ('LY26-3635', 'vitrine', '2026-12-18T08:00:00.000+00:00', NULL, NULL)""")
    mesure = indicateur(conn, "delai_devis", "lyon", "annee")
    assert (mesure["etat"], mesure["valeur"], mesure["unite"]) == ("mesuré", 13.0, "heures")
    assert (mesure["numerateur"], mesure["denominateur"]) == (1, 2)
    assert "1 en attente" in mesure["precision"]
    assert all(point["etat"] == "non mesurable" for point in mesure["serie"])
    assert indicateur(conn, "delai_devis", "idf", "annee")["etat"] == "non mesurable"


def test_les_ecarts_se_reproduisent_chaque_mois_a_paris(conn):
    recurrence = lire_indicateurs(conn, "lyon", AVRIL)["recurrence"]
    paris = recurrence["agences"]["idf"]
    assert [point["mois"] for point in paris["serie"]] == ["2025-12", *(f"2026-{mois:02d}" for mois in range(1, 10))]
    semestre = paris["serie"][1:7]
    assert [point["nombre"] for point in semestre] == [12, 12, 10, 12, 14, 24]
    assert sum(point["montant"] for point in semestre) == pytest.approx(19771.53)


def test_la_recurrence_exclut_quantites_supposees_et_controles(conn):
    lyon = lire_indicateurs(conn, "", "annee")["recurrence"]["agences"]["lyon"]
    avril = next(point for point in lyon["serie"] if point["mois"] == AVRIL)
    preuve = rejouer_mois(conn, "lyon", AVRIL)
    assert avril["montant"] == pytest.approx(
        preuve["au_contrat"]["montant"] - preuve["euros"]["oublie_quantite_supposee"]) == 3237.14
    assert lyon["nombre"] == sum(point["nombre"] for point in lyon["serie"])
    assert lyon["montant"] == pytest.approx(sum(point["montant"] for point in lyon["serie"]))


def test_un_mois_hors_de_l_annee_est_refuse(conn):
    with pytest.raises(memoire.Invalide):
        lire_indicateurs(conn, "lyon", "2024-01")
