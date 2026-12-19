# Relais — Le relevé à deux encres
## Jetons Tailwind à reprendre dans le thème existant de `src/styles.css`
```css
@theme {
  --color-papier:#F7F5EE; --color-feuille:#FFFFFF; --color-encre:#1C2028; --color-gris:#555A61;
  --color-filet:#D5D4CD; --color-contour:#777A7F; --color-relais:#1845B8; --color-relais-fonce:#11338B; --color-relais-clair:#E9EEFC;
  --color-serie-idf:var(--color-encre); --color-serie-lyon:var(--color-relais); --color-posee:#D7E3FF; --color-commande:#DDDBD3;
  --color-alerte:var(--color-encre); --color-alerte-clair:#E9E7DF; --color-refus:var(--color-encre); --color-refus-clair:#DDDBD3;
  --font-titre:Georgia,"Times New Roman",serif; --font-sans:"Public Sans Variable",system-ui,sans-serif;
  --text-titre:clamp(34px,4vw,54px); --text-section:clamp(22px,2vw,28px); --text-marque:32px;
  --text-chiffre:clamp(26px,3vw,42px); --text-total:clamp(36px,4vw,56px); --text-note:14px; --text-corps:16px;
  --spacing:4px; --spacing-cible:44px; --container-releve:1200px; --spacing-marge:clamp(16px,3vw,32px);
  --radius-xl:0px; --radius-lg:4px; --radius-etiquette:2px; --shadow-feuille:none;
  --trait:1px solid var(--color-filet); --regle:2px solid var(--color-encre); --solde:4px double var(--color-encre);
}
```
Le papier ivoire porte les titres comme un journal financier. L’encre noire pose les faits, le bleu de stylo guide la main et distingue Lyon dans les comparaisons. Un double filet signe le relevé en tête et sous les totaux.
Contrastes WCAG vérifiés sur papier (encre 14,96, gris 6,37, bleu 7,45, contour 3,95), blanc sur bleu 8,13, bleu sur bleu clair 7,01, encre sur alerte 13,18. Filet décoratif uniquement.
Titres Georgia 400/1,08 à −0,03em, équilibrés. Corps Public Sans locale 400/1,5, 65ch max en prose, libellés 600, chiffres 700/1,1 à −0,03em, `lining-nums tabular-nums` partout.
Grille centrée `releve`, marge `marge`, 12 colonnes à 1440, gouttière 24, pile unique sous 768. Pas de 4, écarts 8/16/24/40 px. À 390, `min-w-0`, retour des libellés, montants intacts.
## Six composants — styles seuls, conserver contenu, DOM, rôles et formulaires
1. En-tête papier, Relais `marque` Georgia gras italique encre, nav 14/600, actif bleu souligné 3 px, bas `solde`. Pied aligné à gauche, `trait`, note grise.
2. Indicateur sur feuille blanche, sommet `regle`, angles droits, intérieur 24/16 px. Libellé 16 puis `chiffre` à 8 px, note grise à 4 px. Valeur indisponible en corps.
3. Tableau sur feuille, en-têtes note 600, lignes séparées par `trait`, 12 px verticaux, montants à droite. Total `total` + `solde`. Carte dossier identique, client 700, état à droite, référence en note dessous.
4. Principal blanc sur relais, survol relais-fonce, secondaire bleu sur feuille bord bleu, survol relais-clair. Rayon lg, 48 px, 16/600. Désactivé gris sur alerte-clair. Champs 16, bord contour, indicatif gris.
5. Formule Premium ou Essential en note 600 bleue sur relais-clair, rayon etiquette, 4 × 8 px. À vérifier encre sur alerte-clair, barre gauche bleue 4 px, refus double barre encre.
6. Vide en note grise alignée à gauche entre deux `trait`, 16 px verticaux. Toute cible ≥44 × 44 px, focus bleu 3 px décalé de 2 px. Aucune ombre, aucun dégradé.
## Premier regard
- Accueil — Promesse en deux lignes max sur grand écran, puis dictée et cas réel en diptyque 7/5, premier filet bleu.
- Dirigeant — Six indicateurs en 2 × 3, dans chaque paire Île-de-France encre et Lyon bleu côte à côte, chiffres sur une même ligne de base, idem sur mobile.
- À facturer — Montant urgent en bleu en tête des trois colonnes, délais en gras dans les lignes.
- Garanties — Avoirs encore dans les délais en bleu, historique en encre, date limite près du montant.
- Preuve — Écarts du mois à contrôler en `total`, agence et période proches, calcul et facture en vis-à-vis.
- Rentabilité — Gain net simulé en `total` sur double filet face aux hypothèses, signe toujours visible.
- Vision — Chiffres de rang existants en Georgia bleu 42 px, priorités en trois colonnes, statut lisible en note.
- Technicien — Micro bleu centré 144 px, photo secondaire pleine largeur, puis à la relecture pièce et quantité avant confirmation.
- Dossier — Total HT sur double filet, lignes et règles alignées, simulation sur papier et trace sous filet simple.
- Suivi client — État en `titre`, prochaine action immédiatement lisible dans une colonne de 65ch.
## Pop — Le récit du bon de Lyon
Les visages et les bulles font entrer le jury dans l’histoire du compresseur. La facture, les indicateurs et les formulaires gardent le relevé à deux encres.
```css
.relais-bd, .relais-trame {
  --pop-bleu:var(--color-relais,#1845B8); --pop-rouge:#E4002B; --pop-jaune:#FFD400;
  --pop-noir:#000000; --pop-blanc:#FFFFFF;
}
```
Encrage noir de 3 px, points de trame en quinconce, bulles blanches en Public Sans 850. Noir sur blanc 21 et noir sur jaune 14,67. Le rouge reste illustratif.
Accueil en trois cases de 400 × 260, empilées sous 820 px. Dirigeant et Preuve reprennent la trame seule sur 12 px avant le titre.
