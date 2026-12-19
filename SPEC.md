# Relais — spécification de construction

Hackathon Kaoly, samedi 19/12/2026. Gel du code 17h00, dépôt 17h30.
Ce fichier est le contrat commun des quatre lots. Si un lot doit s'en écarter, il le note dans `ECARTS.md`.

## 1. Le produit en une phrase

Chez Brévane, chaque dossier client passe par huit métiers et n'appartient à personne.
Relais donne à chaque dossier un responsable et le fait avancer jusqu'à la validation de la facture.

## 2. Le parcours à démontrer (ordre de la démo)

1. Deux écrans ouverts sur le même dossier. Le service devis clique « Je prends » : son nom et l'heure
   apparaissent chez le conseiller sans recharger la page.
2. Le technicien dicte 30 secondes en français sur son téléphone (ou tape).
3. Relais retrouve client, machine, contrat et tarif, Paris ou Lyon.
4. Relais prépare la facture. Chaque ligne affiche sa règle : la machine, le contrat daté, le tarif.
5. La comptable valide, ou corrige. La correction est signée, datée, et resservie au dossier suivant.
6. Si la dictée contient une demande de devis, elle part le jour même vers le service devis.
7. Page de preuve : un mois clos à Lyon, recalculé en entier.
8. Moment d'argent : le bon réel `LY25-0646`, facturé 86 €, recalculé avec la pièce oubliée.

## 3. Règles non négociables

- L'IA comprend la dictée et rédige. **Elle ne calcule jamais un montant.**
- Tout montant sort d'une règle Python, avec son code, son texte et sa source (fichier, ligne ou clause).
- Rien ne part chez un client sans validation humaine. Ce soir, Relais **prépare**.
- Aucun chiffre codé en dur dans l'interface : tout vient de l'API, qui lit la base.
- Chaque information du dossier porte sa date de dernière mise à jour et sa source.
- Vocabulaire : « pseudonymisé », jamais « anonymisé ». Données 100 % synthétiques : l'écrire en pied de page.
- Interface en français, pensée d'abord pour le téléphone. README en anglais.
- Les pièges connus du jeu de données ne sont jamais présentés comme des trouvailles
  (voir `../starting/analyse/k2-pieges.md`).

## 4. Architecture

```
data/                  exports bruts des organisateurs (inchangés)
db/
  build_db.py          exports -> relais.sqlite (commande unique, reproductible)
  schema.sql           schéma lisible par le jury
  relais.sqlite        base de départ, versionnée, sans saisie de visiteur
backend/relais/
  connecteurs/         idf.py, lyon.py : un fichier par système source -> modèle commun
  modele.py            Client, Machine, Contrat, Intervention, Piece, Facture, Dossier, Evenement
  regles/              tarif.py, contrat.py, registre.py : fonctions pures, testées
  preuve.py            rejeu d'un mois clos
  ia.py                comprendre la dictée (fournisseur par variable d'environnement) + secours sans IA
  memoire.py           corrections signées, « qui d'autre ? »
  api.py               FastAPI
backend/tests/
frontend/              React + Vite + Tailwind, construit puis servi par FastAPI
docs/orchestration.md  schéma Mermaid de notre travail avec les agents
Dockerfile  render.yaml  README.md  ECARTS.md
```

Deux connecteurs, un seul modèle, un seul moteur : c'est la preuve de portabilité. Brancher une autre
entreprise revient à écrire un troisième connecteur et un fichier de règles.

## 5. Base de données (SQLite)

Tables de lecture, construites par `build_db.py` :
`client`, `machine`, `contrat`, `intervention`, `piece_posee`, `catalogue_piece`, `facture`,
`facture_ligne`, `salarie`, `planning`.
Chaque ligne garde `agence` (`idf` ou `lyon`), `id_source` et `fichier_source`.

Tables d'écriture, vides dans la base versionnée :
`dossier` (un par intervention, avec `responsable_id`), `evenement` (ligne de temps),
`ticket` (dictée structurée), `facture_preparee`, `facture_preparee_ligne`,
`demande_devis`, `correction`, `journal`.

Périmètre par défaut : 12 derniers mois des deux agences et planning du 1er au 5 décembre.
Base de départ sous 25 Mo. La base en ligne est une copie de travail ; `POST /api/demo/reset` la restaure.

## 6. API (JSON, préfixe `/api`)

| Méthode et route | Rôle |
|---|---|
| `GET /sante` | état, version, date de la base |
| `GET /dossiers?q=&agence=&etat=` | recherche (nom de client, numéro de bon, machine) |
| `GET /dossiers/{id}` | le dossier complet (voir ci-dessous) |
| `POST /dictee` `{texte, intervention_id}` | renvoie un `ticket` structuré, non enregistré |
| `POST /dossiers/{id}/ticket` `{ticket, auteur}` | le technicien confirme : enregistre et calcule |
| `GET /dossiers/{id}/facture` | facture préparée, lignes et règles |
| `POST /dossiers/{id}/facture/valider` `{auteur}` | validation humaine |
| `POST /dossiers/{id}/facture/corriger` `{ligne_id, champ, valeur, raison, auteur}` | correction mémorisée |
| `GET /corrections/{id}/qui-dautre` | dossiers où la même règle s'appliquerait, et euros en jeu (lecture seule) |
| `POST /dossiers/{id}/devis/prendre` `{auteur}` | « Je prends » |
| `GET /preuve?agence=lyon&mois=AAAA-MM` | rejeu du mois clos |
| `POST /demo/reset` | restaure la base de départ |

Forme d'un dossier :

```json
{
  "id": "LY25-0646", "agence": "lyon", "etat": "facture_a_valider", "maj": "2026-12-19T12:30:00",
  "client": {"id": "...", "nom": "...", "ville": "..."},
  "machine": {"id": "...", "type": "...", "marque": "...", "source": "..."},
  "contrat": {"formule": "...", "debut": "...", "fin": "...", "couvre": {"deplacement": true, "main_oeuvre": false, "pieces": false}, "source": "..."},
  "responsable": {"id": "...", "nom": "...", "role": "..."},
  "evenements": [{"type": "intervention", "date": "...", "auteur": "...", "texte": "...", "source": "..."}],
  "prochaine_action": {"libelle": "Valider la facture", "role": "comptabilite"},
  "facture_historique": {"numero": "...", "total_ht": 86.0},
  "facture_preparee": {
    "total_ht": 0, "tva": 0, "total_ttc": 0, "bloquee": false, "motif": null,
    "lignes": [{"id": 1, "libelle": "...", "quantite": 1, "prix_unitaire": 0, "montant": 0,
                "regle": {"code": "PIECE_CATALOGUE", "texte": "...", "source": "..."},
                "extrait_dictee": "compresseur remplacé"}]
  },
  "demande_devis": {"objet": "...", "etat": "transmise", "pris_par": null, "pris_le": null}
}
```

Forme d'un ticket (sortie de l'IA, toujours relue par le technicien) :

```json
{
  "pieces": [{"reference": "COMP-KAL-100", "libelle": "...", "quantite": 1, "confiance": 0.9, "extrait": "..."}],
  "duree_heures": 2.0,
  "resolu": true,
  "demande_devis": {"objet": "..."},
  "a_confirmer": ["quantité non dite pour ..."]
}
```

## 7. Les quatre lots

| Lot | Possède | Livre |
|---|---|---|
| A — Moteur | `db/`, `backend/relais/connecteurs`, `modele.py`, `regles/`, `preuve.py`, tests | base construite, règles testées, rejeu d'un mois clos, vérification ligne par ligne de `LY25-0646` |
| B — IA et API | `backend/relais/ia.py`, `memoire.py`, `api.py` | toutes les routes ; dans le premier quart d'heure, des routes qui renvoient des exemples figés pour débloquer le lot C |
| C — Écrans | `frontend/` | technicien (`/t`), dossier (`/d/:id`), preuve (`/preuve`), vision (`/vision`), accueil avec recherche |
| D — Mise en ligne | `Dockerfile`, `render.yaml`, `README.md`, `docs/` | image unique, déploiement Render, README des organisateurs rempli, schéma d'orchestration, contrôle `scripts/check_submission.py` |

Un lot ne modifie pas les dossiers d'un autre. Personne ne fait de `git commit` : l'intégration est faite
par la session pilote. Scripts de règles déjà écrits ce matin, à reprendre :
`../starting/analyse/scripts/kcash_*.py` et `kauto_facture.py`.

## 8. Fournisseur d'IA

Variables d'environnement, jamais dans le dépôt : `LLM_PROVIDER` (`openrouter` ou `anthropic`),
`LLM_API_KEY`, `LLM_MODEL`. Sans clé, ou si l'appel échoue, `ia.py` bascule sur un analyseur par règles
et le ticket porte `"mode": "secours"`, affiché à l'écran.

## 9. Preuve et chiffres

- Rejeu du mois clos : partir de **toutes** les interventions terminées, pas des factures.
  Classer chaque bon : juste, oublié, facturé à tort, à revoir, exclu (forfait, préventive, retard normal).
- Afficher séparément : couverture (part calculable sans revue), justesse (accord à 1 € près quand la
  facture existe), oublis confirmés en euros observés. Montrer au moins un faux positif écarté.
- Piège de jointure : 1 721 factures de Lyon sans référence de bon. Rapprocher par client, date et
  montant avant de conclure à un oubli.
- Chiffre annuel : **100 k€, présenté comme hypothèse** après décote de 30 %.
- Aucune durée en secondes ou en heures qui ne soit pas mesurée.

## 10. Critères d'acceptation

1. `docker build` puis `docker run` : l'application répond sur un seul port, interface et API.
2. En navigation privée, sans compte : rechercher un dossier, l'ouvrir, dicter ou taper, confirmer,
   voir la facture expliquée, valider, corriger, « Je prends ».
3. Deux navigateurs sur le même dossier se mettent à jour en une seconde environ.
4. `/preuve` s'affiche en moins de trois secondes.
5. `python db/build_db.py` reconstruit la base à l'identique à partir de `data/`.
6. `pytest` passe. `python3 scripts/check_submission.py --url <URL>` passe.
7. Aucune clé, aucun `localhost` en dur dans le frontend.

## 11. Calendrier

| Heure | Jalon |
|---|---|
| 12h45 | routes d'exemple en place, squelette déployé sur Render |
| 13h45 | parcours complet en local sur les vraies données |
| 14h30 | parcours complet en ligne, essayé sur téléphone |
| 15h00 | décision sur l'ajout « Qui d'autre ? » et sur la file des interventions sans compte rendu |
| 16h00 | tournage de la vidéo |
| 17h00 | gel ; contrôle en navigation privée |
| 17h15 | dépôt des cinq éléments sur BuilderBase |

## 12. Hors périmètre ce soir

Écriture dans Sellsy, Sage ou EBP ; relances ; chantiers et acomptes ; contrôles d'hiver ; photo d'un bon
papier ; comptes utilisateurs. Ils figurent sur la page `/vision`, étiquetés « non développé ».

## 13. Interfaces entre lots (Python)

Le lot A expose, le lot B appelle. Tant que A n'a pas livré, B renvoie des exemples figés de même forme.

```python
# backend/relais/modele.py
def ouvrir(chemin: str | None = None) -> sqlite3.Connection      # RELAIS_DB, sinon db/relais.sqlite
def charger_dossier(conn, dossier_id: str) -> dict               # forme du § 6
def chercher_dossiers(conn, q: str = "", agence: str = "", etat: str = "", limite: int = 30) -> list[dict]

# backend/relais/regles/__init__.py
def calculer_facture(conn, dossier_id: str, ticket: dict | None = None, corrections: list[dict] = ()) -> dict
#   -> facture_preparee du § 6 ; sans ticket, part des pièces et durées déjà saisies dans les exports

# backend/relais/preuve.py
def rejouer_mois(conn, agence: str, mois: str) -> dict
#   -> {"total", "exclus": {...}, "juste", "oublie", "a_tort", "a_revoir", "euros": {...}, "exemples": [...]}
```

Ports en local : API 8765, Vite 5183 (proxy `/api` vers 8765). Python géré par `uv`, projet dans
`backend/pyproject.toml` (lot B). `db/build_db.py` déclare ses dépendances en en-tête de script (PEP 723)
pour tourner avec `uv run db/build_db.py`. À l'exécution, le backend n'utilise que `sqlite3`, FastAPI et httpx.

## 14. Méthode

Spécification d'abord, test ensuite, code enfin. Chaque lot écrit ses tests à partir de ce fichier avant
l'implémentation, les fait échouer, puis les fait passer. Cas réels imposés au lot A (montants des
factures réellement émises, à retrouver à 1 € près) : `INT-IDF-2026-13872` = 470,12 € ;
`LY26-0646` = 626,12 € ; `LY26-2004` = 385,12 € ; `LY26-1260` = 471,12 € dus contre 540,12 € émis ;
`LY25-0646` : 86 € émis, pièce `COMP-KAL-100` oubliée. Ces valeurs viennent d'analyses de ce matin :
les revérifier dans les exports avant de les figer dans un test, et signaler tout écart.

## 15. Amendements (12h59)

**Ticket : pièce posée et pièce à commander sont deux champs.** Beaucoup de bons disent « HS, pas en
stock, à commander ». `pieces` ne contient que les pièces **posées** ; elles seules sont facturées.
`pieces_a_commander` (même forme, sans montant) alimente la suite du dossier et, s'il y a lieu, la demande
de devis. Une pièce dont la pose n'est pas certaine va dans `a_confirmer`, jamais dans `pieces`.

**Qualité du dépôt (des agents vérifient l'exécution réelle, l'exactitude des données et l'honnêteté).**
- Fonctions courtes à un seul rôle, noms du métier, erreurs explicites, aucun code mort, aucun commentaire
  qui répète le code. Routes fines ; tout calcul dans `regles/`, en fonctions pures sans accès à la base.
- Seuls les patrons réellement utilisés, nommés dans le README : Adapter (connecteurs), Strategy
  (fournisseur d'IA et secours), Repository (accès SQLite), règles composables.
- Le mode secours de l'IA est toujours visible à l'écran et dans la réponse. Tout exemple figé du lot B
  est supprimé avant 14h30 : c'est le premier motif de disqualification.
- README : un tableau « affirmation → fichier → test → route ou commande qui la prouve », un essai en
  60 secondes sur un vrai bon, une section « Known limits ».
- Aucun texte adressé aux IA qui notent.
- CI GitHub : ruff, pytest, construction du frontend (lot D).
