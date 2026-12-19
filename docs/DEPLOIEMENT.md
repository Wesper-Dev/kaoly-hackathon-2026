# Mettre Relais en ligne

L'application tient dans une seule image Docker : écrans, API et base de départ, sur un seul port (`PORT`).
L'application travaille sur une copie de la base de départ, dans `/travail`. Ce qui arrive au redémarrage dépend de
`RELAIS_DEMO` :

| `RELAIS_DEMO` | Au démarrage | Usage |
|---|---|---|
| `1` | La copie est refaite : **toutes les saisies sont effacées** | Démo publique, réglage de `render.yaml` |
| absente ou autre | La copie existante est gardée, et créée seulement si elle manque | Essai réel, **avec un volume sur `/travail`** |

## Avant de commencer

1. `docker/test_image.sh complet` se termine par `COMPLET`.
2. `db/relais.sqlite` est dans le commit : Render construit à partir de GitHub, pas de votre disque.
3. Le tout est poussé sur la branche à déployer.

## Boat : la version officielle

Adresse : <https://box-node-32ded083df3fbd11-8765.on.boat.dev>, sur une machine virtuelle Boat. L'IA réelle y est active depuis le 19 décembre 2026
à 15 h 11, et la machine ne s'endort pas. Boat et Render font tourner le même code applicatif, tiré du même dépôt.

**La machine s'arrête 12 heures après sa création, soit le 20 décembre 2026 vers 02 h 56 (heure de Paris).** L'adresse ne répond
plus ensuite. Pour repousser l'arrêt, avant cette heure : `boat extend ID --hours 12`. Commande non essayée ici ; le temps de
machine peut être facturé.

1. Sur votre ordinateur, créer la machine sans aucun secret du compte, puis y ouvrir un terminal :
   ```sh
   boat new --no-env --name relais      # affiche l'identifiant, noté ID ci-dessous
   boat ssh ID
   ```
2. Sur la machine, construire l'image à partir du dépôt public :
   ```sh
   git clone https://github.com/Wesper-Dev/kaoly-hackathon-2026.git && cd kaoly-hackathon-2026
   docker build -t relais .
   ```
3. Sur la machine, créer le fichier de réglages, lisible par vous seul et hors du dépôt, puis lancer :
   ```sh
   ( umask 077
     printf 'PORT=8765\nRELAIS_DEMO=1\nRELAIS_SECRET=%s\nRELAIS_RESET_JETON=%s\n' \
       "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" > ~/relais.env )
   docker run -d --name relais --restart unless-stopped -p 8765:8765 --env-file ~/relais.env relais
   ```
   Pour activer l'IA, ajouter `LLM_PROVIDER=anthropic`, `LLM_MODEL=claude-sonnet-5-5` et `LLM_API_KEY=…` dans `~/relais.env`. Le conteneur ne relit ce fichier
   qu'à sa création : `docker rm -f relais`, puis la même commande `docker run`. **Cela efface les saisies de la démo.**
4. Sur votre ordinateur, publier le port, puis contrôler :
   ```sh
   boat host ID 8765 --public           # affiche l'adresse HTTPS
   curl -s https://ADRESSE/api/sante
   python3 scripts/check_submission.py --url https://ADRESSE
   ```

Un `git push` ne met pas cette version à jour : refaire `git pull`, `docker build`, `docker rm -f relais` et `docker run` sur
la machine.

**Remettre la démo à zéro**, ce qui efface les saisies de tous les visiteurs. Sur la machine :
```sh
curl -X POST -H "X-Relais-Reset: $(sed -n 's/^RELAIS_RESET_JETON=//p' ~/relais.env)" http://127.0.0.1:8765/api/demo/reset
```

## Render, clic par clic : la version de secours

Adresse : <https://relais-6uz3.onrender.com>, sur l'offre gratuite : elle s'endort après 15 minutes sans visite. Contrôlée le 19 décembre 2026 à 15 h 10 : IA active, remise à zéro refusée sans jeton, contrôle des
organisateurs réussi. Le paiement y est inactif : pas de clé Stripe de test.

1. Ouvrir <https://dashboard.render.com> et se connecter avec GitHub.
2. En haut à droite : **New**, puis **Blueprint**.
3. À côté du dépôt `kaoly-hackathon-2026`, cliquer **Connect**. S'il n'apparaît pas, autoriser Render à lire ce
   dépôt dans GitHub, puis revenir.
4. **Blueprint Name** : `relais`. **Branch** : `main`. Laisser **Blueprint Path** vide : `render.yaml` est à la racine.
5. Six variables à connaître. **Render ne demande que les deux clés** ; le reste est déjà réglé :

   | Variable | Valeur |
   |---|---|
   | `LLM_API_KEY` | **à saisir** : une clé Anthropic, collée ici et nulle part ailleurs |
   | `STRIPE_SECRET_KEY` | **à saisir** : une clé de test, **qui commence par `sk_test_`** ; toute autre clé est refusée |
   | `LLM_PROVIDER` | déjà réglé : `anthropic` (`openrouter` est aussi accepté) |
   | `LLM_MODEL` | déjà réglé : `claude-sonnet-5-5`, le modèle conseillé |
   | `RELAIS_SECRET` | rien à saisir : Render génère ce secret, qui signe les liens de suivi client |
   | `RELAIS_RESET_JETON` | rien à saisir : Render génère ce jeton, exigé pour remettre la démo à zéro |

   Sans clé d'IA valable, l'application fonctionne en mode secours et l'affiche. Sans clé Stripe de test, le lien de
   paiement reste inactif. `RELAIS_DEMO=1` est déjà fixé dans `render.yaml` : il autorise la remise à zéro de la démo.

   **Service déjà créé ?** Render ignore les nouvelles variables sans valeur : ajouter `STRIPE_SECRET_KEY` à la main dans
   l'onglet **Environment**, et vérifier que les cinq autres y figurent avec les valeurs ci-dessus.
   **Remettre la démo à zéro**, ce qui efface les saisies de tous les visiteurs. Lire le jeton dans Render, onglet
   **Environment**, et ne jamais l'écrire dans le dépôt :
   ```sh
   RELAIS_RESET_JETON='jeton lu dans Render'
   curl -X POST -H "X-Relais-Reset: $RELAIS_RESET_JETON" https://ADRESSE/api/demo/reset
   ```
   Sans cette variable sur le service, n'importe qui peut remettre la démo à zéro.
6. Cliquer **Deploy Blueprint**. Ouvrir le service `relais`, onglet **Logs**, et attendre qu'il passe à **Live**.
7. Copier l'adresse `https://….onrender.com` affichée en haut du service.
8. Contrôler :
   ```
   curl -s https://ADRESSE/api/sante      # doit dire "secret configuré", et "actif (mode test)" si la clé Stripe est posée
   python3 scripts/check_submission.py --url https://ADRESSE
   ```
   Ce contrôle, fourni par les organisateurs, affiche « ALL CHECKS PASSED » **même si le `README.md` contient encore des TODO**,
   et il ne teste pas l'adresse sans `--url`. Vérifier à part : `grep -n TODO README.md` ne doit plus rien afficher.

   Puis ouvrir l'adresse en navigation privée, sur ordinateur et sur téléphone.
9. Reporter l'adresse dans le `README.md`.

Chaque `git push` sur la branche redéploie. Si la nouvelle version ne répond pas sur `/api/sante`, Render garde
l'ancienne.

### Avant une démonstration : quitter l'offre gratuite

L'offre gratuite met le service en veille après 15 minutes sans visite ; le réveil prend environ une minute et
efface les saisies. Elle ne donne que 0,1 processeur. Pour l'éviter :
service `relais`, menu **Settings**, rubrique **Instance Type**, choisir une offre payante à 0,5 processeur et 512 Mo ou plus.
Vérifier le prix affiché avant de confirmer. Reporter aussi ce choix dans `render.yaml` (`plan: 0.5c-512mb`), sinon la
prochaine synchronisation du Blueprint remettrait `free`.

### Changer une clé plus tard

Service `relais`, onglet **Environment**, modifier la valeur, **Save Changes**. Render ignore les variables
`sync: false` d'un Blueprint déjà créé : il faut passer par cet écran. Pour changer de modèle ou de fournisseur, modifier
plutôt `render.yaml` : une synchronisation du Blueprint y ramènerait ces deux valeurs.

## La même image sur un VPS, avec Docker et Caddy

Il faut un serveur Linux avec Docker, un nom de domaine dont l'enregistrement DNS A pointe vers lui, et les ports 80 et
443 ouverts.

```sh
git clone https://github.com/Wesper-Dev/kaoly-hackathon-2026.git relais && cd relais
docker build -t relais .

# Clé hors du dépôt, lisible par vous seul
install -m 600 /dev/null ~/relais.env
nano ~/relais.env          # une variable par ligne : LLM_PROVIDER=anthropic, LLM_MODEL=claude-sonnet-5-5, LLM_API_KEY=…,
                           # STRIPE_SECRET_KEY=sk_test_…, RELAIS_SECRET=… (valeur : openssl rand -base64 32)

docker network create web
docker run -d --name relais --network web --restart unless-stopped \
  -v relais_travail:/travail --env-file ~/relais.env relais
```

`~/Caddyfile` (Caddy obtient et renouvelle seul le certificat HTTPS) :

```
relais.votre-domaine.fr {
    reverse_proxy relais:8765
}
```

```sh
docker run -d --name caddy --network web --restart unless-stopped -p 80:80 -p 443:443 \
  -v ~/Caddyfile:/etc/caddy/Caddyfile:ro -v caddy_data:/data caddy:2
curl -s https://relais.votre-domaine.fr/api/sante
```

Mettre à jour :

```sh
git pull && docker build -t relais . && docker rm -f relais
docker run -d --name relais --network web --restart unless-stopped \
  -v relais_travail:/travail --env-file ~/relais.env relais
```

### Garder les saisies

Le volume `relais_travail` garde tickets, factures validées et corrections quand le conteneur redémarre ou est remplacé.
Ne pas mettre `RELAIS_DEMO=1` dans `relais.env` : la copie serait effacée à chaque démarrage, volume ou non.

- **Sauvegarder** (arrêt de quelques secondes, pour une copie cohérente) :
  ```sh
  docker stop relais && docker cp relais:/travail/relais.sqlite ~/relais-$(date +%F).sqlite && docker start relais
  ```
- **Limite** : de nouveaux exports ou une nouvelle structure de base n'entrent pas dans une copie existante. Il n'y a pas
  encore de migration : repartir d'un volume neuf fait perdre les saisies.

## En cas de problème

| Symptôme | Cause probable |
|---|---|
| Page « Relais arrive » | L'API, la base ou les écrans manquent dans le commit ; `/api/sante` dit lesquels |
| Le déploiement échoue sur le contrôle de santé | L'API ne démarre pas : lire l'onglet **Logs** |
| « Mode secours » affiché | Clé absente, refusée, ou fournisseur injoignable |
| Les saisies ont disparu | Avec `RELAIS_DEMO=1`, c'est prévu à chaque redémarrage ou réveil. Sinon, vérifier le volume sur `/travail` |

Le parcours Render décrit ici suit la documentation du 19/12/2026 ; il n'a pas encore été exécuté.
Pour le VPS, le couple Docker + Caddy a été essayé en local en HTTP ; ni un vrai serveur, ni le certificat HTTPS ne l'ont été.
