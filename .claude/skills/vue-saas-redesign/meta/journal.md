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
- Premier usage réel (exécution avec le skill seulement, sur l'app d'inventaire, par l'agent `vue-expert`) : build et tests passent, couleurs littérales de 489 à 5. Défaut relevé à la relecture : `stroke="var(--…)"` dans des attributs SVG, ignoré par les navigateurs, corrigé dans l'app.
- Corrections issues de ce retour (10 points) : section *Converting existing values* (arrondis, 700, dégradés, majuscules, ombres, niveaux de titres) ; jetons de séries de graphique (`--color-series-1` à `4`, violet `#6f42c1` à 6,5:1) ; règle sur `var()` hors attributs de présentation SVG ; lien actif par `exact-active-class` ; place par défaut des filtres ; reset global conservé ; fichiers non suivis hors app non bloquants ; repli sans tests client et navigateur inutilisable ; couleurs nommées détectées par `audit_styles.py` (7 tests) ; `grep` excluant `tokens.css`.
