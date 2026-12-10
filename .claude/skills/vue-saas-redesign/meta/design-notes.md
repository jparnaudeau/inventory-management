# Notes de conception : vue-saas-redesign

Historique des versions et des mesures : `meta/journal.md`, à ne lire qu'à la demande.

Rationale de conception en état présent et registre des écarts assumés. Non chargé à l'exécution : audit et maintenance uniquement (voir `README.md`).

## Type, curseur, profil de capacité

- **Type** : technique. L'échec le plus coûteux à empêcher est une refonte qui casse une fonctionnalité (route perdue, contrôle du header oublié, logique modifiée) ; le corps porte donc une procédure en étapes et des invariants argumentés, avec un volet de discipline limité aux invariants.
- **Curseur** : autonome, par décision de l'auteur au cadrage (« application directe », 2026-12-10) : pas de plan soumis avant de coder. Une seule question bloquante : un arbre git non propre, parce que la refonte doit rester annulable en une commande.
- **Profil de capacité** : non mesuré.

## Décisions en vigueur

- **Portée générique** : toute application Vue 3, pas seulement le dépôt d'origine (cadrage, 2026-12-10). Le skill commence par un inventaire de l'application cible.
- **Charte imposée** : un seul système de jetons (`assets/tokens.css`), copié par commande, parce que l'auteur veut un rendu prévisible d'une application à l'autre. Conséquence assumée : les applications refondues se ressemblent.
- **Emplacement** : `.claude/skills/` d'un dépôt public (cadrage, 2026-12-10) ; le skill est donc diffusé hors de l'équipe.
- **Pas de dépendance npm ajoutée**, police système : aucune police téléchargée (hors ligne, vie privée, poids), aucune bibliothèque d'icônes.
- **Hiérarchie visuelle** : bordures pour les surfaces, ombre réservée aux couches (modales, menus, tiroir), rayon croissant avec la taille, un seul accent. Choix fait pour éviter le kit de cartes SaaS identiques à ombre grise uniforme.

### Contrastes de la palette (calculés le 2026-12-10, formule WCAG 2.x)

| Paire | Rapport |
|---|---|
| texte `#15202e` / surface `#ffffff` | 16,43 |
| texte secondaire `#5a6575` / surface | 5,91 ; sur canevas `#f5f6f8` : 5,47 |
| accent `#2350c8` / surface | 6,88 (blanc sur accent : 6,88) |
| bordure de champ `#7d8797` / surface | 3,63 ; sur canevas : 3,36 |
| texte de menu `#b8c2d1` / barre latérale `#0f1b2d` | 9,61 ; sur élément actif `#1b2a40` : 8,04 |
| texte atténué de menu `#8592a6` / barre latérale | 5,48 |
| indicateur et focus `#8fb0ff` / barre latérale | 8,08 ; sur élément actif : 6,77 |
| statuts (texte / fond doux) | succès 5,76 ; alerte 6,09 ; danger 5,75 ; info 6,63 |

`--color-border` (`#d9dee5`, 1,35:1) ne sert qu'aux séparateurs décoratifs, jamais à délimiter un contrôle.

## Matrice de qualité responsable

| Dimension | Pertinente ? | Ce qu'elle veut dire ici | Comment l'honorer | Comment la propager |
|---|---|---|---|---|
| Responsabilité, transparence et explicabilité | Oui | Dire ce qui a été vérifié ou non après la refonte | Rapport final avec chaque contrôle et son résultat | Étape 6 (contrôles) et étape 7 (rapport) |
| Vie privée et données | Partielle | Le skill lit le code de l'app, aucune donnée personnelle | Aucune donnée envoyée ailleurs ; exemples génériques (« Overview », « Orders ») | Sans objet en sortie : l'app garde ses données |
| Autonomie, non-manipulation et recours | Oui | Refonte massive appliquée sans plan validé | Arrêt si l'arbre git n'est pas propre ; procédure d'annulation dans le rapport | Étape 1 (préalable git) et étape 7 (annuler) |
| Propriété intellectuelle | Partielle | Aucun matériel tiers repris ; licence du skill non fixée | Jetons et recettes écrits pour ce skill ; licence à trancher | Interdiction d'ajouter des dépendances (invariants) |
| Authenticité | Partielle | Le skill ne rédige pas de contenu, il garde les textes de l'app | Invariant : textes et clés i18n inchangés | Invariants ; rapport en phrases complètes (étape 7) |
| Diversité et équité | Non | Ni personnes mises en scène ni tri de personnes | Sans objet | Sans objet |
| Honnêteté intellectuelle et véracité | Oui | Ne pas affirmer qu'une interface est conforme ou vérifiée sans preuve | Contrôles exécutés et cités ; « non vérifié » dit, notamment sans navigateur | Étape 6, point 4 ; étape 7 |
| Qualité de conception | Oui | Code Vue et CSS clairs, sans régression | Invariants ; build et tests ; script d'audit testé | Étapes 5 et 6 |
| Inclusivité | Non | Pas de texte rédigé en français par le skill | Sans objet | Sans objet |
| Accessibilité | Oui | L'interface produite est utilisée par des personnes | Cible WCAG 2.2 AA sans affirmation légale ; contrastes calculés ; focus, clavier, couleur non seule, titres | Étape 5 (points de contrôle) ; `layout-shell.md` (lien d'évitement, tiroir, `aria-current`) |
| Compréhensibilité | Partielle | Rapport lisible par une personne qui n'a pas suivi la refonte | Rapport en langage clair, dans la langue de la personne | Étape 7 |
| Expérience utilisateur | Oui | Navigation latérale qui garde ses repères, dégradation sans navigateur | Même ordre et mêmes libellés de menu ; repli dit quand un outil manque | Étapes 4 et 6 |
| Localisation | Partielle | Apps multilingues | Nouvelles chaînes via l'i18n de l'app, dans chaque fichier de langue ; police système avec repli japonais | Invariants ; `layout-shell.md` |
| Neutralité et indépendance | Oui | Ne pas pousser un kit UI ou une bibliothèque | Aucune dépendance ajoutée ; icônes seulement si l'app en a déjà | Invariants |
| Sobriété | Partielle | Refonte qui lit beaucoup de fichiers | Lecture ciblée par l'inventaire ; trois essais au plus par contrôle | Étape 6 |
| Sécurité | Oui | Le skill lance un script et des commandes du projet | Script en lecture seule, documenté ; commandes de build et de test du projet uniquement | Étape 6 ; docstring de `audit_styles.py` |
| Transmissibilité | Oui | Dépôt public, d'autres le reprendront | Notes de `meta/` à jour ; script testé ; jetons commentés | Sans objet en sortie |

## Écarts assumés

- **Évaluation sans témoin** (contrôle obligatoire non mené : comparaison au modèle seul) / règle : *Évaluer le livrable*, enjeu élevé / raison : décision de l'auteur le 2026-12-10, pour le coût ; une seule exécution avec le skill, sur l'app d'inventaire / alternative pesée : un cas avec et sans, juge à l'aveugle / re-test : avant une diffusion hors du dépôt ou une refonte du skill.
- **Cas de déclenchement non exécutés** / règle : cas de déclenchement pour une description créée / raison : coût, même décision / re-test : avec l'évaluation comparative.
- **Observation sans le skill non menée** / règle : *Observer l'échec avant de rédiger* (bonne pratique pour un skill technique) / raison : coût d'une refonte complète par un sous-agent ; l'évaluation contre le modèle seul la remplace / re-test : à l'évaluation.
- **Courriel de l'auteur absent** / règle : format recommandé `Prénom NOM <email>` / raison : dépôt public, courriel non diffusé sans accord / re-test : si l'auteur le souhaite.
