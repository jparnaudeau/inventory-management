# Journal : vue-saas-redesign

Historique des versions, des mesures et des corrections, en ordre chronologique. Lu seulement à la demande (voir `README.md`).

## 0.1.0 (2026-12-10)

- Squelette créé par `scaffold_skill.py`.
- Cadrage tranché par l'auteur : skill générique pour toute app Vue 3, charte imposée, application directe sans plan validé, installation dans `.claude/skills/` du dépôt public.
- Rédaction : SKILL.md (7 étapes et invariants), `references/layout-shell.md`, `references/component-styles.md`, `assets/tokens.css`, `scripts/audit_styles.py` et ses 6 tests.
- Contrastes de la palette calculés (tableau dans `design-notes.md`) ; bordure de champ passée de `#8c96a5` (2,99:1) à `#7d8797` (3,63:1) pour atteindre 3:1.
- `run_checks.py --run-tests` : 8 contrôles, 0 échec.
- Lecture à froid (agent `cold-reader`, 6 questions) : 12 gênes relevées ; corrigées : points d'arrêt réunis en une règle, critère de fin (couleurs gardées listées, contrôle bloqué), recette de tuile de statut sans texte ajouté, repérage des couleurs hors blocs de style par `grep`, emplacement par défaut des styles (`layout.css`, `components.css`), jetons `--color-backdrop`, `--control-height`, `--touch-target`. Laissé : licence en attente de l'auteur.
- Licence MIT choisie par l'auteur : `LICENSE.txt`, en-têtes SPDX dans les scripts et `tokens.css`. Repli sans Python pour l'audit des couleurs. Évaluation comparative écartée par l'auteur (coût) : une exécution avec le skill seulement.
