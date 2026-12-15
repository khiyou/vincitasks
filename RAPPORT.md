# Rapport de TP – CI/CD M1

Nom(s) :
Dépôt : https://github.com/khiyou/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

Travail en trinôme : @khiyou, @LuBoys, @grekszdalma.

### Règles de protection choisies et justification

Ruleset appliqué à la branche par défaut (`main`), statut **Active** :

| Règle | Réglage | Risque couvert |
|---|---|---|
| Restrict deletions | activée | Empêche la suppression accidentelle ou malveillante de `main` et de tout son historique. |
| Block force pushes | activée | Empêche de réécrire l'historique publié et d'écraser le travail des autres. |
| Require a pull request before merging | 1 approbation | Aucun code n'arrive sur `main` sans avoir été relu par une autre personne. |
| Dismiss stale pull request approvals when new commits are pushed | activée | Une approbation ne couvre pas du code ajouté après la relecture. |
| Require review from Code Owners | activée | Les responsables désignés dans `.github/CODEOWNERS` doivent valider, en particulier pour les workflows CI. |
| Require conversation resolution before merging | activée | Les remarques de revue ne peuvent pas être ignorées avant la fusion. |
| Bypass list | vide | Personne, administrateur compris, ne peut contourner ces règles. |

Nous sommes trois sur le dépôt, donc l'approbation obligatoire peut toujours être donnée par un autre membre que l'auteur de la PR.

### Preuve du refus de push direct (capture)

Un commit poussé directement sur `main` est refusé avec l'erreur `GH013: Repository rule violations` (« Changes must be made through a pull request »). Le commit local a ensuite été annulé avec `git reset --hard origin/main`.

![Push direct refusé](captures/etape4-push-refuse.png)

### Durée du pipeline avant / après cache

_À compléter (TP 1B et 1C)._

### Difficultés rencontrées

- Le fichier des propriétaires de code avait d'abord été nommé `.github/CODEOWNERS.md`. GitHub ne reconnaît que `CODEOWNERS` sans extension, donc la règle « Require review from Code Owners » n'avait aucun effet. Le fichier a été renommé dans la PR du rapport.
- `CREATE TABLE IF NOT EXISTS` n'ajoute pas la colonne `priority` à une base SQLite déjà créée : il faut supprimer l'ancienne base locale (les tests utilisent une base neuve à chaque exécution).

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
