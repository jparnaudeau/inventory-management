---
name: "vue-saas-redesign"
description: "Redesigns the interface of an existing Vue 3 application as a modern SaaS app: left vertical sidebar instead of a top navigation bar, consistent spacing on a 4px grid, clean cards and tables, one professional design system. Use when someone asks to modernize, restyle, redesign or give a SaaS or dashboard look to a Vue 3 app, to move its navigation to a side menu or sidebar, or to make its UI look more professional or consistent, even without the word redesign. Do not use for a new app built from scratch, for a distinctive brand identity, or for frameworks other than Vue 3."
license: "MIT"
metadata:
  author: "Jerome PARNAUDEAU"
  version: "0.1.0"
  date: "2026-12-10"
---

# Vue 3 SaaS redesign

Turn an existing Vue 3 app into a SaaS-style interface: a fixed left sidebar for navigation, a slim top bar for page-level controls, and every screen restyled with the design tokens in `assets/tokens.css`. The app must behave exactly as before; only its layout and look change.

The design system is fixed on purpose, so two redesigned apps share the same quality bar and the result is predictable: use only the colors, fonts, spacing, radii and shadows defined in the tokens file.

## Invariants

These hold for every file you touch, because a redesign that breaks a feature costs more than it brings:

- Keep script logic, API calls, props, emits, stores, route paths and route names unchanged.
- Keep every user-visible string and its i18n key. New strings (skip link, menu button label) go through the app's i18n, added to every locale file.
- Keep the component style the app uses (Options API, `setup()`, `<script setup>`, TypeScript).
- Add no npm dependency (no UI kit, icon set, font package), because each one is a supply-chain and bundle cost the person did not ask for. If the app already ships an icon set, you may use it in the sidebar.
- No emojis in the UI.

## Step 1: Preflight

1. Find the app: the folder whose `package.json` depends on `vue` 3.
2. Read the project instructions (`CLAUDE.md`, `AGENTS.md`, contributing docs). If they require a specific agent or process for `.vue` files, follow it: hand those edits over with this skill's rules and references in the brief.
3. Run `git status`.

Ask the person before starting in two cases only: several apps match (which one?), or the app folder has uncommitted changes (commit, stash, or confirm; untracked files outside the app do not count), because the redesign touches many files and must stay revertible in one step. Otherwise apply the redesign directly, without submitting a plan.

## Step 2: Inventory

Read the entry file, the root component, the router and every view and shared component, because every feature found here must still work after the redesign. Note:
- the header content: brand, nav links (path, label expression, order), global controls such as filters, language switcher, profile menu;
- global stylesheets and where they are imported;
- the recurring UI kinds (cards, metric tiles, tables, badges, buttons, forms, modals, charts) and their class names;
- the build and test commands in `package.json`.

## Step 3: Install the tokens

Copy the file with a command, not by retyping it, so no value drifts:

```bash
mkdir -p <app>/src/styles && cp <skill-dir>/assets/tokens.css <app>/src/styles/tokens.css
```

Import it once in the entry file, before any other stylesheet. Put the shell styles in `src/styles/layout.css` and the shared recipes of step 5 in `src/styles/components.css`, both imported right after `tokens.css`; styles that belong to one component stay in its scoped block. Then remove or rewrite the old global rules that conflict with the tokens (body font and background). Keep an existing reset the views rely on (for example `* { margin: 0; padding: 0 }`), moved to `layout.css`, because removing it shifts spacing on every screen.

## Step 4: Build the shell

Read `references/layout-shell.md` first, because it holds the shell markup, styles and keyboard behavior to adapt. Then rewrite the root component: sidebar with brand and nav, top bar with the moved global controls, content area around the router view. Every old nav entry appears once, same order, same label; the current page uses the router's active class and `aria-current`.

## Step 5: Restyle views and components

Read `references/component-styles.md` first, because its hierarchy rules keep the screens from turning into identical boxes. Then go through each view and shared component:
- replace literal colors, font sizes, radii and spacings with tokens, following *Converting existing values* in that file;
- apply each recipe to the existing class that plays that role (for example the recipe for `.card` to the app's `.panel`); create a new class only when no element plays the role yet;
- change template markup only for wrappers (layout, a card around a table) and heading levels (one `h1` per page), never for content or behavior.

Accessibility target: WCAG 2.2 level AA as a design goal, without claiming legal compliance. Checkpoints: the token pairs already meet 4.5:1 for text and 3:1 for control borders; visible focus on every interactive element; status never shown by color alone; headings in order; everything reachable and operable with the keyboard. If an accessibility review capability (skill or tool) is available, use it to check the result; otherwise state that legal obligations were not assessed.

## Step 6: Verify

Run each check and keep its output for the report, because the person decides from evidence, not from a claim that it works:

1. The build command of the app. It must pass.
2. The app's test commands. They must pass as before. If the app has none, say so in the report.
3. `python3 <skill-dir>/scripts/audit_styles.py <app>/src` lists the literal colors left in `<style>` blocks and `.css` files; it reads files only. Colors in templates and scripts (SVG `fill`, chart options) are outside its reach: find them with `grep -rnE "#[0-9a-fA-F]{3,8}\b|rgba?\(" <app>/src --include=*.vue --include=*.js --include=*.ts --exclude=tokens.css`. Without Python, run the `grep` command on `.css` files too. Replace each literal color with a token, or keep it with a reason (for example a third-party brand color) and list it in the report.
4. If a browser tool is available and starts, open every route at 1440px and 375px wide: sidebar, active state, drawer (button, Escape, backdrop), no horizontal page scroll, no overlapping text. Take screenshots and look at them. If none is available or it fails to start, do not install one: say that the visual check was not done and list the routes the person should open.
5. Compare the old and new root component: no header feature is lost.

If a check fails, fix it and run it again. After three failed attempts on the same check, stop: the redesign is blocked, and the report says which check fails and why.

## Step 7: Report

Write the report in the person's language, in plain sentences:
- what changed (shell, tokens, restyled screens) and the files touched;
- what was kept on purpose (literal colors kept, components left as they were) and why;
- each check with its result, and what could not be verified;
- how to undo: `git restore .` and `git clean` for new files, or the commit to revert.

The redesign is done when the build passes, the tests pass as before, every route renders in the new shell, every remaining literal color is replaced or listed with its reason, and the report is delivered.
