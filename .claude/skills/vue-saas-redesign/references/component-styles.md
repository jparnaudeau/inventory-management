# Component styles: cards, metrics, tables, badges, forms, overlays

Read at step 5 of the SKILL.md, before restyling views and shared components. Each recipe maps a kind of element to the tokens of `assets/tokens.css`. Apply a recipe to the class names the app already uses: rename a class only when the same name means two different things.

## Contents

- Hierarchy rules
- Converting existing values
- Page header
- Cards and sections
- Metric tiles
- Tables
- Badges and status
- Buttons
- Form controls and filter bars
- Modals, dropdowns, toasts
- Charts
- Empty, loading and error states

## Hierarchy rules

These rules keep the result from looking like a kit of identical boxes.

- **Borders for surfaces, shadows for layers.** Cards and tables sit on the canvas with a 1px `--color-border`; `--shadow-overlay` is reserved for what floats above the page (modals, dropdowns, the mobile drawer).
- **Radius grows with size.** `--radius-sm` for badges, inputs and buttons, `--radius-md` for cards and tables, `--radius-lg` for modals.
- **One accent.** `--color-accent` marks what is interactive or selected. Status colors mark status only, never decoration. No gradients.
- **Spacing from the 4px grid only.** Inside a card: `--space-5` or `--space-6` padding; between cards: `--space-6`; between page sections: `--space-8`.
- **Type does the hierarchy.** Page title `--text-xl`, section or card title `--text-md` semibold, body `--text-base`, secondary `--text-sm` muted. Sentence case everywhere; no all-caps labels.

## Converting existing values

- **Spacing, radius, font size off the scale**: take the nearest token; on a tie, round spacing up and font sizes down. Keep 1px and 2px hairlines, `50%` circles, and sizes of fixed elements (icons, avatars) as they are.
- **Font weight 700 or more**: `--weight-semibold`.
- **Gradients**: a solid token close to the gradient's first color.
- **All caps**: remove `text-transform: uppercase` and the `letter-spacing` that came with it; the string itself stays unchanged.
- **Card shadows**: remove them; keep `--shadow-overlay` for menus, modals and the drawer.
- **Heading levels**: when a page title moves up to `h1`, move the headings below it up by the same step, so no level is skipped.

## Page header

```css
.page-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}
.page-header h1, .page-header h2 { font-size: var(--text-xl); }
.page-header p { margin: var(--space-1) 0 0; color: var(--color-text-muted); max-width: 70ch; }
```

Each page keeps exactly one main title. If the views use `h2` for it because the old header held the `h1`, turn the page title into the `h1` and keep the product name in the sidebar as plain text, because screen reader users navigate by headings.

## Cards and sections

```css
.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  padding: var(--space-6);
}
.card + .card { margin-top: var(--space-6); }
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}
.card-title { font-size: var(--text-md); font-weight: var(--weight-semibold); }
```

A card that only wraps a table gets `padding: 0` and `overflow: hidden`, with the header padded on its own, so the table runs edge to edge.

## Metric tiles

Key figures in a row: CSS grid, `repeat(auto-fit, minmax(200px, 1fr))`, gap `--space-4`.

```css
.stat-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  padding: var(--space-5);
}
.stat-label { font-size: var(--text-sm); color: var(--color-text-muted); }
.stat-value {
  margin-top: var(--space-2);
  font-size: var(--text-2xl);
  font-weight: var(--weight-semibold);
  font-variant-numeric: tabular-nums;
}
```

If tiles carried a status color (green, yellow, red), keep the meaning on the value and a small dot, and rely on the tile's existing label (for example "Backordered") to carry it in words, because color alone does not reach everyone. Add no new text for this.

```css
.stat-card.danger .stat-value { color: var(--color-danger); }
.stat-card.danger .stat-label::before {
  content: "";
  display: inline-block;
  width: var(--space-2);
  height: var(--space-2);
  margin-right: var(--space-2);
  border-radius: var(--radius-full);
  background: var(--color-danger);
}
```

Same pattern for `success`, `warning` and `info`, with their tokens.

## Tables

```css
table { width: 100%; border-collapse: collapse; font-size: var(--text-sm); }
th {
  text-align: left;
  font-weight: var(--weight-medium);
  color: var(--color-text-muted);
  background: var(--color-surface-subtle);
  padding: var(--space-3) var(--space-4);
  border-bottom: 1px solid var(--color-border);
  white-space: nowrap;
}
td { padding: var(--space-3) var(--space-4); border-bottom: 1px solid var(--color-border); }
tbody tr:last-child td { border-bottom: none; }
tbody tr:hover { background: var(--color-surface-subtle); }
.table-container { overflow-x: auto; }
```

Numbers and amounts are right aligned (`text-align: right` on their `th` and `td`). Wide tables scroll inside their container, never the page.

## Badges and status

```css
.badge {
  display: inline-flex;
  align-items: center;
  padding: var(--space-1) var(--space-2);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
}
.badge.success { color: var(--color-success); background: var(--color-success-soft); }
.badge.warning { color: var(--color-warning); background: var(--color-warning-soft); }
.badge.danger  { color: var(--color-danger);  background: var(--color-danger-soft); }
.badge.info    { color: var(--color-info);    background: var(--color-info-soft); }
```

Map the app's existing status classes onto these four, keeping its class names. The badge text stays: it carries the meaning, the color reinforces it.

## Buttons

```css
.btn, button.primary {
  display: inline-flex; align-items: center; justify-content: center; gap: var(--space-2);
  min-height: var(--control-height); padding: 0 var(--space-4);
  border: 1px solid transparent; border-radius: var(--radius-sm);
  font: inherit; font-weight: var(--weight-medium); cursor: pointer;
  background: var(--color-accent); color: var(--color-on-accent);
}
.btn:hover { background: var(--color-accent-hover); }
.btn-secondary { background: var(--color-surface); color: var(--color-text); border-color: var(--color-border-strong); }
.btn:disabled { opacity: 0.55; cursor: not-allowed; }
```

One primary button per area. Button labels keep their wording: changing copy is out of scope.

## Form controls and filter bars

```css
input, select, textarea {
  font: inherit;
  min-height: var(--control-height);
  padding: 0 var(--space-3);
  color: var(--color-text);
  background: var(--color-surface);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
}
textarea { padding: var(--space-2) var(--space-3); }
input[type="checkbox"], input[type="radio"], input[type="range"] { min-height: 0; accent-color: var(--color-accent); }
label { font-size: var(--text-sm); color: var(--color-text-muted); }
```

A global filter bar becomes a single row of compact controls in the top bar or at the top of the content, each with a visible label (or a `visually-hidden` one plus a clear placeholder), wrapping on small screens.

## Modals, dropdowns, toasts

```css
.modal {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-overlay);
  padding: var(--space-6);
  max-width: min(640px, calc(100vw - 2 * var(--space-4)));
}
.modal-backdrop { background: var(--color-backdrop); }
```

Keep their open, close and focus behavior as it is; only the look changes.

## Charts

Hand-made SVG charts: replace hard-coded colors with the series tokens in order (`--color-series-1` to `--color-series-4`), `--color-border` for grid lines and `--color-text-muted` for axis labels. Set them through CSS: a class, `fill="currentColor"` on an element styled by a class, or a `style` binding (`:style="{ stroke: 'var(--color-series-1)' }"`). A presentation attribute such as `stroke="var(--color-series-1)"` is not CSS: browsers ignore `var()` there and the shape loses its color. Chart libraries: set their theme options to the same tokens. A chart with more than four series also varies the shape or pattern, and keeps a text legend.

## Empty, loading and error states

Same card as the content they replace, text in `--color-text-muted`, centered inside the card only. Errors use `--color-danger` text on `--color-danger-soft` and keep the app's message.
