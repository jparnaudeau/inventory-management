# Layout shell: left sidebar, top bar, content area

Read at step 4 of the SKILL.md, before editing the root component. The example uses `<script setup>`; translate it to the style the app already uses (Options API, `setup()` returning bindings, TypeScript), because mixing styles in one component makes it harder to maintain.

## Contents

- Target structure
- What goes where
- Example root component
- Shell styles
- Responsive and keyboard behavior
- Checks for this step

## Target structure

```
+------------------+---------------------------------------------+
| Brand            | Top bar: menu button (mobile), page-level   |
|                  | controls (filters, language, profile)       |
| Nav item         +---------------------------------------------+
| Nav item (active)|                                             |
| Nav item         |  Content (router view), max-width 1440px,   |
|                  |  left aligned, padded                       |
|                  |                                             |
| Footer (version, |                                             |
| help, optional)  |                                             |
+------------------+---------------------------------------------+
```

Content is left aligned, never centered in the viewport, because data screens are scanned from the left edge.

## What goes where

| Element of the old top bar | New place | Why |
|---|---|---|
| Logo, product name, subtitle | Sidebar brand block | The sidebar is the app's frame |
| Navigation links | Sidebar nav list, same order, same labels | People keep their bearings |
| Global filters that apply to the current page | Default: a toolbar row right under the top bar, sticky at `top: var(--topbar-height)` on wide screens and in normal flow below 1024px. In the top bar only if they fit on one line with the account controls | Close to the data they filter |
| Language switcher, profile menu, notifications | Right end of the top bar | Common convention for account controls |
| Secondary links (help, docs, version) | Sidebar footer | Rarely used, out of the way |

Keep each existing component (filter bar, profile menu, language switcher) as a component: move its tag, do not inline its code. Restyle its own scoped styles with the tokens (background, container width, old hard-coded sticky offsets); its template and script follow the SKILL.md invariants.

## Example root component

```vue
<template>
  <div class="app-shell" :class="{ 'is-nav-open': navOpen }">
    <a class="skip-link" href="#main-content">Skip to content</a>

    <aside id="app-sidebar" class="sidebar" aria-label="Main">
      <div class="sidebar-brand">
        <span class="sidebar-brand-name">{{ productName }}</span>
        <span class="sidebar-brand-sub">{{ productSubtitle }}</span>
      </div>
      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="sidebar-link"
          exact-active-class="is-active"
        >
          {{ item.label }}
        </router-link>
      </nav>
      <div class="sidebar-footer"><!-- optional secondary links --></div>
    </aside>

    <div class="sidebar-backdrop" @click="navOpen = false" aria-hidden="true"></div>

    <div class="app-main">
      <header class="topbar">
        <button
          type="button"
          class="topbar-menu"
          aria-controls="app-sidebar"
          :aria-expanded="String(navOpen)"
          @click="navOpen = !navOpen"
        >
          <span class="visually-hidden">Menu</span>
          <span class="topbar-menu-bar" aria-hidden="true"></span>
        </button>
        <div class="topbar-controls"><!-- filters, language, profile --></div>
      </header>
      <main id="main-content" class="content" tabindex="-1">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'

const navOpen = ref(false)
const route = useRoute()

// Labels, paths and order come from the old top bar; keep the app's i18n calls.
const navItems = [
  { to: '/', label: 'Overview' },
  { to: '/orders', label: 'Orders' },
]

// The mobile drawer closes after navigation, so the new page is visible.
watch(() => route.fullPath, () => { navOpen.value = false })

const onKeydown = (event) => {
  if (event.key === 'Escape') navOpen.value = false
}
onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>
```

Adapt, do not copy blindly:
- **Labels**: if the old nav used `t('nav.x')` or `$t(...)`, the nav items call the same function with the same keys, inside a `computed` so they follow a language change.
- **Active state**: if the old nav computed `active` by hand (for example `$route.path === '/x'`), replace it with `exact-active-class="is-active"`: the router then sets `aria-current="page"` on the same link, and the root route is not active on other pages. If a section has child routes (`/orders/42`) that should keep its link active, add `active-class="is-active"` on that link and `aria-current` yourself, because the router only sets it on exact matches.
- **Skip link text and `aria-label`**: use the app's language, through its i18n when it has one (add the keys in every locale file).
- **No router**: if the app switches views without vue-router, keep its mechanism and render each item as a `button` with class `sidebar-link`, plus `is-active` and `aria-current="page"` on the current one.

## Shell styles

Put them in `src/styles/layout.css`, imported right after `tokens.css` (SKILL.md, step 3).

```css
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
}

.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  padding: var(--space-6) var(--space-3);
  background: var(--color-sidebar);
  color: var(--color-sidebar-text);
  overflow-y: auto;
}

.sidebar-brand {
  display: flex;
  flex-direction: column;
  padding: 0 var(--space-3);
}
.sidebar-brand-name {
  color: var(--color-sidebar-text-strong);
  font-size: var(--text-md);
  font-weight: var(--weight-semibold);
}
.sidebar-brand-sub {
  color: var(--color-sidebar-muted);
  font-size: var(--text-xs);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}
.sidebar-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: var(--touch-target);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-sm);
  color: var(--color-sidebar-text);
  font-weight: var(--weight-medium);
  text-decoration: none;
}
.sidebar-link:hover {
  background: var(--color-sidebar-hover);
  color: var(--color-sidebar-text-strong);
}
.sidebar-link.is-active {
  background: var(--color-sidebar-active);
  color: var(--color-sidebar-text-strong);
}
/* The bar marks the current page without relying on color alone. */
.sidebar-link.is-active::before {
  content: "";
  position: absolute;
  left: 0;
  top: var(--space-2);
  bottom: var(--space-2);
  width: 3px;
  border-radius: var(--radius-full);
  background: var(--color-sidebar-indicator);
}
.sidebar :focus-visible {
  box-shadow: 0 0 0 2px var(--color-sidebar-indicator);
}
.sidebar-footer {
  margin-top: auto;
  padding: 0 var(--space-3);
  font-size: var(--text-xs);
  color: var(--color-sidebar-muted);
}

.app-main {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: var(--space-4);
  min-height: var(--topbar-height);
  padding: var(--space-2) var(--content-padding);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}
.topbar-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  flex: 1;
  justify-content: flex-end;
}
.topbar-menu {
  display: none;
}

.content {
  width: 100%;
  max-width: var(--content-max-width);
  padding: var(--space-8) var(--content-padding) var(--space-12);
}
.content:focus {
  outline: none;
}

.skip-link {
  position: absolute;
  left: var(--space-4);
  top: -100px;
  z-index: 100;
  padding: var(--space-2) var(--space-4);
  background: var(--color-surface);
  color: var(--color-accent);
  border-radius: var(--radius-sm);
}
.skip-link:focus {
  top: var(--space-4);
}

.sidebar-backdrop {
  display: none;
}

@media (max-width: 1024px) {
  .app-shell {
    grid-template-columns: minmax(0, 1fr);
  }
  .sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    z-index: 30;
    width: min(var(--sidebar-width), 85vw);
    transform: translateX(-100%);
    visibility: hidden; /* keeps closed-drawer links out of the tab order */
    transition: transform var(--duration-fast) var(--easing-standard), visibility var(--duration-fast);
    box-shadow: var(--shadow-overlay);
  }
  .is-nav-open .sidebar {
    transform: none;
    visibility: visible;
  }
  .is-nav-open .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 20;
    background: var(--color-backdrop);
  }
  .topbar-menu {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: var(--touch-target);
    height: var(--touch-target);
    border: 1px solid var(--color-border-strong);
    border-radius: var(--radius-sm);
    background: var(--color-surface);
    cursor: pointer;
  }
  .topbar-menu-bar,
  .topbar-menu-bar::before,
  .topbar-menu-bar::after {
    display: block;
    width: 18px;
    height: 2px;
    background: var(--color-text);
    position: relative;
  }
  .topbar-menu-bar::before,
  .topbar-menu-bar::after {
    content: "";
    position: absolute;
    left: 0;
  }
  .topbar-menu-bar::before { top: -6px; }
  .topbar-menu-bar::after { top: 6px; }
}
```

## Responsive and keyboard behavior

- **Above 1024px**: sidebar always visible, sticky, scrolls on its own if the nav is long.
- **Up to 1024px**: sidebar becomes a drawer opened by the menu button; the button carries `aria-expanded` and `aria-controls`; Escape, the backdrop and a route change close it.
- **Tab order**: skip link, sidebar links, top bar controls, content. A closed drawer is `visibility: hidden`, so its links cannot receive focus.
- **Touch targets**: nav links and the menu button are at least `--touch-target` (40px) high.

## Checks for this step

- Every route of the old nav appears once in the sidebar, in the same order, with the same label.
- The current page is marked by the router's active class and `aria-current="page"`, and the root route is not active on other pages.
- No feature of the old header is lost: compare its template with the new shell element by element.
- At 375px wide: no horizontal scroll, the drawer opens and closes with the button, Escape and the backdrop.
