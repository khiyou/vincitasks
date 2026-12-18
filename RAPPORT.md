# Rapport de TP – CI/CD M1

Nom(s) : trinôme @khiyou, @LuBoys, @grekszdalma
Dépôt : https://github.com/khiyou/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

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

**Délai de retour.** Entre le push et l'échec affiché sur la PR, il s'est écoulé environ 14 s (exécution n° 2 : 09:44:08 → 09:44:22 UTC). Ce délai est important : plus l'équipe apprend vite qu'un changement casse quelque chose, moins l'erreur coûte cher à corriger, et moins elle risque d'atteindre `main` ou la production.

### TP 1C – Industrialisation

**Étape 10 – Jobs et matrice.** Le workflow a maintenant un job `Lint (ruff)` et un job `Tests` qui dépend de lui (`needs: lint`) et tourne sur Python 3.11 et 3.12. Le rapport JUnit est archivé même en cas d'échec (`if: always()`), soit 2 artefacts par exécution. Les permissions sont limitées à `contents: read`.

**Étape 11 – Cache pip.** Durée de l'étape `pip install` :

- Sans cache : 11 s (Python 3.11) et 16 s (Python 3.12), pipeline total : 52 s
- Avec cache, 1er passage : 5 s et 3 s, pipeline total : 30 s
- Avec cache, 2e passage : 3 s et 3 s, pipeline total : 40 s

Avec le cache, `pip install` passe d'environ 11-16 s à 3-5 s : les paquets sont restaurés au lieu d'être retéléchargés. La durée totale varie surtout avec la disponibilité des machines GitHub (le lint seul passe de 10 s à 18 s), c'est donc `pip install` qu'il faut comparer.

![Sans cache](captures/etape11-sans-cache.png)
![Cache, 1er passage](captures/etape11-cache-passage1.png)
![Cache, 2e passage](captures/etape11-cache-passage2.png)

**Étape 12 – Checks obligatoires.** Le ruleset de `main` exige les checks `Lint (ruff)`, `Tests (Python 3.11)` et `Tests (Python 3.12)`, ainsi qu'une branche à jour avant la fusion. Une PR dont un check requis échoue ne peut plus être fusionnée : ci-dessous, `Lint (ruff)` est rouge et le bouton Merge est grisé.

![PR bloquée par un check requis en échec](captures/etape12-pr-bloquee.png)

**Étape 13 – Badge et concurrence.** Le badge CI est affiché en haut du README. Le bloc `concurrency` annule l'exécution en cours quand un nouveau commit est poussé sur la même branche, ce qui évite de consommer des minutes de CI pour un commit déjà dépassé.

### Difficultés rencontrées

- Python 3.15 n'était pas compatible avec PyYAML 6.0.2 : il a fallu revenir à Python 3.12.
- Le fichier `.github/CODEOWNERS.md` n'était pas reconnu : GitHub n'accepte que `CODEOWNERS` sans extension. Il a été renommé.
- `CREATE TABLE IF NOT EXISTS` n'ajoute pas la colonne `priority` à une base SQLite existante : il faut supprimer l'ancienne base locale.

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

Pour la v1.1.0, les 4 jobs (build, recette, production, release) passent en 2 min 13 s.

### Étape 8 – Release v1.1.0

Le job `release` ne tourne que sur les tags `v*`, après la production, avec la seule permission `contents: write`.

La v1.1.0 est un **incrément mineur** : elle ajoute une fonctionnalité (le champ `priority`) sans rien casser. Les clients existants continuent de fonctionner, car le champ est facultatif et vaut `normale` par défaut. Une rupture de compatibilité aurait demandé une version majeure (2.0.0), et une simple correction une version de correctif (1.0.1).

### Étape 9 – Workflow de retour arrière

`rollback.yml` se lance à la main avec une version obligatoire. Il s'exécute dans l'environnement `production`, donc avec approbation. Il échoue explicitement si la version est mal formée ou si l'image n'existe pas, puis il déploie l'image et lance le test de fumée.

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

![gitleaks trouve la clé de stockage dans l'historique](captures/j3-etape1-gitleaks-inventaire.png)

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

**Il échoue alors que le secret a été retiré du code** : la clé reste dans le commit `1f4d2c0` de l'historique (capture ci-dessous, `config.py` déjà corrigé). Après révocation, son empreinte est déclarée dans `.gitleaksignore`, avec la date de révocation.

![Le secret reste dans l'historique](captures/j3-etape4-gitleaks-historique.png)

En local, le hook `gitleaks` de `.pre-commit-config.yaml` (installé avec `pre-commit install`) refuse un commit contenant un faux jeton `ghp_…` (règle `github-pat`, `Failed`).

![Commit refusé par pre-commit](captures/j3-etape4-precommit-refuse.png)

### Étape 5 – Durcissement des workflows

Pour les 4 workflows (`ci`, `cd`, `rollback`, `security`) :
- `permissions: {}` au niveau du workflow, puis les droits strictement nécessaires job par job ;
- `persist-credentials: false` sur chaque `actions/checkout`, puisqu'aucun job ne pousse avec Git ;
- toutes les actions sont épinglées par SHA complet, avec la version en commentaire (ex. `actions/checkout@11d5960… # v4.4.0`). Un tag peut être déplacé par un attaquant, un SHA non ;
- aucune commande `run:` n'utilise `${{ github.event… }}`. L'entrée du rollback passe par une variable d'environnement, ce qui évite l'injection de commandes.

### Étape 6 – Dependabot

`.github/dependabot.yml` vérifie chaque semaine les écosystèmes `pip`, `github-actions` et `docker`. Les PR ouvertes par Dependabot ne sont pas fusionnées à ce stade.

### Étape 7 – Pipeline de sécurité

`security.yml` se lance sur push et PR vers `main`, chaque lundi à 6 h et à la demande. Ses 5 jobs tournent en parallèle :
- `Secrets (gitleaks)` : bloquant ;
- `SAST (Semgrep)` : non bloquant, résultats publiés en SARIF dans Code scanning ;
- `SAST (Bandit)` : bloquant dès la sévérité moyenne ;
- `SCA (pip-audit + Trivy)` : bloquant sur HIGH et CRITICAL, quand un correctif existe ;
- `Image (Trivy + SBOM)` : bloquant, avec un SBOM CycloneDX archivé 90 jours.

Après la fusion, l'onglet **Security and quality › Code scanning** liste les 14 alertes Semgrep trouvées sur `main`. Elles sont toutes fermées comme corrigées (« closed as fixed »), et il ne reste aucune alerte ouverte.

![Alertes Semgrep corrigées](captures/j3-etape7-code-scanning-corriges.png)
![Aucune alerte ouverte](captures/j3-etape7-code-scanning-vide.png)

### Étape 8 – Contrôles obligatoires et problèmes détectés

Les checks `Secrets (gitleaks)`, `SAST (Bandit)`, `SCA (pip-audit + Trivy)` et `Image (Trivy + SBOM)` sont requis sur `main`. Sur le code d'origine, le workflow échoue avec les problèmes suivants :

| Outil | Règle ou CVE | Fichier | Sévérité |
|---|---|---|---|
| gitleaks | `generic-api-key` | `app/config.py:10` (historique) | secret |
| Bandit | B608 injection SQL | `app/routes.py` (recherche) | moyenne |
| Bandit | B506 `yaml.load` non sûr | `app/routes.py` (import) | moyenne |
| Bandit | B104 écoute sur toutes les interfaces | `wsgi.py:6` | moyenne |
| Semgrep | `tainted-sql-string` | `app/routes.py:71` | ERROR |
| Semgrep | `avoid-pyyaml-load` | `app/routes.py:79` | ERROR |
| Semgrep | `avoid_app_run_with_bad_host` | `wsgi.py:6` | WARNING |
| Semgrep | `github-actions-mutable-action-tag` | `cd.yml`, `ci.yaml`, `rollback.yml` | WARNING |
| Semgrep | `dependabot-missing-cooldown` | `dependabot.yml` | MEDIUM |
| pip-audit | CVE-2026-27205 | Flask 3.0.3 | – |
| pip-audit | 7 CVE, dont CVE-2024-49766 et CVE-2024-49767 | Werkzeug 3.0.3 | – |
| pip-audit | CVE-2024-56201, CVE-2024-56326, CVE-2025-27516 | Jinja2 3.1.4 | – |
| pip-audit | CVE-2024-35195, CVE-2024-47081, CVE-2026-25645 | requests 2.31.0 | – |
| Trivy (image) | CVE-2026-107494, CVE-2026-124709 | openssl, libssl3t64 | HIGH |
| Trivy (image) | CVE-2026-136270 | libc6, libc-bin | HIGH |
| Trivy (image) | CVE-2026-124851 | libzstd1 | HIGH |
| Trivy (image) | CVE-2026-150246 | passwd, login.defs | HIGH |

Le scan Trivy des fichiers ne remonte rien en HIGH/CRITICAL sur `requirements.txt` : les failles Python sont classées moyennes dans sa base. C'est pip-audit qui bloque.

![Checks de sécurité en échec](captures/j3-etape8-checks-echec.png)

### Étape 9 – Corrections et tests de non-régression

Les tests de `tests/test_security.py` ont été écrits et commités avant les corrections (commit `280f6b6`). Sur l'ancien code, **4 tests échouent** :

```
FAILED tests/test_security.py::test_search_injection_sql
FAILED tests/test_security.py::test_import_yaml_objet_python_refuse
FAILED tests/test_security.py::test_serveur_dev_sans_debug
FAILED tests/test_security.py::test_serveur_dev_sans_toutes_interfaces
4 failed, 2 passed
```

Corrections apportées (commit `4eb18ac`) :
- **Recherche** : requête paramétrée (`LIKE ?`). `?q=' OR '1'='1` ne renvoie plus aucune tâche.
- **Import YAML** : `yaml.safe_load`. Un document `!!python/object/apply:os.system` est refusé avec un code 400.
- **Serveur de développement** : il écoute sur `127.0.0.1`, sans `debug=True`. La production passe par gunicorn.

Après les corrections : **15 tests passent** (9 fonctionnels et 6 de sécurité), et bandit ne remonte plus aucune alerte.

### Étape 10 – Dépendances

`requirements.txt` est passé à Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, requests 2.34.2, gunicorn 23.0.0 et PyYAML 6.0.3. `pip-audit` répond : *No known vulnerabilities found*. Le Dockerfile applique aussi les correctifs Debian (`apt-get upgrade`), et Trivy ne trouve plus aucune vulnérabilité HIGH ou CRITICAL dans l'image. Toutes les actions GitHub sont maintenant épinglées par SHA, et Dependabot attend 7 jours avant de proposer une nouvelle version.

### Étape 11 – Exception documentée

Aucune vulnérabilité ne reste sans correctif. `.trivyignore` contient donc une exception **fictive** (`CVE-2099-0001`) pour montrer le format : identifiant, justification, validation par le RSSI et expiration à 30 jours (`exp:2027-01-16`). Une fois expirée, l'exception cesse d'être appliquée par Trivy.

### Étape 12 – Matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| R1 Aucun secret | gitleaks (historique complet), pre-commit, push protection GitHub | `security.yml` › secrets, hook local | Logs du job, `.gitleaksignore` daté | Secrets peu entropiques non détectés (`SECRET_KEY`, `AKIA…`) ; la révocation sous 24 h reste manuelle. |
| R2 Revue et approbation | Ruleset `main` (PR + 1 approbation, Code Owners), environnement `production` avec relecteur requis | GitHub, `cd.yml` › deploy-production | Historique des PR et des approbations de déploiement | Avec peu de membres, l'approbateur peut être lui-même l'auteur du changement. |
| R3 Pas de vulnérabilité haute ou critique corrigeable | pip-audit, Trivy fs et Trivy image (`ignore-unfixed`, exit 1) | `security.yml` › sca, image | Logs, checks requis | Failles publiées après la livraison : couvert seulement par le scan hebdomadaire, sans redéploiement automatique. |
| R4 Analyse du code, moyen et plus bloquant | Bandit `--severity-level medium` (bloquant), Semgrep (rapport) | `security.yml` › bandit, sast | SARIF dans Code scanning, logs | Semgrep est non bloquant ; une analyse statique ne voit pas les failles de logique métier. |
| R5 Image minimale, non root, analysée | `python:3.12-slim`, `USER 10001`, scan Trivy de l'image | Dockerfile, `security.yml` › image | Logs Trivy | Le scan porte sur l'image construite en CI, pas sur celle publiée par `cd.yml` (construite séparément). |
| R6 SBOM par version | SBOM CycloneDX généré par Trivy | `security.yml` › image | Artefact `sbom-cyclonedx` | Produit à chaque exécution, mais pas rattaché aux images publiées. Proposition : générer le SBOM dans `cd.yml` et l'attacher à la release. |
| R7 Moindre privilège, coffre à secrets | `permissions: {}` puis droits par job, `persist-credentials: false`, actions épinglées, GitHub Secrets | Tous les workflows | Fichiers de workflow versionnés | Aucun contrôle automatique n'empêche d'élargir une permission. Proposition : règle Semgrep ou zizmor sur les workflows. |
| R8 Dérogations limitées à 30 jours | Date d'expiration `exp:` dans `.trivyignore` | `security.yml` › sca, image | `.trivyignore` commenté | La validation par le RSSI n'est pas vérifiée automatiquement, et `.gitleaksignore` n'a pas d'expiration. Proposition : faire du RSSI le Code Owner de ces fichiers. |
| R9 Tests dynamiques en recette | **Non couverte** | – | – | Proposition : job DAST (OWASP ZAP baseline) sur l'application de recette, avant la production (Jour 4). |
| R10 Conservation 90 jours | Artefacts SBOM conservés 90 jours (`retention-days: 90`) | `security.yml` › image | Artefacts Actions | **Partiellement couverte** : les logs dépendent du réglage de rétention du dépôt (90 jours par défaut, modifiable). Proposition : exporter les preuves vers un stockage externe. |

### Difficultés rencontrées

- Un fichier de test `faux.py` créé avec `echo` dans PowerShell était encodé en UTF-16 : gitleaks ne l'a pas lu, le commit est passé et ruff a fait échouer la CI. Le fichier a été supprimé ; il faut créer ce type de fichier avec `Out-File -Encoding ascii`.
- `gitleaks` n'était pas reconnu après l'installation via winget : il fallait redémarrer complètement VS Code pour recharger le `PATH`.

## Jour 4 – DAST, non-régression, performance du pipeline
