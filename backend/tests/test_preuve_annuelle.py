"""Hypothèse annuelle : répartition par agence, scénario prudent, fourchette avec et sans contrôles d'étanchéité."""

import sys
from pathlib import Path

import pytest
from relais.modele import ouvrir

sys.path.insert(0, str(Path(__file__).parents[2] / "db"))

import hypothese_annuelle as annuelle  # noqa: E402


@pytest.fixture(scope="module")
def bons():
    conn = ouvrir()
    yield annuelle.bons_de_l_annee(conn)
    conn.close()


@pytest.fixture(scope="module")
def texte():
    conn = ouvrir()
    yield "\n".join(annuelle.section_hypothese(conn))
    conn.close()


def totaux(bons, *agences):
    return annuelle.totaliser([bon for agence in agences for bon in bons[agence]], avec_doutes=True)


def test_le_scenario_prudent_encaisse_70_pour_cent_et_rend_tout():
    assert annuelle.prudent({"bons": 100, "pieces": 50, "a_tort": -40}) == pytest.approx(65)
    assert annuelle.apres_decote({"bons": 100, "pieces": 50, "a_tort": -40}) == pytest.approx(77)


@pytest.mark.parametrize("agences, decote, prudent", [
    (("idf", "lyon"), 39_268, 21_750),
    (("idf",), 29_565, 28_906),
    (("lyon",), 9_702, -7_156),
])
def test_sans_quantite_supposee(bons, agences, decote, prudent):
    sans_pieces = annuelle.sans_quantite_supposee(totaux(bons, *agences))
    assert annuelle.apres_decote(sans_pieces) == pytest.approx(decote, abs=1)
    assert annuelle.prudent(sans_pieces) == pytest.approx(prudent, abs=1)


def test_avec_les_quantites_supposees(bons):
    ensemble = totaux(bons, "idf", "lyon")
    assert annuelle.apres_decote(ensemble) == pytest.approx(100_944, abs=1)
    assert annuelle.prudent(ensemble) == pytest.approx(83_427, abs=1)


def test_la_fourchette_sans_les_controles(bons):
    ensemble = annuelle.totaliser(annuelle.sans_controles(bons["idf"] + bons["lyon"]), avec_doutes=True)
    assert annuelle.apres_decote(annuelle.sans_quantite_supposee(ensemble)) == pytest.approx(33_465, abs=1)
    assert annuelle.apres_decote(ensemble) == pytest.approx(95_142, abs=1)


def test_un_bon_recent_deja_facture_est_compte(bons):
    assert "LY26-4943" in [bon["id"] for bon in annuelle.ecarts_recents(bons["lyon"])]


def test_le_texte_dit_ce_que_le_calcul_fait(texte):
    assert "n'est jamais compté" not in texte
    assert "2 660,11 €" in texte and "5 208,11 €" in texte
    assert "59 bons" in texte and "2 634 € à Lyon" in texte and "5 655 € à Paris" in texte
