"""Registre des règles de facturation : code -> (texte, clause qui la fonde)."""

GRILLE = "documents/grille_tarifaire_2026.md"
CONDITIONS = "documents/conditions_contrats_2026.md"

REGLES = {
    "DEPLACEMENT_HORS_CONTRAT": ("Déplacement au forfait.", f"{GRILLE}, « Déplacement (forfait) »"),
    "DEPLACEMENT_INCLUS": ("Déplacement inclus au contrat.", f"{CONDITIONS}, « Dépannage : déplacement »"),
    "DEPLACEMENT_RETOUR": ("Le déplacement d'un retour n'est jamais refacturé.",
                           f"{CONDITIONS}, « Retours (revisites) »"),
    "DEPLACEMENT_CLIENT_ABSENT": ("Client hors contrat absent au rendez-vous : déplacement dû.",
                                  f"{CONDITIONS}, « Client absent »"),
    "CLIENT_ABSENT_CONTRAT": ("Client sous contrat absent : rien à payer.", f"{CONDITIONS}, « Client absent »"),
    "MO_HORS_CONTRAT": ("Main-d'œuvre par demi-heure entamée, une heure minimum.",
                        f"{GRILLE}, « Main-d'œuvre facturée par demi-heure entamée, une heure minimum »"),
    "MO_SOUS_CONTRAT": ("Main-d'œuvre facturée avec cette formule, par demi-heure entamée, une heure minimum.",
                        f"{CONDITIONS}, « Dépannage : main-d'œuvre »"),
    "MO_INCLUSE": ("Main-d'œuvre incluse au contrat.", f"{CONDITIONS}, « Dépannage : main-d'œuvre »"),
    "MO_RETOUR_INCLUSE": ("La main-d'œuvre d'un retour n'est facturée qu'aux clients hors contrat.",
                          f"{CONDITIONS}, « Retours (revisites) »"),
    "PIECE_CATALOGUE": ("Pièce posée, au prix de vente du catalogue.", f"{GRILLE}, « Pièces : prix de vente du catalogue »"),
    "PIECE_INCLUSE": ("Pièce incluse au contrat.", f"{CONDITIONS}, « Dépannage : pièces »"),
    "CONTROLE_FORFAIT": ("Contrôle d'étanchéité réglementaire au forfait.",
                         f"{GRILLE}, « Contrôle d'étanchéité réglementaire (forfait) »"),
    "CONTROLE_INCLUS": ("Contrôle d'étanchéité inclus au contrat.",
                        f"{CONDITIONS}, « Contrôle d'étanchéité réglementaire »"),
    "VISITE_OFFERTE": ("Visite avant devis offerte.", f"{GRILLE}, « Visite avant devis »"),
}
