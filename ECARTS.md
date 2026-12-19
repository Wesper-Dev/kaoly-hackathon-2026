# Écarts par rapport à SPEC.md

Une section par lot. Pour chaque écart : ce que dit la spec, ce qui a été fait, pourquoi.

## Lot A — Moteur

## Lot B — IA et API

## Lot C — Écrans

## Lot D — Mise en ligne

- **Dossier `docker/` ajouté** (§ 4 ne le prévoit pas) : script de démarrage, page d'attente et test de l'image.
- **Page d'attente** si l'API, la base ou les écrans manquent dans l'image. `/api/sante` répond alors
  `"etat": "attente"` et nomme ce qui manque ; les autres routes `/api` répondent 503. Si les trois sont présents
  mais que l'API plante, le conteneur s'arrête : Render garde la version précédente.
- **La copie de travail vit dans `/travail`**, hors du dépôt, et repart de zéro à chaque démarrage.
- **`docs/CONTRAT.md`, `docs/DEPLOIEMENT.md` et `.github/workflows/ci.yml` ajoutés** à la demande de la session pilote.
