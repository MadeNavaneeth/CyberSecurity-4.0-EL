# UI libraries & design references — applicability to this project

**Date:** 2026-11-13 · **Status:** Reference document (no code changes implied by listing)

## 1. The `cook` repo — it is NOT a UI library

**https://github.com/Leonxlnx/cook** (MIT, Leon Lin) is an **agent skill** for ambitious visual builds that must hold up next to reference images/videos. Its value is a *methodology*, not components: intake → target → bar → rules → loop → gate → ship, with a round ledger (`cook/ROUNDS.md`) so a long run survives a context reset. Its demos (Athenaion, procedural alpine lake, etc.) are 3D worlds built to match AI-generated references — impressive, but 3D is out of scope for a risk register.

**We have already adopted the Cook Loop implicitly** — see `docs/cook-loop.md`. Every restyle wave in this project (A–G) followed intake → target → bar → rules → loop → gate → ship, with ego-browser screenshots as the "stills" and the verification doc as the ledger. This repo did not need to be installed; the methodology is what we borrow.

## 2. The named UI libraries — applicability matrix

Our stack is **Vue 3 + PrimeVue (saga-blue) + Industrace**. Most of these are React-native. Adopting them as component libraries would mean a React rewrite of ~45 pages — out of scope and destructive mid-project. What we *can* adopt is their **patterns** (motion, a11y, styling idioms), and in two cases their **Vue ports** as incremental additions.

| Library | Stack | What it is | Applicability here | Verdict |
|---|---|---|---|---|
| **shadcn/ui** | React (Tailwind) | Copy-paste, unstyled primitives you own | React-only; would require a React rewrite. **shadcn-vue** exists and is a drop-in for new Vue components, but it conflicts with the saga-blue theme already paid for | Keep PrimeVue as the base; borrow the *styling patterns* (flat, hairlines, mono labels) — which is what `docs/design/design-system.md` already encodes. Do not swap component libraries mid-project |
| **Base UI** | React | Headless, accessible primitives | React-only. Vue equivalent: **Radix Vue** / **Headless UI Vue**. Would duplicate PrimeVue, which we already have | Not adopted — PrimeVue covers the same primitives; adding a second layer doubles bundle and breaks theme consistency |
| **Radix** | React | Headless accessible primitives | Same as Base UI. Vue port: **Radix Vue** | Not adopted for the same reason |
| **Sonner** | React | Beautiful toast notifications | PrimeVue `Toast` already covers this (we use it app-wide: "Suggestion applied", bulk results, etc.). Vue port: **vue-sonner** | Not adopted — PrimeVue Toast is the house toast; switching gains nothing and loses the saga-blue styling. Borrow the *motion* (slide-in + spring) if we ever polish toasts |
| **Vaul** | React | Drawer primitive (bottom sheets, swipe to dismiss) | PrimeVue `Dialog` covers our drawers. Vue port: **vaul-vue** | Not adopted — our drawers are modal dialogs, not bottom sheets. Vaul's drag-to-dismiss is a nice-to-have for mobile; deferred to Wave F+ if mobile becomes a priority |
| **cmdk** | React | Command-palette primitive | **Industrace already ships a Global Search Spotlight** (Command+K) — see `GlobalSearchSpotlight.vue`. cmdk would replace that, not add to it | Not adopted — existing implementation is wired to the search backend and RBAC |
| **NumberFlow** | React | Animated number transitions | Strong fit for our KPI cards (Dashboard, register summary, blast radius count) — animated counters are a Cohere-friendly micro-interaction. Vue port: **number-flow (Vue)** / `vue-number-flow` | **Adopted incrementally** — small dep, single component, no rewrite. Recommended as the next visual polish pass |
| **pick-ui-library skill** | Agent skill | Guides library choice on greenfield projects | Not a library; useful for *new* projects. We're mid-project — not applicable | N/A |
| **Beautiful UI** | Gallery | Curated UI examples | Reference only — borrow visual patterns, not code | Reference |
| **RareUI** | Gallery | Curated UI examples | Reference only | Reference |
| **Magic UI** | React (Tailwind) | Animated components (meteor, shimmer, etc.) | React-only. Would introduce animated chrome that fights Cohere's restraint | **Rejected** — violates the Cohere "Do: flat, no decorative chrome" rule (docs/design/design-system.md Do/Don't) |
| **Aceternity UI** | React (Tailwind) | Animated hero sections | Same — React-only, decorative, contradicts the spec | **Rejected** |
| **21st.dev** | Gallery | Community component gallery | Reference only | Reference |

## 3. Recommended adoption (honest, scope-limited)

1. **Keep PrimeVue as the base.** It is the upstream's choice, it is wired to RBAC/i18n/auth, and a swap mid-project would destroy the demo. The Cohere restyle already made it read editorial.
2. **Adopt NumberFlow (Vue) for KPI counters** — Dashboard stat cards, register summary cards, blast-radius count, audit-log totals. One npm dep, one wrapper component, no behavioral change. This is the single library on this list that adds real value at <1 day of work.
3. **Borrow the motion idioms** (Sonner's slide-in, Vaul's drag-to-dismiss, cmdk's keyboard nav) as CSS/JS snippets where PrimeVue's defaults feel dead — do not import the libraries.
4. **Use the galleries as reference only** (Beautiful UI, RareUI, 21st.dev) — never paste their code; they're React/Tailwind and would break the theme.
5. **Reject Magic UI / Aceternity UI as product chrome** — their motion-heavy aesthetic contradicts the Cohere restraint rule that this project chose; using them would make the register look like a marketing site, which undermines the "controlled, audit-grade" thesis.

## 4. Decision summary for the team

- **No React rewrite.** The app is Vue + PrimeVue and stays that way.
- **No new component library.** The Cohere restyle (Waves A–G) already gives the editorial look without a dependency swap.
- **One concrete adoption candidate:** NumberFlow for animated KPI counters (Wave H+1).
- **Methodology adoption:** the Cook Loop is now documented as the project's own visual-iteration method (`docs/cook-loop.md`).

## 5. License hygiene
All listed libraries are MIT-licensed (verified from their GitHub pages). None conflict with AGPL-3.0 distribution of the Industrace-derived base; our module is additive and released under the same AGPL terms. Adopting NumberFlow (MIT) is license-clean.
