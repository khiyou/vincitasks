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

### Durée du pipeline avant / après cache

À compléter (TP 1B et 1C).

### Difficultés rencontrées

- L'installation de python 3.15 n'était pas compatible avec la version de PyYAML 6.0.2 ce qui créait une erreur. J'ai dû réinstaller la version de python 3.12.
- Le fichier des propriétaires de code avait d'abord été nommé ".github/CODEOWNERS.md". GitHub ne reconnaît que "CODEOWNERS" sans extension, donc la règle "Require review from Code Owners" n'avait aucun effet. Le fichier a été renommé dans la PR du rapport.
- "CREATE TABLE IF NOT EXISTS" n'ajoute pas la colonne "priority" à une base SQLite déjà créée : il faut supprimer l'ancienne base locale (les tests utilisent une base neuve à chaque exécution).

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
