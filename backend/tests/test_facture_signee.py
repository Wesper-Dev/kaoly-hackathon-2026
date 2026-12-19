"""On signe la facture affichée, et on sait ce qu'une correction change ailleurs."""

import pytest

from relais import memoire

BON = "LY25-0646"
JOINT = {"reference": "JOINT-UNI-107", "libelle": "Joint", "quantite": 1, "extrait": None}
COMPRESSEUR = {"reference": "COMP-KAL-100", "libelle": "Compresseur", "quantite": 1, "extrait": None}


@pytest.fixture
def travail(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAIS_DB", str(tmp_path / "travail.sqlite"))
    memoire.preparer_travail()


def confirmer(*pieces, heures=1):
    ticket = {"pieces": list(pieces), "pieces_a_commander": [], "duree_heures": heures, "resolu": True,
              "demande_devis": None, "a_confirmer": []}
    with memoire.ecriture() as conn:
        memoire.enregistrer_ticket(conn, BON, ticket, "Technicien")
    return lire_facture()


def lire_facture():
    with memoire.lecture() as conn:
        return memoire.lire_facture(conn, BON)


def valider(empreinte):
    with memoire.ecriture() as conn:
        memoire.valider_facture(conn, BON, "Comptabilité", [], empreinte)


def corriger_le_compresseur(conn, prix=1000):
    ligne = next(x for x in memoire.lire_facture(conn, BON)["lignes"] if x["reference"] == "COMP-KAL-100")
    return {"ligne_id": ligne["id"], "champ": "prix_unitaire", "valeur": prix, "raison": "essai", "auteur": "Comptabilité"}


def test_un_second_ticket_empeche_de_signer_la_facture_lue(travail):
    lue = confirmer(JOINT)
    actuelle = confirmer(JOINT, COMPRESSEUR)
    assert lue["total_ht"] != actuelle["total_ht"]
    with pytest.raises(memoire.Conflit, match="La facture a changé, relisez-la"):
        valider(lue["empreinte"])
    assert lire_facture()["etat"] == "a_valider"
    valider(actuelle["empreinte"])
    signee = lire_facture()
    assert (signee["etat"], signee["total_ht"], signee["empreinte"]) == (
        "validee", actuelle["total_ht"], actuelle["empreinte"])


def test_une_correction_empeche_de_signer_la_facture_lue(travail):
    lue = confirmer(COMPRESSEUR)
    with memoire.ecriture() as conn:
        memoire.corriger(conn, BON, **corriger_le_compresseur(conn))
    with pytest.raises(memoire.Conflit, match="La facture a changé"):
        valider(lue["empreinte"])


def test_un_meme_total_avec_d_autres_lignes_n_est_pas_la_meme_facture(travail):
    premiere, seconde = (confirmer(JOINT | {"reference": reference}) for reference in ("ELECV-INO-100", "ELECV-VUL-135"))
    assert premiere["total_ht"] == seconde["total_ht"]
    assert premiere["empreinte"] != seconde["empreinte"]


def test_l_empreinte_ne_change_pas_a_la_relecture(travail):
    assert confirmer(JOINT)["empreinte"] == lire_facture()["empreinte"] == confirmer(JOINT)["empreinte"]


def test_la_portee_annoncee_est_celle_de_la_correction(travail):
    confirmer(COMPRESSEUR)
    with memoire.ecriture() as conn:
        champs = corriger_le_compresseur(conn)
        annoncee = memoire.previsualiser_correction(conn, BON, **champs)
        assert conn.execute("SELECT count(*) FROM correction").fetchone()[0] == 0
    with memoire.ecriture() as conn:
        correction = memoire.corriger(conn, BON, **champs)
        reelle = memoire.mesurer_portee(conn, correction["id"])
        autres = memoire.qui_dautre(conn, correction["id"])
    assert annoncee == reelle
    assert (reelle["nombre"], reelle["euros_en_jeu"]) == (autres["nombre"], autres["euros_en_jeu"]) == (19, 3011.88)
    assert reelle["total_avant"] == pytest.approx(sum(d["total_actuel"] for d in autres["dossiers"]))
    assert reelle["total_apres"] - reelle["total_avant"] == pytest.approx(reelle["ecart"])


def test_un_apercu_n_ecrit_rien(travail):
    facture = confirmer(COMPRESSEUR)
    with memoire.lecture() as conn:
        avant = memoire.lire_dossier(conn, BON)
    with memoire.ecriture() as conn:
        memoire.previsualiser_correction(conn, BON, **corriger_le_compresseur(conn))
    with memoire.lecture() as conn:
        assert memoire.lire_dossier(conn, BON) == avant
    assert lire_facture() == facture


def test_un_apercu_refuse_comme_la_correction(travail):
    confirmer(COMPRESSEUR)
    with memoire.ecriture() as conn, pytest.raises(memoire.Introuvable):
        memoire.previsualiser_correction(conn, BON, **corriger_le_compresseur(conn) | {"ligne_id": 999})
