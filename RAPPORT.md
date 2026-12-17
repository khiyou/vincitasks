# Rapport de TP – CI/CD M1

Nom(s) :
Dépôt : https://github.com/khiyou/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

Travail en trinôme : @khiyou, @LuBoys, @grekszdalma.

### Règles de protection choisies et justification

Ruleset actif sur main :

- Restrict deletions / Block force pushes : on ne peut ni supprimer main ni réécrire son historique.
- PR obligatoire, 1 approbation : tout code est relu par un autre membre du trinôme avant la fusion.
- Dismiss stale approvals : une approbation ne couvre pas du code ajouté après la relecture.
- Review from Code Owners : les responsables désignés valident, notamment les workflows CI.
- Conversation resolution : aucune remarque de revue ne reste ignorée.
- Bypass list vide : personne, administrateur compris, ne contourne ces règles.

### Preuve du refus de push direct (capture)

Un commit poussé directement sur `main` est refusé avec l'erreur `GH013: Repository rule violations` (« Changes must be made through a pull request »). Le commit local a ensuite été annulé avec `git reset --hard origin/main`.

![Push direct refusé](captures/etape4-push-refuse.png)

### TP 1B – Premier pipeline

**Étape 8 – Exécution.** Le premier pipeline (un seul job `test`) dure **21 s** au total, dont **17 s** pour le job et **6 s** pour `pip install`.

![Job du premier pipeline](captures/etape8-job-premier-pipeline.png)

**Étape 9 – Test cassé.** Avec `test_health` modifié pour attendre `"ko"`, le job échoue en 10 s. Dans les logs, la ligne qui donne la cause est :
`FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'`.
Après `git revert HEAD`, le pipeline repasse au vert.

![Log de l'échec](captures/etape9-log-echec.png)
![Retour au vert](captures/etape9-retour-au-vert.png)

**Délai de retour.** Entre le push et l'échec affiché sur la PR, il s'est écoulé environ __ s. Ce délai est important : plus l'équipe apprend vite qu'un changement casse quelque chose, moins l'erreur coûte cher à corriger, et moins elle risque d'atteindre `main` ou la production.

### TP 1C – Industrialisation

**Étape 10 – Jobs et matrice.** Le workflow a maintenant un job `Lint (ruff)` et un job `Tests` qui dépend de lui (`needs: lint`) et tourne sur Python 3.11 et 3.12. Le rapport JUnit est archivé même en cas d'échec (`if: always()`), soit 2 artefacts par exécution. Les permissions sont limitées à `contents: read`.

**Étape 11 – Cache pip.** Durée de l'étape `pip install` :

- Sans cache : __ s (pipeline total : 52 s)
- Avec cache, 1er passage : __ s (pipeline total : 30 s)
- Avec cache, 2e passage : __ s (pipeline total : 40 s)

Le premier passage remplit le cache, et les suivants le réutilisent au lieu de tout retélécharger. La durée totale varie aussi avec la disponibilité des machines GitHub (le lint seul passe de 10 s à 18 s), donc c'est la durée de `pip install` qu'il faut comparer.

![Sans cache](captures/etape11-sans-cache.png)
![Cache, 1er passage](captures/etape11-cache-passage1.png)
![Cache, 2e passage](captures/etape11-cache-passage2.png)

**Étape 12 – Checks obligatoires.** Le ruleset de `main` exige les checks `Lint (ruff)`, `Tests (Python 3.11)` et `Tests (Python 3.12)`, ainsi qu'une branche à jour avant la fusion. Une PR dont un test échoue ne peut plus être fusionnée.

![PR bloquée par un test en échec](captures/etape12-pr-bloquee.png)

**Étape 13 – Badge et concurrence.** Le badge CI est affiché en haut du README. Le bloc `concurrency` annule l'exécution en cours quand un nouveau commit est poussé sur la même branche, ce qui évite de consommer des minutes de CI pour un commit déjà dépassé.

### Difficultés rencontrées

- L'installation de python 3.15 n'était pas compatible avec la version de PyYAML 6.0.2 ce qui créait une erreur. J'ai dû réinstaller la version de python 3.12.
- Le fichier des propriétaires de code avait d'abord été nommé ".github/CODEOWNERS.md". GitHub ne reconnaît que "CODEOWNERS" sans extension, donc la règle "Require review from Code Owners" n'avait aucun effet. Le fichier a été renommé dans la PR du rapport.
- "CREATE TABLE IF NOT EXISTS" n'ajoute pas la colonne "priority" à une base SQLite déjà créée : il faut supprimer l'ancienne base locale (les tests utilisent une base neuve à chaque exécution).

## Jour 2 – Build, versionnement et déploiement continu

### Étapes 1-2 – Dockerfile et test local

Le Dockerfile est multi-stage : l'étape `build` installe les dépendances dans `/install`, et l'image finale `python:3.12-slim` ne copie que ce résultat. L'application tourne avec gunicorn, sous l'utilisateur non root `10001`, avec un `HEALTHCHECK` sur `/health`.

En local, `/health` renvoie `{"status":"ok","version":"0.0.1-local"}` et `docker exec vt id` affiche `uid=10001(app)`.

![Health en local](captures/j2-etape2-health-local.png)
![Utilisateur non root](captures/j2-etape2-uid-non-root.png)

**Tailles d'image :**
- `python:3.12-slim` : **195,86 Mo**
- `python:3.12` (image complète) : **1,63 Go**

L'image slim est environ 8 fois plus légère. Elle se télécharge et se déploie plus vite, et elle contient moins de paquets, donc moins de failles potentielles.

![Tailles des images](captures/j2-etape2-tailles-images.png)

### Étapes 3-4 – Publication sur GHCR et version 1.0.0

Le workflow `cd.yml` construit l'image et la publie sur `ghcr.io/khiyou/vincitasks` avec les tags `sha-xxxxxxx` et `1.0.0`, en utilisant le cache de build GitHub Actions.

Digest de l'image 1.0.0 :
`sha256:57c24de5d4079f6ee0ee0895bb185123b1c1c3c109fe3a204ca66e693329d2ba`

Un **tag** (`1.0.0`, `latest`) est une étiquette lisible qui peut être déplacée vers une autre image. Un **digest** est l'empreinte du contenu exact de l'image : il ne change jamais, c'est pourquoi on déploie par digest pour savoir précisément ce qui tourne.

### Étapes 5-7 – Recette et production

L'environnement `recette` n'a pas de protection. L'environnement `production` exige l'approbation d'un relecteur, et les deux n'acceptent que `main` et les tags `v*`. Le pipeline enchaîne la construction de l'image, le déploiement en recette, puis une attente d'approbation avant la production. Chaque déploiement se fait par digest et se termine par un test de fumée qui vérifie la version.

![Attente d'approbation de la production](captures/j2-etape7-attente-approbation.png)

![Résumé du déploiement en production](captures/j2-etape7-resume-production.png)

### Étape 8 – Release v1.1.0

Le job `release` ne tourne que sur les tags `v*`, après la production, avec la seule permission `contents: write`.

La v1.1.0 est un **incrément mineur** : elle ajoute une fonctionnalité (le champ `priorite`) sans rien casser. Les clients existants continuent de fonctionner, car le champ est facultatif et vaut `normale` par défaut. Une rupture de compatibilité aurait demandé une version majeure (2.0.0), et une simple correction une version de correctif (1.0.1).

### Étape 9 – Workflow de retour arrière

`rollback.yml` se lance à la main avec une version obligatoire. Il s'exécute dans l'environnement `production`, donc avec approbation. Il échoue explicitement si la version est mal formée ou si l'image n'existe pas, puis il déploie l'image et lance le test de fumée avec cette version.

### Étape 10 – Exercice d'incident (1.1.0 → 1.0.0)

- Décision de revenir à la 1.0.0 : 10h02
- Rollback lancé : 10h03
- Test de fumée réussi : 10h04 min 58 s (09:04:58 UTC dans le résumé)
- **Temps de restauration : environ 3 min.** Sur 1 min 51 s d'exécution du workflow, le déploiement lui-même ne dure que 11 s : le reste, environ 1 min 40 s, est l'attente de l'approbation.

![Attente d'approbation du retour arrière](captures/j2-etape10-attente-approbation-rollback.png)
![Résumé du retour arrière](captures/etape10-rollback-resume.png)

Deux idées pour réduire ce temps :
- Désigner plusieurs approbateurs disponibles pour la production, ou une astreinte : l'attente humaine est l'étape la plus longue.
- Garder l'image précédente déjà téléchargée sur la cible, ou basculer entre deux environnements (blue/green), pour revenir en arrière sans téléchargement ni redémarrage à froid.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

### Étape 1 – Inventaire des secrets

`gitleaks git -v` (v8.30.1) analyse tout l'historique et trouve **1 secret** :

| Fichier et ligne | Règle gitleaks | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:10` (commit `1f4d2c0`) | `generic-api-key` | Vrai secret | Clé d'accès au stockage (`STORAGE_SECRET_ACCESS_KEY`), aléatoire et de 40 caractères : elle donnerait accès aux données. |

`bandit -r app wsgi.py` signale deux alertes **B105** (mot de passe en dur), sur l'ancien `config.py` :
- ligne 8, `SECRET_KEY = "vinci-super-secret-key-2026"` ;
- ligne 10, la même clé de stockage que gitleaks.

**Les deux outils ne trouvent pas la même chose.** gitleaks cherche des formats de jetons connus et des chaînes à forte entropie. Il rate donc `SECRET_KEY`, trop lisible, mais il fouille tout l'historique Git. bandit repère les variables dont le nom évoque un mot de passe (`*KEY*`, `*SECRET*`), quelle que soit leur valeur, mais il ne lit que le code actuel. Aucun des deux ne détecte `STORAGE_ACCESS_KEY_ID = "AKIAZ7VINCITASKS0001"` : ce n'est pas un format AWS valide, et le nom ne contient ni « password » ni « secret ». Il faut donc combiner plusieurs outils et faire une revue humaine.

### Étape 2 – Procédure de remédiation (si les secrets étaient réels)

1. **Révoquer d'abord**, dans l'heure, et au plus tard sous 24 h (règle R1) : désactiver la clé de stockage chez le fournisseur et changer `SECRET_KEY`. Un secret publié dans un dépôt public doit être considéré comme compromis : le retirer du code ne suffit pas.
2. **Prévenir** le RSSI et le responsable du service concerné, puis ouvrir un incident de sécurité.
3. **Remplacer** les secrets par de nouvelles valeurs, stockées dans le gestionnaire de secrets (GitHub Secrets), puis redéployer.
4. **Vérifier l'absence d'usage frauduleux** : consulter les journaux d'accès du fournisseur de stockage (adresses IP, horaires, volumes), ainsi que les sessions applicatives signées avec l'ancienne `SECRET_KEY`, sur toute la période d'exposition.
5. **Empêcher la récidive** : gitleaks en pre-commit et en CI, push protection GitHub.

**Faut-il réécrire l'historique Git ?**
- Avantage : le secret ne sera plus visible pour les futurs clones.
- Risques : il faut un push forcé sur `main`, ce que nos règles interdisent. Tous les clones et toutes les PR deviennent incohérents, et les SHA changent, ce qui casse la traçabilité (tags, images `sha-…`).
- Ce que cela ne résout pas : le secret a pu être copié entre-temps (forks, caches, outils qui scrutent GitHub). Seule la révocation protège réellement.

Notre choix : ne pas réécrire l'historique, révoquer, puis déclarer l'empreinte dans `.gitleaksignore`.

### Étape 3 – Externalisation des secrets

`app/config.py` lit désormais toutes ses valeurs sensibles avec `os.environ.get("NOM", "")`. `SECRET_KEY` est stocké comme secret de l'environnement `production`. Les jobs de production (`deploy-production` et `rollback`) le transmettent au conteneur avec `env:`, puis `deploy.sh` le passe à `docker run -e SECRET_KEY`. Les 9 tests passent toujours.

### Étape 4 – gitleaks en CI et en pre-commit

Le job `Secrets (gitleaks)` de `security.yml` récupère tout l'historique (`fetch-depth: 0`).

**Il échoue alors que le secret a été retiré du code**, parce que le secret est toujours présent dans le commit `1f4d2c0` de l'historique. Retirer une ligne ne fait pas disparaître le secret. Après révocation, son empreinte est déclarée dans `.gitleaksignore`, avec la date de révocation.

En local, le hook `gitleaks` de `.pre-commit-config.yaml` (installé avec `pre-commit install`) refuse un commit contenant un faux jeton `ghp_…` (règle `github-pat`).

![Commit refusé par pre-commit](captures/j3-etape4-precommit-refuse.png)

### Étape 5 – Durcissement des workflows

Pour les 4 workflows (`ci`, `cd`, `rollback`, `security`) :
- `permissions: {}` au niveau du workflow, puis les droits strictement nécessaires job par job ;
- `persist-credentials: false` sur chaque `actions/checkout`, puisqu'aucun job ne pousse avec Git ;
- `actions/checkout` épinglé par SHA (`11d5960…`, v4.4.0), ainsi que `actions/setup-python` (`a26af69…`, v5.6.0). Un tag peut être déplacé par un attaquant, un SHA non ;
- aucune commande `run:` n'utilise `${{ github.event… }}`. L'entrée du rollback passe par une variable d'environnement, ce qui évite l'injection de commandes.

### Étape 6 – Dependabot

`.github/dependabot.yml` vérifie chaque semaine les écosystèmes `pip`, `github-actions` et `docker`. Les PR ouvertes par Dependabot ne sont pas fusionnées à ce stade.

## Jour 4 – DAST, non-régression, performance du pipeline
