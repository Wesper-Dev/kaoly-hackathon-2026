"""Compréhension de la dictée : phrases tirées des gabarits réels des exports et dictées orales."""

import json
import time

import httpx
import pytest
from pydantic import ValidationError

from relais import ia

CATALOGUE = [
    {"reference": "COMP-KAL-100", "libelle": "Compresseur hermétique Kalda 100", "famille": "COMP", "marque": "Kalda"},
    {"reference": "COMP-KAL-107", "libelle": "Compresseur hermétique Kalda 107", "famille": "COMP", "marque": "Kalda"},
    {"reference": "COMP-POL-100", "libelle": "Compresseur hermétique Polarys 100", "famille": "COMP", "marque": "Polarys"},
    {"reference": "REGUL-KAL-100", "libelle": "Régulateur électronique / carte de commande Kalda 100", "famille": "REGUL", "marque": "Kalda"},
    {"reference": "JOINT-UNI-100", "libelle": "Joint de porte magnétique", "famille": "JOINT", "marque": None},
    {"reference": "FLUID-UNI-100", "libelle": "Recharge fluide frigorigène (kg)", "famille": "FLUID", "marque": None},
]
KALDA = {"type": "Vitrine réfrigérée", "marque": "Kalda"}


@pytest.fixture(autouse=True)
def sans_cle(monkeypatch):
    for nom in ("LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(nom, raising=False)


def comprendre(texte, machine=KALDA, connues=()):
    return ia.comprendre(texte, machine, CATALOGUE, connues)


def refs(pieces):
    return [p.reference for p in pieces]


@pytest.mark.parametrize("texte", [
    "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
    "Diag : compresseur hermetique HS. Change (COMP-KAL-100). RAS.",
    "ne refroidit plus -> compresseur hermétique défectueux. Remplacement COMP-KAL-100. T° ok apres 9 min.",
    "Constat : bruit. compresseur hermétique HS, remplacé (COMP-KAL-100). Essais OK.",
    "J'ai remplacé le compresseur, référence comp kal 100, ça repart.",
    "J'ai changé le compresseur Kalda 100, une heure et demie, tout est OK",
])
def test_piece_posee(texte):
    ticket = comprendre(texte)
    assert refs(ticket.pieces) == ["COMP-KAL-100"]
    assert ticket.pieces_a_commander == []
    assert ticket.pieces[0].extrait in texte
    assert ticket.resolu is True


@pytest.mark.parametrize("texte", [
    "Diag compresseur hermétique HS (COMP-KAL-100). Pas en stock camion. Client prévenu, cder pièce.",
    "compresseur hermétique HS, réf COMP-KAL-100 pas dans le véhicule. Pièce à commander, revisite à planifier.",
    "pas la piece (COMP-KAL-100) dans le kit, a commander. ne refroidit plus",
    "ne démarre plus. Besoin compresseur hermétique COMP-KAL-100, non dispo. Mise en sécurité, revisite.",
    "Le compresseur est mort, il faudra commander le COMP-KAL-100 et repasser",
])
def test_piece_a_commander_jamais_facturee(texte):
    ticket = comprendre(texte)
    assert ticket.pieces == []
    assert refs(ticket.pieces_a_commander) == ["COMP-KAL-100"]
    assert ticket.resolu is False


@pytest.mark.parametrize("texte", [
    "Le compresseur fait du bruit.",
    "Je n'ai pas remplacé le compresseur.",
    "Le compresseur COMP-KAL-100 a peut-être été changé.",
    "J'ai changé le joint JOINT-UNI-100 et le compresseur fait encore du bruit",
])
def test_pose_incertaine_a_confirmer(texte):
    ticket = comprendre(texte)
    assert "COMP-KAL-100" not in refs(ticket.pieces)
    assert any("compresseur" in question.lower() for question in ticket.a_confirmer)


def test_pose_et_commande_dans_la_meme_phrase():
    ticket = comprendre("J'ai remplacé le compresseur COMP-KAL-100, le joint JOINT-UNI-100 est à commander")
    assert refs(ticket.pieces) == ["COMP-KAL-100"]
    assert refs(ticket.pieces_a_commander) == ["JOINT-UNI-100"]


def test_deux_pieces_un_seul_verbe():
    ticket = comprendre("J'ai remplacé le compresseur COMP-KAL-100 et deux joints JOINT-UNI-100")
    assert [(p.reference, p.quantite) for p in ticket.pieces] == [("COMP-KAL-100", 1), ("JOINT-UNI-100", 2)]


def test_carte_de_commande_n_est_pas_une_commande():
    ticket = comprendre("J'ai changé la carte de commande, ça marche")
    assert refs(ticket.pieces) == ["REGUL-KAL-100"]


def test_entretien_sans_piece():
    ticket = comprendre("Dégivrage manuel + réglage régulateur, fonctionne. Surveiller.")
    assert ticket.pieces == ticket.pieces_a_commander == []


def test_reference_ambigue_laissee_au_technicien():
    piece = comprendre("compresseur remplacé, ok").pieces[0]
    assert piece.reference is None
    assert [c.reference for c in piece.choix] == ["COMP-KAL-100", "COMP-KAL-107"]
    assert piece.confiance == 0.5


def test_cinq_choix_au_plus_les_plus_poses_d_abord():
    catalogue = [{"reference": f"JOINT-UNI-{n}", "libelle": "Joint de porte magnétique", "famille": "JOINT", "marque": None}
                 for n in range(100, 111)]
    frequentes = ["JOINT-UNI-107", "JOINT-UNI-103"]
    piece = ia.comprendre("joint remplacé", KALDA, catalogue, frequentes=frequentes).pieces[0]
    assert [c.reference for c in piece.choix] == ["JOINT-UNI-107", "JOINT-UNI-103", "JOINT-UNI-100", "JOINT-UNI-101", "JOINT-UNI-102"]
    assert piece.confiance == 0.09


def test_reference_deja_ecrite_sur_le_bon():
    ticket = comprendre("compresseur remplacé, ok", {"marque": None}, ["COMP-KAL-100"])
    assert ticket.pieces[0].reference == "COMP-KAL-100"
    assert "Référence COMP-KAL-100 reprise du dossier, non dictée" in ticket.a_confirmer


def test_reference_dictee_absente_du_catalogue():
    ticket = comprendre("j'ai remplacé le compresseur COMP-KAL-999")
    assert ticket.pieces[0].reference is None
    assert any("COMP-KAL-999" in question for question in ticket.a_confirmer)


def test_quantite_non_dite():
    ticket = comprendre("compresseur COMP-KAL-100 remplacé")
    assert ticket.pieces[0].quantite == 1
    assert any("uantité" in question for question in ticket.a_confirmer)


@pytest.mark.parametrize("texte", [
    "remplacé 0 COMP-POL-100", "remplacé zéro COMP-POL-100", "posé -3 COMP-POL-100", "posé moins trois COMP-POL-100",
    "remplacé 9999999 COMP-POL-100", "remplacé 9 999 999 COMP-POL-100", "remplacé 1001 COMP-POL-100",
    "remplacé 0 COMP-POL-100 à commander",
])
def test_quantite_invalide_jamais_corrigee_en_silence(texte):
    ticket = comprendre(texte)
    assert ticket.pieces == ticket.pieces_a_commander == []
    assert any("Quantité" in question and "COMP-POL-100" in question for question in ticket.a_confirmer)


@pytest.mark.parametrize("texte", [
    "Au labo du bas, un COMP-POL-100 non posé, à commander demain au dépôt. 1h12 sur place.",
    "Le COMP-POL-100 sera remplacé lundi. À commander ce soir, faut revenir. 1h12.",
    "on posera le COMP-POL-100 demain", "je poserai le COMP-POL-100 la semaine prochaine",
    "COMP-POL-100 à prévoir", "le COMP-POL-100 va être remplacé", "on va remplacer le COMP-POL-100, posé dans le camion",
    "COMP-POL-100 pas encore posé", "je n'ai pas pu remplacer le COMP-POL-100", "COMP-POL-100 jamais posé",
    "aucun COMP-POL-100 posé", "COMP-POL-100 à poser", "reste à monter le COMP-POL-100", "il manque le COMP-POL-100",
    "COMP-POL-100 plus en stock", "COMP-POL-100 en rupture", "COMP-POL-100 doit être changé", "demain on pose le COMP-POL-100",
    "COMP-POL-100 remplacé, non, pas posé", "COMP-POL-100 posé, pièce à commander", "si on change le COMP-POL-100 ça repart",
    "COMP-POL-100 remplacé. En fait le COMP-POL-100 n'a pas été posé.", "impossible de poser le COMP-POL-100",
    "COMP-POL-100 commandé, sera posé mardi", "le COMP-POL-100 devra être remplacé", "COMP-POL-100 non remplacé",
])
def test_negation_futur_ou_commande_jamais_posee(texte):
    ticket = comprendre(texte)
    assert ticket.pieces == []
    assert refs(ticket.pieces_a_commander) == ["COMP-POL-100"] or any("COMP-POL-100" in q for q in ticket.a_confirmer)


@pytest.mark.parametrize("texte, inhabituelle", [
    ("posé 10 JOINT-UNI-100", None), ("posé 11 JOINT-UNI-100", 11), ("posé 1000 JOINT-UNI-100", 1000),
    ("JOINT-UNI-100 HS, commander 12 JOINT-UNI-100", 12),
])
def test_quantite_inhabituelle_acceptee_mais_a_confirmer(texte, inhabituelle):
    ticket = comprendre(texte)
    assert len(ticket.pieces + ticket.pieces_a_commander) == 1
    alertes = [q for q in ticket.a_confirmer if q.startswith("Quantité inhabituelle")]
    assert alertes == ([f"Quantité inhabituelle : {inhabituelle} (Joint de porte magnétique)"] if inhabituelle else [])


def test_quantite_refusee_citee_telle_que_dite():
    assert "Quantité 9999999 impossible" in comprendre("remplacé 9999999 COMP-POL-100").a_confirmer[0]


def test_non_posee_a_commander_est_une_commande():
    assert refs(comprendre("un COMP-POL-100 non posé, à commander demain au dépôt").pieces_a_commander) == ["COMP-POL-100"]


def test_piece_posee_n_herite_pas_de_la_reference_a_commander():
    ticket = comprendre("J'ai changé le joint du haut, il faut commander un JOINT-UNI-100 pour le bas")
    assert refs(ticket.pieces_a_commander) == ["JOINT-UNI-100"]
    assert ticket.pieces[0].extrait == "J'ai changé le joint du haut"
    catalogue = CATALOGUE + [{"reference": "JOINT-UNI-107", "libelle": "Joint", "famille": "JOINT", "marque": None}]
    posee = ia.comprendre("J'ai changé le joint du haut, il faut commander un JOINT-UNI-100 pour le bas", KALDA, catalogue).pieces[0]
    assert posee.reference is None


def test_fluide_au_kilo():
    ticket = comprendre("J'ai changé la sonde, et remis 1,5 kg de fluide")
    assert [(p.reference, p.quantite) for p in ticket.pieces if p.reference] == [("FLUID-UNI-100", 1.5)]


@pytest.mark.parametrize("texte, heures", [
    ("resté 2 heures", 2), ("1h30 sur place", 1.5), ("une heure et demie", 1.5), ("deux heures trente", 2.5),
    ("quarante-cinq minutes", 0.75), ("une demi-heure", 0.5), ("trois quarts d'heure", 0.75), ("1,5 heure", 1.5),
    ("une heure et quart", 1.25), ("deux heures de travail, trente minutes de trajet", 2),
    ("une heure dix", 1.17), ("deux heures cinq", 2.08), ("une petite heure", 1), ("une bonne demi-heure", 0.5),
    ("bonne température après quarante minutes", None), ("ok au bout de vingt minutes", None), ("repart après environ dix minutes", None),
    ("se coupe toutes les dix minutes", None), ("vingt minutes après ça gelait", None), ("une heure dix de route", None),
    ("après dix minutes ça refroidit, une heure sur place", 1),
    ("arrivé à 14h30, une heure sur place", 1), ("en panne depuis deux heures", None), ("rien", None),
])
def test_duree(texte, heures):
    ticket = comprendre(texte)
    assert ticket.duree_heures == heures
    assert any("urée" in question for question in ticket.a_confirmer) is (heures is None)


@pytest.mark.parametrize("texte, resolu", [
    ("compresseur changé, tout refonctionne", True), ("joint changé, ça remarche", True), ("remis en route", True),
    ("remise en service", True), ("contrôle OK", True), ("la vitrine fonctionne à nouveau", True), ("panne résolue", True),
    ("ça redémarre", True), ("ne démarrait pas, contacteur changé, tout refonctionne", True),
    ("toujours en panne", False), ("joint changé, ne redémarre pas", False), ("à revoir", False),
    ("contrôle OK mais toujours en panne", False), ("ça remarche pas", False), ("ça ne refonctionne toujours pas", False),
    ("panne non résolue", False), ("la machine n'est pas repartie", False),
    ("ça marche pas", None), ("ne fonctionne plus", None), ("ça remarche, joint à commander", True),
    ("contrôle OK, joint à commander", None), ("joint à commander", False), ("ça remarche mais faut repasser", False),
])
def test_resultat_de_la_visite(texte, resolu):
    ticket = comprendre(texte)
    assert ticket.resolu is resolu
    assert ("Panne résolue ou non ?" in ticket.a_confirmer) is (resolu is None)


DICTEE_KALDA = ("j ai changé le compresseur, le kalda cent, une heure et demie sur place, ça remarche. Par contre le joint de porte "
                "est mort, j en avais pas dans le camion, faut le commander. Et le patron voudrait un devis pour remplacer toute la vitrine.")


def test_dictee_orale_complete_en_mode_secours():
    ticket = comprendre(DICTEE_KALDA, {"type": "vitrine", "marque": None})
    assert (refs(ticket.pieces), refs(ticket.pieces_a_commander)) == (["COMP-KAL-100"], ["JOINT-UNI-100"])
    assert ticket.pieces[0].confiance == 1
    assert (ticket.duree_heures, ticket.resolu) == (1.5, True)
    assert ticket.demande_devis


@pytest.mark.parametrize("texte, nombre", [
    ("cent", "100"), ("cent sept", "107"), ("cent-sept", "107"), ("cent quarante-deux", "142"), ("cent quarante deux", "142"),
    ("cent vingt et un", "121"), ("cent soixante-dix-sept", "177"), ("cent quatre-vingt-dix-neuf", "199"), ("deux cents", "200"),
    ("quarante-cinq", "45"), ("quatre-vingts", "80"), ("dix-sept", "17"), ("cent une heure", "100 1 heure"),
    ("cent deux heures", "100 2 heures"), ("cent trente-cinq heures", "100 35 heures"), ("trente deux", "30 2"), ("zéro", "0"),
])
def test_nombres_en_lettres(texte, nombre):
    assert ia.nombres_en_chiffres(ia.sans_accents(texte)) == nombre


@pytest.mark.parametrize("texte, reference", [
    ("compresseur kalda cent sept changé", "COMP-KAL-107"), ("j'ai changé le compresseur, un polarys cent", "COMP-POL-100"),
    ("j'ai remplacé le compresseur, référence comp kal cent, ça repart", "COMP-KAL-100"),
    ("compresseur cent sept remplacé", "COMP-KAL-107"), ("j'ai changé le compresseur. Kalda 107.", "COMP-KAL-107"),
])
def test_reference_dite_en_toutes_lettres(texte, reference):
    piece = comprendre(texte).pieces[0]
    assert (piece.reference, piece.confiance) == (reference, 1)


@pytest.mark.parametrize("texte", [
    "la sonde est morte, j'ai monté la cent sept, ça remarche", "deux sondes changées, les cent sept", "sonde remplacée par une cent sept",
    "j'ai changé la sonde, la chambre 100 est ouverte, c'est une cent sept",
])
def test_numero_dit_apres_la_piece(texte):
    catalogue = [{"reference": f"SONDE-UNI-{n}", "libelle": "Sonde", "famille": "SONDE", "marque": None} for n in (100, 107)]
    assert refs(ia.comprendre(texte, KALDA, catalogue).pieces) == ["SONDE-UNI-107"]


@pytest.mark.parametrize("texte", [
    "compresseur changé, la facture fait 107 euros", "compresseur changé, la chambre 107 est ouverte",
    "compresseur changé, les 100 kilos de glace ont fondu", "compresseur changé, resté 107 minutes",
])
def test_autre_nombre_jamais_pris_pour_un_numero(texte):
    assert comprendre(texte).pieces[0].reference is None


def test_vingt_et_un_reste_un_seul_nombre():
    catalogue = [{"reference": f"RESIS-KAL-{n}", "libelle": "Résistance", "famille": "RESIS", "marque": "Kalda"} for n in (100, 121)]
    assert refs(ia.comprendre("résistance kalda cent vingt et un changée", KALDA, catalogue).pieces) == ["RESIS-KAL-121"]
    assert refs(comprendre("compresseur kalda cent changé et un joint posé").pieces) == ["COMP-KAL-100", "JOINT-UNI-100"]


def test_non_posee_a_prendre_au_depot_est_a_commander():
    ticket = comprendre("le joint je l'ai pas posé, faudra en prendre un au dépôt")
    assert refs(ticket.pieces_a_commander) == ["JOINT-UNI-100"]


@pytest.mark.parametrize("texte", [
    "le compresseur COMP-POL-100 je le change pas", "COMP-POL-100, j'ai pas changé", "COMP-POL-100 pas remplacé",
    "le COMP-POL-100 on y touche pas", "le COMP-POL-100 j'y ai pas touché", "COMP-POL-100 : on remplace rien", "je pose pas le COMP-POL-100",
    "le client veut pas qu'on change le COMP-POL-100", "j'ai pas remis de COMP-POL-100", "j'ai failli monter un COMP-POL-100, posé nulle part",
    "le COMP-POL-100 je le mets pas aujourd'hui", "j'ai jamais posé le COMP-POL-100", "le COMP-POL-100, on le change plus",
])
def test_negation_orale_sans_ne(texte):
    ticket = comprendre(texte)
    assert ticket.pieces == []
    assert any("COMP-POL-100" in question for question in ticket.a_confirmer)


def test_plus_qui_ajoute_n_est_pas_une_negation():
    assert refs(comprendre("compresseur COMP-POL-100 changé plus vingt minutes de route").pieces) == ["COMP-POL-100"]


@pytest.mark.parametrize("texte, kilos", [
    ("rechargé un kilo et demi de fluide", 1.5), ("j'ai rajouté deux kilos de gaz", 2), ("j'ai remis 800 grammes de fluide", 0.8),
    ("remis un demi-kilo de fluide", 0.5), ("rechargé en fluide, deux kilos et quart", 2.25), ("ajouté un kilo deux cents de gaz", 1.2),
    ("manque de gaz, rechargé 1,5 kg de fluide", 1.5), ("fuite de fluide réparée, j'ai rechargé trois kilos de fluide", 3),
])
def test_fluide_recharge_est_une_piece_posee(texte, kilos):
    ticket = comprendre(texte)
    assert [(p.reference, p.quantite) for p in ticket.pieces] == [("FLUID-UNI-100", kilos)]
    assert ticket.pieces_a_commander == []
    assert not any("uantité" in question or "posée" in question for question in ticket.a_confirmer)


def test_fluide_sans_poids_a_confirmer():
    assert any("Quantité non dite" in q for q in comprendre("j'ai remis du fluide").a_confirmer)


@pytest.mark.parametrize("texte", ["manque de gaz", "la machine manque de fluide, rien touché", "j'ai pas rechargé le fluide"])
def test_manque_de_gaz_n_est_ni_pose_ni_commande(texte):
    ticket = comprendre(texte)
    assert ticket.pieces == ticket.pieces_a_commander == []


@pytest.mark.parametrize("texte, quantite", [
    ("j'ai mis trois joints neufs", 3), ("mis 4 joints", 4), ("le joint était mort, j'en ai monté deux neufs", 2), ("deux joints morts, j'en ai changé un", 1), ("le joint a été changé", 1)])
def test_nombre_vraiment_pose(texte, quantite):
    assert [p.quantite for p in comprendre(texte).pieces] == [quantite]


def test_demande_de_devis():
    ticket = comprendre("Compresseur COMP-KAL-100 remplacé. Le client veut un devis pour remplacer la vitrine et son compresseur.")
    assert ticket.demande_devis.objet == "Remplacer la vitrine et son compresseur"
    assert refs(ticket.pieces) == ["COMP-KAL-100"]
    assert comprendre("pas de devis demandé").demande_devis is None


def test_aucun_montant_dans_le_ticket():
    with pytest.raises(ValidationError):
        ia.Ticket.model_validate({"mode": "ia", "total_ht": 120})
    with pytest.raises(ValidationError):
        ia.Piece.model_validate({"libelle": "Joint", "quantite": 1, "confiance": 1, "extrait": "joint", "prix": 3})


def test_sans_cle_le_mode_secours_est_dit():
    ticket = comprendre("joint changé")
    assert ticket.mode == "secours"
    assert "clé" in ticket.motif_secours


# --- fournisseurs : réponses HTTP simulées ---

LECTURE = {
    "pieces": [{"extrait": "compresseur remplacé", "famille": "COMP", "reference_dite": None, "marque_dite": "Kalda 107",
                "quantite": 1, "etat": "posee"}],
    "duree_minutes": 120, "resolu": True, "devis_objet": None,
}


def reponse(fournisseur, contenu):
    if fournisseur == "anthropic":
        return {"stop_reason": "end_turn", "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": contenu}]}
    return {"choices": [{"message": {"content": contenu}}]}


def brancher(monkeypatch, fournisseur, traiter):
    monkeypatch.setenv("LLM_PROVIDER", fournisseur)
    monkeypatch.setenv("LLM_API_KEY", "cle-de-test")
    monkeypatch.setenv("LLM_MODEL", "modele-de-test")
    vrai_client = httpx.Client
    monkeypatch.setattr(ia.httpx, "Client", lambda **k: vrai_client(transport=httpx.MockTransport(traiter), **k))


@pytest.mark.parametrize("fournisseur, hote", [("anthropic", "api.anthropic.com"), ("openrouter", "openrouter.ai")])
def test_fournisseur(monkeypatch, fournisseur, hote):
    recues = []

    def traiter(requete):
        recues.append(requete)
        return httpx.Response(200, json=reponse(fournisseur, json.dumps(LECTURE)))

    brancher(monkeypatch, fournisseur, traiter)
    ticket = comprendre("compresseur remplacé, un Kalda 107, deux heures, ça marche")
    assert (ticket.mode, ticket.motif_secours) == ("ia", None)
    assert refs(ticket.pieces) == ["COMP-KAL-107"]
    assert recues[0].url.host == hote
    assert json.loads(recues[0].content)["model"] == "modele-de-test"
    assert "prix" not in recues[0].content.decode().lower()


def test_extrait_invente_jamais_facture(monkeypatch):
    invente = {**LECTURE, "pieces": [{**LECTURE["pieces"][0], "extrait": "joint de porte changé"}]}
    brancher(monkeypatch, "openrouter", lambda r: httpx.Response(200, json=reponse("openrouter", json.dumps(invente))))
    ticket = comprendre("compresseur remplacé")
    assert ticket.pieces == []
    assert ticket.a_confirmer


@pytest.mark.parametrize("texte, piece", [
    ("un COMP-POL-100 non posé, à commander demain", {"extrait": "un COMP-POL-100 non posé", "reference_dite": "COMP-POL-100"}),
    ("un COMP-POL-100 non posé, à commander demain", {"extrait": "COMP-POL-100"}),
    ("le compresseur sera remplacé lundi", {"extrait": "le compresseur"}),
    ("la platine, pas posée, à commander", {"extrait": "la platine", "famille": "REGUL"}),
    ("JOINT-UNI-100 posé, COMP-POL-100 à commander", {"extrait": "COMP-POL-100", "reference_dite": "COMP-POL-100"}),
    ("posé 0 COMP-POL-100", {"extrait": "COMP-POL-100"}),
    ("posé -3 COMP-POL-100", {"extrait": "COMP-POL-100", "quantite": 3}),
    ("compresseur remplacé", {"quantite": 0}),
    ("compresseur remplacé", {"quantite": -3}),
    ("compresseur remplacé", {"quantite": 9999999}),
])
def test_le_texte_prime_sur_le_modele(monkeypatch, texte, piece):
    lecture = {**LECTURE, "pieces": [{**LECTURE["pieces"][0], "marque_dite": None, **piece}]}
    brancher(monkeypatch, "openrouter", lambda r: httpx.Response(200, json=reponse("openrouter", json.dumps(lecture))))
    ticket = comprendre(texte)
    assert ticket.mode == "ia"
    assert ticket.pieces == []
    assert ticket.a_confirmer


def test_tournure_inconnue_des_regles_laissee_au_modele(monkeypatch):
    lecture = {**LECTURE, "pieces": [{**LECTURE["pieces"][0], "extrait": "le compresseur est neuf"}]}
    brancher(monkeypatch, "openrouter", lambda r: httpx.Response(200, json=reponse("openrouter", json.dumps(lecture))))
    assert refs(comprendre("le compresseur est neuf, un Kalda 107, ça tourne").pieces) == ["COMP-KAL-107"]


@pytest.mark.parametrize("piece, attendue", [
    ({"marque_dite": "kalda cent"}, "COMP-KAL-100"), ({"marque_dite": "Kalda cent sept"}, "COMP-KAL-107"),
    ({"marque_dite": "cent", "reference_dite": None}, "COMP-KAL-100"), ({"marque_dite": None, "reference_dite": "kalda cent"}, "COMP-KAL-100"),
    ({"marque_dite": None, "reference_dite": "comp kal cent sept"}, "COMP-KAL-107"),
    ({"marque_dite": "polarys", "reference_dite": "cent"}, "COMP-POL-100"),
    ({"marque_dite": None, "extrait": "le compresseur, un polarys cent"}, "COMP-POL-100"),
])
def test_nombre_en_lettres_rendu_par_le_modele(monkeypatch, piece, attendue):
    lecture = {**LECTURE, "pieces": [{**LECTURE["pieces"][0], "extrait": "le compresseur", **piece}]}
    brancher(monkeypatch, "anthropic", lambda r: httpx.Response(200, json=reponse("anthropic", json.dumps(lecture))))
    numero = "cent sept" if attendue.endswith("107") else "cent"
    lue = comprendre(f"j'ai changé le compresseur, un polarys {numero}, ça marche").pieces[0]
    assert (lue.reference, lue.confiance) == (attendue, 1)


def test_numero_oublie_par_le_modele_relu_dans_le_texte(monkeypatch):
    lecture = {**LECTURE, "duree_minutes": 40, "pieces": [{**LECTURE["pieces"][0], "extrait": "le compresseur a grillé", "marque_dite": None}]}
    brancher(monkeypatch, "anthropic", lambda r: httpx.Response(200, json=reponse("anthropic", json.dumps(lecture))))
    ticket = comprendre("le compresseur a grillé, remplacé par un cent sept, ça marche, quarante minutes")
    assert refs(ticket.pieces) == ["COMP-KAL-107"]
    assert ticket.duree_heures == 0.67


def test_reference_dictee_jamais_dite_reprise_du_dossier():
    ticket = comprendre("j'ai changé le compresseur, le kalda cent", connues=["COMP-KAL-100"])
    assert refs(ticket.pieces) == ["COMP-KAL-100"]
    assert not any("reprise du dossier" in question for question in ticket.a_confirmer)


def test_numero_dicte_prime_sur_la_reference_du_dossier():
    assert refs(comprendre("j'ai changé le compresseur, le kalda cent sept", connues=["COMP-KAL-100"]).pieces) == ["COMP-KAL-107"]


def test_choix_de_la_marque_de_la_machine_en_tete(monkeypatch):
    lecture = {**LECTURE, "pieces": [{**LECTURE["pieces"][0], "extrait": "le compresseur", "marque_dite": "numéro cent"}]}
    brancher(monkeypatch, "anthropic", lambda r: httpx.Response(200, json=reponse("anthropic", json.dumps(lecture))))
    piece = comprendre("j'ai changé le compresseur, numéro cent", {"marque": None}).pieces[0]
    assert [c.reference for c in piece.choix] == ["COMP-KAL-100", "COMP-POL-100"]
    polarys = comprendre("j'ai changé le compresseur, numéro cent", {"type": "vitrine", "marque": "Polarys"}).pieces[0]
    assert polarys.reference == "COMP-POL-100"


def test_fournisseur_injoignable_dit_simplement(monkeypatch):
    def refuser(requete):
        raise httpx.ConnectTimeout("handshake 10.0.0.1", request=requete)
    brancher(monkeypatch, "anthropic", refuser)
    assert comprendre("rien").motif_secours == "IA injoignable"


def test_delais_du_fournisseur(monkeypatch):
    delais = []

    def lent(requete):
        delais.append(requete.extensions["timeout"])
        time.sleep(0.5)
        return httpx.Response(200, json=reponse("anthropic", json.dumps(LECTURE)))

    brancher(monkeypatch, "anthropic", lent)
    assert (ia.DELAI_CONNEXION_S, ia.DELAI_TOTAL_S) == (2, 12)
    monkeypatch.setattr(ia, "DELAI_TOTAL_S", 0.1)
    depart = time.monotonic()
    assert comprendre("rien").motif_secours == "IA injoignable"
    assert time.monotonic() - depart < 0.4
    assert delais[0]["connect"] == 2


CLIENT = {"id": "C-1", "nom": "Boulangerie des Tests", "ville": "Lyon 3e"}


def glossaire_envoye(monkeypatch, machine, catalogue=CATALOGUE, frequentes=()):
    recues = []

    def traiter(requete):
        recues.append(json.loads(json.loads(requete.content)["messages"][0]["content"]))
        return httpx.Response(200, json=reponse("anthropic", json.dumps({**LECTURE, "pieces": []})))

    brancher(monkeypatch, "anthropic", traiter)
    ia.comprendre("rien", machine, catalogue, frequentes=frequentes, client=CLIENT)
    return recues[0]["glossaire"]


def test_glossaire_borne_au_dossier(monkeypatch):
    machine = {"id": "EQ-1", "type": "vitrine", "marque": "Kalda", "modele": "KAL-VR100", "source": "parc.csv, ligne 3"}
    glossaire = glossaire_envoye(monkeypatch, machine)
    pieces = glossaire.pop("pieces")
    assert glossaire == {"client": "Boulangerie des Tests", "site": "Lyon 3e", "marque": "Kalda", "modele": "KAL-VR100"}
    assert set(pieces) == {"COMP-KAL-100", "COMP-KAL-107", "REGUL-KAL-100", "JOINT-UNI-100", "FLUID-UNI-100"}


def test_glossaire_sans_marque_connue(monkeypatch):
    glossaire = glossaire_envoye(monkeypatch, {"type": "la vitrine du sous-sol", "marque": None}, frequentes=["COMP-POL-100"])
    assert glossaire["marque"] == ["Kalda", "Polarys"]
    assert next(iter(glossaire["pieces"])) == "COMP-POL-100"


@pytest.mark.parametrize("texte, reference", [
    ("j'ai changé le compresseur, le calda sans", "COMP-KAL-100"), ("compresseur remplacé, un polaris cent", "COMP-POL-100")])
def test_marque_deformee_sans_machine_identifiee(texte, reference):
    assert refs(comprendre(texte, {"type": "la vitrine du sous-sol", "marque": None}).pieces) == [reference]


def test_glossaire_de_40_pieces_au_plus_la_marque_et_les_plus_posees_d_abord(monkeypatch):
    sans_marque = [{"reference": f"JOINT-UNI-{n}", "libelle": "Joint", "famille": "JOINT", "marque": None} for n in range(200, 260)]
    glossaire = glossaire_envoye(monkeypatch, KALDA, CATALOGUE + sans_marque, ["JOINT-UNI-259"])
    assert len(glossaire["pieces"]) == 40
    assert list(glossaire["pieces"])[:4] == ["COMP-KAL-100", "COMP-KAL-107", "REGUL-KAL-100", "JOINT-UNI-259"]


@pytest.mark.parametrize("marque, texte, reference", [
    ("Kalda", "compresseur changé, un calda cent sept", "COMP-KAL-107"),
    ("Kalda", "j'ai changé le compresseur, le kalda sans", "COMP-KAL-100"),
    ("Kalda", "j'ai changé le compresseur, un calda sans sept, ça repart", "COMP-KAL-107"),
    ("Frigonord", "compresseur remplacé par un frigo vert cent sept", "COMP-FRI-107"),
    ("Frigonord", "compresseur remplacé par un frigo nord sans", "COMP-FRI-100"),
    ("Polarys", "compresseur remplacé, un polaris sans", "COMP-POL-100"),
])
def test_marque_deformee_par_la_dictee(marque, texte, reference):
    catalogue = CATALOGUE + [{"reference": f"COMP-{code}-{n}", "libelle": f"Compresseur {nom} {n}", "famille": "COMP", "marque": nom}
                             for code, nom, n in (("FRI", "Frigonord", 100), ("FRI", "Frigonord", 107), ("POL", "Polarys", 107))]
    assert refs(ia.comprendre(texte, {"type": "vitrine", "marque": marque}, catalogue).pieces) == [reference]


@pytest.mark.parametrize("texte", [
    "compresseur kalda remplacé sans problème", "j'ai changé le compresseur du frigo vert", "compresseur remplacé sur la kalda sans deux vis"])
def test_mots_ordinaires_pas_pris_pour_un_numero(texte):
    assert refs(comprendre(texte).pieces) == [None]


@pytest.mark.parametrize("dite", [{"reference_dite": "COMP-KAL-107"}, {"marque_dite": "Kalda 107"}])
def test_reference_du_glossaire_jamais_dite_est_ignoree(monkeypatch, dite):
    ticket = lire_avec_modele(monkeypatch, "compresseur remplacé", pieces=[
        {**piece_lue("compresseur remplacé", "posee"), "marque_dite": None, **dite}])
    assert refs(ticket.pieces) == [None]
    assert any("Référence à choisir" in question for question in ticket.a_confirmer)


@pytest.mark.parametrize("texte, extrait", [
    ("manque de gaz, j'ai refait le plein", "j'ai refait le plein"), ("manque de gaz, complété de deux kilos", "complété de deux kilos"),
    ("manque de gaz, refait la charge, deux kilos", "manque de gaz"), ("il faut dire que le gaz manquait, remise à niveau", "le gaz manquait"),
])
def test_verbe_inconnu_des_regles_n_annule_pas_la_pose_du_modele(monkeypatch, texte, extrait):
    ticket = lire_avec_modele(monkeypatch, texte, pieces=[piece_lue(extrait, "posee", 2, famille="FLUID", marque_dite=None)])
    assert refs(ticket.pieces) == ["FLUID-UNI-100"]


@pytest.mark.parametrize("texte", [
    "pas rechargé le gaz", "le gaz sera rechargé lundi", "pas complété le gaz", "j'ai pas fait l'appoint de gaz", "gaz à recharger"])
def test_fluide_nie_ou_futur_annule_la_pose_du_modele(monkeypatch, texte):
    ticket = lire_avec_modele(monkeypatch, texte, pieces=[piece_lue(texte, "posee", 2, famille="FLUID", marque_dite=None)])
    assert ticket.pieces == []
    assert comprendre(texte).pieces == []


@pytest.mark.parametrize("texte", ["fait l'appoint de gaz, 2 kg", "complété en fluide, 2 kg", "recharge de gaz 2 kg", "recharge fluide frigorigène 2 kg"])
def test_appoint_et_recharge_valent_pose(texte):
    assert [(p.reference, p.quantite) for p in comprendre(texte).pieces] == [("FLUID-UNI-100", 2)]


def test_recharge_hs_n_est_pas_une_pose():
    assert comprendre("recharge fluide frigorigène HS").pieces == []
    assert refs(comprendre("recharge fluide frigorigène usée, pas en stock, à commander").pieces_a_commander) == ["FLUID-UNI-100"]


def test_failli_changer_n_efface_pas_la_commande():
    ticket = comprendre("Compresseur HS. J'ai failli le changer mais c'était pas le bon. Il faut un Polarys cent.", {"marque": "Polarys"})
    assert ticket.pieces == []
    assert refs(ticket.pieces_a_commander) == ["COMP-POL-100"]


def lire_avec_modele(monkeypatch, texte, **lecture):
    contenu = json.dumps({**LECTURE, "pieces": [], **lecture})
    brancher(monkeypatch, "anthropic", lambda r: httpx.Response(200, json=reponse("anthropic", contenu)))
    return comprendre(texte)


@pytest.mark.parametrize("texte, minutes, heures, question", [
    ("une heure dix sur place", 70, 1.17, None), ("température bonne après quarante minutes", 40, None, "Durée sur place non dite"),
    ("une heure dix sur place", 110, 1.17, "Durée à confirmer : 1.17 h dans le texte, 1.83 h selon l'IA"), ("une heure le matin, deux heures le soir", 180, 3, "Durée à confirmer : 3 h"),
    ("arrivé à neuf heures, reparti à onze", 120, 2, "Durée à confirmer : 2 h"), ("toute la matinée", 240, None, "Durée sur place non dite"),
    ("Un JOINT-UNI-100 remplacé. Ça marche.", 120, None, "Durée sur place non dite"),
])
def test_duree_du_modele_confrontee_au_texte(monkeypatch, texte, minutes, heures, question):
    ticket = lire_avec_modele(monkeypatch, texte, duree_minutes=minutes)
    assert ticket.duree_heures == heures
    assert [q for q in ticket.a_confirmer if q.startswith("Durée")] == ([question] if question else [])


def piece_lue(extrait, etat, quantite=1, **reste):
    return {"extrait": extrait, "famille": "COMP", "reference_dite": None, "marque_dite": "Kalda 100", "quantite": quantite, "etat": etat, **reste}


@pytest.mark.parametrize("marque", ["Kalda 100", None])
def test_piece_citee_deux_fois_commandee_une_fois(monkeypatch, marque):
    texte = "le compresseur est mort, faut commander le compresseur"
    ticket = lire_avec_modele(monkeypatch, texte, pieces=[
        piece_lue("le compresseur est mort", "a_commander", marque_dite=marque),
        piece_lue("faut commander le compresseur", "a_commander", marque_dite=marque)])
    assert len(ticket.pieces_a_commander) == 1
    assert len(ticket.a_confirmer) == len(set(ticket.a_confirmer))


@pytest.mark.parametrize("texte", [
    "Je n'ai changé que le joint JOINT-UNI-100, pas le compresseur COMP-KAL-100", "changé le joint JOINT-UNI-100 mais pas le compresseur COMP-KAL-100",
    "changé le joint JOINT-UNI-100 pas le COMP-KAL-100", "joint JOINT-UNI-100 remplacé, ni le compresseur COMP-KAL-100",
    "j'ai tout remplacé, le joint JOINT-UNI-100, sauf le compresseur COMP-KAL-100", "remplacé le joint JOINT-UNI-100 sans changer le compresseur COMP-KAL-100",
    "remplacé le joint JOINT-UNI-100 sans toucher au compresseur COMP-KAL-100", "J'ai changé le joint JOINT-UNI-100, le compresseur COMP-KAL-100 non",
    "pas le compresseur COMP-KAL-100, j'ai changé le joint JOINT-UNI-100", "joint JOINT-UNI-100 changé, hormis le compresseur COMP-KAL-100",
])
def test_piece_exclue_jamais_facturee(monkeypatch, texte):
    secours = comprendre(texte)
    assert refs(secours.pieces) == ["JOINT-UNI-100"]
    assert any("COMP-KAL-100" in question for question in secours.a_confirmer)
    lu = lire_avec_modele(monkeypatch, texte, pieces=[
        piece_lue("JOINT-UNI-100", "posee", famille="JOINT", marque_dite=None, reference_dite="JOINT-UNI-100"),
        piece_lue("COMP-KAL-100", "posee", marque_dite=None, reference_dite="COMP-KAL-100")])
    assert refs(lu.pieces) == ["JOINT-UNI-100"]


@pytest.mark.parametrize("texte", [
    "Remplacement du COMP-KAL-100 annulé. Une heure sur place. Tout remarche.", "Remplacement du COMP-KAL-100 reporté",
    "remplacement du COMP-KAL-100, reporté à lundi", "changement du COMP-KAL-100 non effectué", "pose du COMP-KAL-100 pas faite",
    "remplacement du COMP-KAL-100 remis à plus tard", "remplacement du COMP-KAL-100 ajourné", "COMP-KAL-100 : remplacement abandonné",
])
def test_travail_annule_ou_reporte_n_est_pas_une_pose(monkeypatch, texte):
    assert comprendre(texte).pieces == []
    lu = lire_avec_modele(monkeypatch, texte, pieces=[piece_lue("COMP-KAL-100", "posee", marque_dite=None, reference_dite="COMP-KAL-100")])
    assert lu.pieces == []


@pytest.mark.parametrize("texte", [
    "compresseur COMP-KAL-100 remplacé, pas de fuite, ça marche", "compresseur COMP-KAL-100 remplacé, sans problème",
    "ça marchait pas, compresseur COMP-KAL-100 remplacé", "compresseur COMP-KAL-100 changé, ni fuite ni bruit",
])
def test_negation_ailleurs_n_efface_pas_la_pose(texte):
    assert refs(comprendre(texte).pieces) == ["COMP-KAL-100"]


@pytest.mark.parametrize("texte", [
    "Tout fonctionne. Le client a refusé le devis.", "le client refuse tout devis", "le devis a été refusé", "devis annulé", "le client ne veut plus de devis",
    "il a pas voulu de devis", "aucun devis", "devis pas nécessaire", "le patron décline le devis", "pas la peine de faire un devis",
])
def test_devis_refuse_n_est_pas_une_demande(monkeypatch, texte):
    assert comprendre(texte).demande_devis is None
    assert lire_avec_modele(monkeypatch, texte, devis_objet="Une vitrine neuve").demande_devis is None


@pytest.mark.parametrize("texte, objet", [
    ("la vitrine ne marche plus il faut un devis pour la remplacer", "La remplacer"), ("devis pour un four qui ne chauffe plus", "Un four qui ne chauffe plus"),
    ("Il a refusé le devis du four. Il veut un devis pour une vitrine.", "Une vitrine"), ("le client a refusé le devis, il veut un devis pour un four", "Un four"),
])
def test_demande_de_devis_malgre_une_negation(texte, objet):
    assert comprendre(texte).demande_devis.objet == objet


def test_objet_de_devis_sans_le_mot_laisse_au_modele(monkeypatch):
    assert lire_avec_modele(monkeypatch, "proposez-leur une armoire neuve", devis_objet="Une armoire neuve").demande_devis


@pytest.mark.parametrize("texte, proposee, retenue, questionnee", [
    ("Un JOINT-UNI-100 remplacé. Ça marche.", 9, 1, True), ("deux JOINT-UNI-100 remplacés", 1, 2, True), ("JOINT-UNI-100 remplacés", 4, 1, True),
    ("JOINT-UNI-100 remplacés, quatre heures sur place", 4, 1, True), ("un JOINT-UNI-100 remplacé, deux sondes contrôlées", 2, 1, True),
    ("deux JOINT-UNI-100 remplacés", 2, 2, False), ("JOINT-UNI-100 remplacés, quatre en tout", 4, 4, False), ("JOINT-UNI-100 remplacé", 1, 1, False),
])
def test_quantite_du_modele_confrontee_au_texte(monkeypatch, texte, proposee, retenue, questionnee):
    ticket = lire_avec_modele(monkeypatch, texte, pieces=[
        piece_lue("JOINT-UNI-100", "posee", proposee, famille="JOINT", marque_dite=None, reference_dite="JOINT-UNI-100")])
    assert [p.quantite for p in ticket.pieces] == [retenue]
    assert any(question.startswith("Quantité") for question in ticket.a_confirmer) == questionnee


def test_piece_posee_citee_deux_fois_jamais_facturee_deux_fois(monkeypatch):
    ticket = lire_avec_modele(monkeypatch, "compresseur changé, c'est le compresseur du bas, remplacé", pieces=[
        piece_lue("compresseur changé", "posee"), piece_lue("c'est le compresseur du bas", "posee")])
    assert [p.quantite for p in ticket.pieces] == [1]
    assert any("citée plusieurs fois" in question for question in ticket.a_confirmer)


def test_fluide_lu_par_le_modele(monkeypatch):
    ticket = lire_avec_modele(monkeypatch, "manque de gaz, j'ai rechargé un kilo et demi de fluide", pieces=[
        piece_lue("rechargé un kilo et demi de fluide", "posee", 1.5, famille="FLUID", marque_dite=None)])
    assert [(p.reference, p.quantite) for p in ticket.pieces] == [("FLUID-UNI-100", 1.5)]


def test_negation_orale_prime_sur_le_modele(monkeypatch):
    ticket = lire_avec_modele(monkeypatch, "compresseur mort, je le change pas", pieces=[piece_lue("compresseur mort", "posee")])
    assert ticket.pieces == []


@pytest.mark.parametrize("erreur, echecs, essais, mode", [
    (httpx.ConnectTimeout, 2, 3, "ia"), (httpx.ConnectError, 1, 2, "ia"), (httpx.ConnectTimeout, 9, 3, "secours"),
    (httpx.ReadTimeout, 9, 1, "secours"), (httpx.RemoteProtocolError, 9, 1, "secours"),
])
def test_seule_la_connexion_est_reessayee(monkeypatch, erreur, echecs, essais, mode):
    recues = []

    def traiter(requete):
        recues.append(requete)
        if len(recues) <= echecs:
            raise erreur("réseau", request=requete)
        return httpx.Response(200, json=reponse("anthropic", json.dumps(LECTURE)))

    brancher(monkeypatch, "anthropic", traiter)
    assert (comprendre("compresseur remplacé").mode, len(recues)) == (mode, essais)


def expirer(requete):
    raise httpx.ReadTimeout("trop long", request=requete)


@pytest.mark.parametrize("traiter", [
    lambda r: httpx.Response(200, json=reponse("anthropic", "ceci n'est pas du JSON")),
    lambda r: httpx.Response(200, json=reponse("anthropic", json.dumps({**LECTURE, "total_ht": 99}))),
    lambda r: httpx.Response(200, json={"stop_reason": "refusal", "content": []}),
    lambda r: httpx.Response(401, json={"error": "clé"}),
    lambda r: httpx.Response(200, text="<html>"),
    expirer,
])
def test_echec_du_fournisseur_bascule_en_secours(monkeypatch, traiter):
    brancher(monkeypatch, "anthropic", traiter)
    ticket = comprendre("compresseur remplacé COMP-KAL-100")
    assert ticket.mode == "secours"
    assert ticket.motif_secours
    assert "cle-de-test" not in ticket.motif_secours
    assert refs(ticket.pieces) == ["COMP-KAL-100"]


@pytest.mark.parametrize("traiter, attendu", [
    (lambda r: httpx.Response(402, text="refus pour cle-de-test : digicode 4321"), "HTTP 402, HTTPStatusError"),
    (lambda r: httpx.Response(200, json=reponse("openrouter", '{"pieces": "digicode 4321"}')), "ValidationError"),
])
def test_journal_sans_dictee_ni_reponse_ni_cle(monkeypatch, caplog, traiter, attendu):
    brancher(monkeypatch, "openrouter", traiter)
    comprendre("digicode 4321, joint changé")
    assert "openrouter" in caplog.text and attendu in caplog.text
    assert "4321" not in caplog.text and "cle-de-test" not in caplog.text


def test_fournisseur_inconnu(monkeypatch):
    brancher(monkeypatch, "autre", expirer)
    assert "autre" in comprendre("rien").motif_secours
