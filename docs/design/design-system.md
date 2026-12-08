# Design system — NOIR operations layer

**Status:** current noir pass, shipped 2026-11-18. **Supersedes** the warm-paper FOLIO pass; the Cohere notes below are retained as the historical foundation and component-behaviour reference.
**Use:** app-wide shell (`folio.css`, `SidebarMenu.vue`) plus the demo-critical pages (`Dashboard.vue`, `RiskRegister.vue`, `RiskMatrix.vue`, `Login.vue`). Other upstream pages inherit the tokens, type, controls, tables and shell without structural changes.

## NOIR — the visual language now in production

The product reads as a **black operations dossier**: near-black canvas, white ink, hairline rules, reduced display scale, and colour used only where it carries meaning — risk bands, status, live state and the single vermilion signal. There is no warm paper, no green band and no decorative hue.

### Tokens

| Group | Token | Value | Role |
|---|---|---|---|
| Canvas | `--folio-paper` | `#080808` | Page canvas |
| Canvas | `--folio-paper-raised` | `#121212` | Inputs, raised lists, dialog body |
| Ink | `--folio-ink` | `#f4f2ee` | Primary text, primary buttons |
| Ink | `--folio-ink-2` / `--folio-ink-3` | `#c7c3ba` / `#918c82` | Body / metadata |
| Rules | `--folio-rule` / `--folio-rule-soft` | `#2e2e2e` / `#202020` | Structure and hairlines |
| Band | `--folio-band` / `--folio-band-deep` | `#000000` / `#000000` | Masthead and sidebar |
| Signal | `--folio-accent` | `#ff5c3c` | Critical emphasis, live dot, selected rule |
| Data | `--folio-low` / `--folio-medium` / `--folio-high` / `--folio-critical` | `#7bc79a` / `#d9b25c` / `#f09a66` / `#ff6a4f` | Low → critical risk bands |
| Type | `--font-display` / `--font-body` / `--font-mono` | Geist / Geist / Geist Mono | Display and numerals / body / labels, meta, controls |

Fonts are **self-hosted** (`src/assets/fonts/*.woff2`, latin subset) so the demo works offline and typography is identical on every machine. Geist and Geist Mono are © Vercel, distributed under the SIL Open Font License 1.1.

### Composition

- **FolioBand** (44px, sticky): folio number, running section, site/tenant, date, live dot, back-to-top, 2px scroll-progress rule.
- **Index rail** (250px): typographic wordmark, section labels and icon-led links, compact tenant/language/logout footer. Collapses to 64px on desktop; below 860px it becomes an off-canvas drawer opened by the fixed **Index** button, with scrim, Escape close, `inert` when hidden and route-change close.
- **Spread**: 40px outer margins, 1440px max width, 1.5px ink section rules, index boxes (`01`, `02`), display headlines at `clamp(52px, 6.2vw, 92px)`. Hero kickers were removed; the title and one line of context are enough.
- **KPI strip**: four rule-divided cells (open, critical, mean inherent, overdue), 36–52px display numerals, mono labels, 8px footnotes, one sparkline. Secondary metrics live in the field aside instead of competing for the same row.
- **Quick views**: one-click All / Critical / High / Open / In-progress tabs with live counts, a single search field, and a **Filters** disclosure for advanced fields. Active views are a quiet white underline; the Filters button carries an active-count badge. The current view is encoded in the URL and can be copied from the register header.
- **Risk matrix**: black-tinted cells with band-coloured counts, corner scores, hover/focus outlines, live readout, band legend and keyboard-native buttons. Row/column totals and the grand total were removed to keep the 5×5 field legible.
- **Field aside**: exposure profile with residual line and a compact treatment sentence. The treatment bar chart and hotspot card were removed.
- **Register table**: eight columns — score, risk, class/type, L×I, treatment, status, due, actions. Hairline rows, mono headers, band-coloured score blocks, TTP tags, square status tags, tabular dates. Category and created-at are available in the detail dialog and as filters, not as extra row noise.
- **Export / print**: contextual in the register header, not the hero. CSV export carries the current filters, sorting and quick view; print keeps the A4-landscape audit sheet on white paper.
- **Controls**: square, mono-uppercase buttons; white primary fill with black type; accent only on hover/active; underline-style focus with an inset vermilion rule; square inputs; no pill CTAs, no card shadows, no decorative gradients.
- **Dialogs**: black header, raised black body, thin rule, square corners, mono title, square close target.
- **Login**: black editorial split with a white display headline, a bordered raised form card and the dark product screenshot.

### Accessibility and behaviour

- Contrast: white ink on black 18:1; secondary text 7–9:1; risk colours on black 6–10:1; black text on the white primary button 18:1; black text on the vermilion hover 6:1.
- Focus-visible: 2px white ring everywhere; inputs additionally show an inset vermilion underline.
- Keyboard: a focus-visible **Skip to content** link targets the main region; native buttons in the matrix, labelled grid cells, dialog focus return, drawer Escape/scrim close, sticky band skip-free top link. Authenticated page changes move focus to `#main-content`; query-only updates retain the current focus.
- Colour is never the only signal: every band, status and severity also carries a text label or a numeral.
- Motion: all reveals are subtle and respect `prefers-reduced-motion`; no essential information is conveyed by animation.
- Print: the register prints as an A4-landscape sheet with a generated header; masthead, field, filters, bulk bar and row actions are hidden. Print always resets to white paper and black ink.
- Mobile: 390px verified with zero document overflow; the table scrolls inside its own wrapper with a swipe cue, the drawer occupies `min(288px, 86vw)`, and the KPI strip becomes 2 × 2.

### Do / don't

**Do** use the black field and hairlines before reaching for a card; use colour only for risk, status or the live signal; keep one accent per view; use mono for anything system-generated; let the table be the register's main surface.
**Don't** add cream/green decoration, gradients, glass or drop shadows; make every control a pill; use accent colour for non-critical decoration; nest cards; hide actions behind hover only; let a table row become a card.

---

## Appendix — Cohere foundation (historical)

**Source:** provided by project lead (2026-11-12), adapted from Cohere's public web presence analysis.
**Use:** the original visual direction for the Risk Register module pages and components. It is retained here because the component behaviours, research-table pattern and accessibility rules still inform the NOIR layer.

## Overview

Cohere's current web presence reads as a sober enterprise AI command center with editorial restraint: huge typographic declarations over white canvas, photography, dark product mockups, trust-logo strips, and generous empty space — AI infrastructure that feels controlled, not speculative. Distinctive because the UI shell is austere black-and-white with tactile brand imagery: color arrives through photography/3D media, coral blog chips, blue research links, dark product environments. Rounded but not cute cards; near-monospace-feel type, research-lab cadence.

**Key characteristics**
- Monumental display headlines, very tight line height, negative tracking
- White editorial canvas interrupted by deep green / dark navy / image-led bands
- Rounded media & product cards, 8px–22px radius
- Pill CTAs in near-black or white; secondary actions as underlined text links
- Monochrome trust logos, wide vertical spacing
- Agent-console mockups: dark panels, small status chips, product badges
- Editorial surfaces: taxonomy chips, long rule-separated lists, search fields

## Colors

### Brand & accent
| Token | Hex | Role |
|---|---|---|
| Cohere Black | `#000000` | Announcement bars, highest-contrast text, brand anchor |
| Near-Black Primary | `#17171c` | Primary CTAs, dark footer, deep UI |
| Deep Enterprise Green | `#003c33` | Product hero bands (North-style) |
| Dark Navy | `#071829` | Security / finance-oriented bands |
| Action Blue | `#1863dc` | Editorial links, pagination, secondary emphasis |
| Coral | `#ff7759` | Blog taxonomy chips, warm markers |
| Soft Coral | `#ffad9b` | Pale chip borders |

### Surface & background
| Token | Hex | Role |
|---|---|---|
| Canvas White | `#ffffff` | Dominant page bg and card surface |
| Soft Stone | `#eeece7` | Product cards, warm neutral blocks |
| Pale Green Wash | `#edfce9` | Section backdrop |
| Pale Blue Wash | `#f1f5ff` | Blog CTA surface |
| Card Border | `#f2f2f2` | Softest containment |

### Text & rules
| Token | Hex | Role |
|---|---|---|
| Ink | `#212121` | Body text, links on light |
| Muted Slate | `#93939f` | Footer links, metadata |
| Slate | `#75758a` | Tertiary text |
| Hairline | `#d9d9dd` | List rules, dividers |
| Border Light | `#e5e7eb` | Secondary rules |

### Semantic
| Token | Hex | Role |
|---|---|---|
| Focus Blue | `#4c6ee6` | Keyboard focus rings |
| Input Focus Violet | `#9b60aa` | Text input focus |
| Error Red | `#b30000` | Validation |

**Gradients:** not used as UI fills. Gradients/color fields are media-led only. Keep UI flat; reserve visual richness for media panels/CTA image bands.

## Typography

**Families:** Display `CohereText` (fallback: Space Grotesk, Inter, system-ui) · Body/UI `Unica77 Cohere Web` (fallback Inter, Arial, system-ui) · Technical labels `CohereMono` (fallback Arial, system-ui).

| Role | Font | Size | Weight | Line Height | Tracking | Notes |
|---|---|---|---|---|---|---|
| Hero Display | CohereText | 96px | 400 | 1.00 | −1.92px | Home-page declaration scale |
| Product Display | CohereText | 72px | 400 | 1.00 | −1.44px | Product/research hero |
| Section Display | Unica77 | 60px | 400 | 1.00 | −1.2px | Product-page headings |
| Section Heading | Unica77 | 48px | 400 | 1.20 | −0.48px | Split hero |
| Card Heading | Unica77 | 32px | 400 | 1.20 | −0.32px | Cards, list sections |
| Feature Heading | Unica77 | 24px | 400 | 1.30 | 0 | Cards, filters |
| Body Large | Unica77 | 18px | 400 | 1.40 | 0 | Lead text |
| Body | Unica77 | 16px | 400 | 1.50 | 0 | Default |
| Button | Unica77 | 14px | 500 | 1.71 | 0 | Compact CTAs |
| Caption | Unica77 | 14px | 400 | 1.40 | 0 | Metadata |
| Mono Label | CohereMono | 14px | 400 | 1.40 | 0.28px | Uppercase technical labels |
| Micro | Unica77 | 12px | 400 | 1.40 | 0 | Footer/microcopy |

**Principles**
- One oversized headline per view, then restrained 16–24px UI copy
- Tight display type — compact, carved, not airy
- No heavy bolds; hierarchy from size, spacing, surface contrast
- Uppercase mono labels for category/system markers
- Editorial accents (coral chips, blue links) sit on black measured type

## Layout

### Spacing (8px base; one-off values: 2, 6, 8, 10, 12, 16, 20, 22, 24, 28, 32, 36, 40, 56, 60, 64, 80)
Large sections breathe; hero content sits alone, trust strips sit far below media; dense content only where information architecture needs it (register rows, results).

### Grid
- Global 3-zone nav; hero = centered text above split media fields
- Feature sections: 3-column cards desktop
- Research/register rows: full-width, rule-separated, date + chips columns
- Forms: two-column input rows in rounded white panels on soft-stone

### Whitespace philosophy
Whitespace as trust signal. Dense only in row-based information architecture.

## Elevation & depth (mostly flat)

| Level | Treatment | Use |
|---|---|---|
| Flat | no shadow; white or dark field | Heroes, lists, editorial |
| Bordered | 1px `#d9d9dd` / `#e5e7eb` | Rows, forms, pale cards |
| Media Lift | rounded image over contrasting band | Hero media |
| Dark Product Field | deep green/navy full-width | Product bands |

No heavy drop shadows.

## Shapes — radius scale
`xs` 4px · `sm` 8px · `md` 16px · `lg` 22px · `xl` 30px · `pill` 32px · `full` 9999px
Cards and media 8–22px; CTAs pill; never below 8px for major cards.

## Components

- **`button-primary`** — near-black/white pill, 14–16px Unica77, 32px pill radius; highest-priority action
- **`button-secondary`** — text-only, underlined/hairline-aligned, no fill
- **`button-pill-outline`** — 1px dark border, transparent fill, 30px radius; taxonomy/filter controls
- **`announcement-bar`** — full-width black strip, 36px, centered microcopy + underlined link
- **`trust-logo-strip`** — centered copy + row of monochrome logos, very wide spacing
- **`capability-card`** — thin-line illustration + 24px heading + body + text link; often just a top rule, not full boxing
- **`dark-feature-band`** — deep green/navy full-width; white text; translucent dark cards; pale borders
- **`product-card`** — warm stone card, 3-col desktop, 8px radius, small pill button, divider, checkmark bullets
- **`blog-filter-chip`** — coral taxonomy chip; active = coral fill/dark text; inactive = coral outline + pale fill
- **`research-table`** — rule-separated rows: title left, chips center, date right; rows tall, border-driven
- **`contact-form-card`** — white rounded panel against stone/dark; rectangular inputs, thin gray borders; pill submit

## Do's and Don'ts

**Do:** white canvas default; deep green/navy as full-width product bands; pill near-black CTAs on light; 22px radius on major media; coral only for editorial taxonomy + small warm accents; monochrome trust logos at wide spacing; thin-line geometric icons; flat UI — let media carry color.

**Don't:** coral/blue as broad surface colors; heavy shadows on cards; cards everywhere (mix in open rows + rules); radius <8px on major media; a single generic sans-serif voice (keep display/body split); undocumented interaction variants; saturated gradients as normal UI backgrounds.

## Responsive

| Breakpoint | Width | Changes |
|---|---|---|
| Small Mobile | <425px | Single column, compact nav, smaller display |
| Mobile | 425–640px | Stacked media, 1-col grids |
| Large Mobile | 640–768px | Wider single column |
| Tablet | 768–1024px | 2-col grids, tighter nav |
| Desktop | 1024–1440px | Full nav, 3-col grids, split heroes |
| Large Desktop | 1440–2560px | Wide containers, large vertical intervals |

Touch targets comfortable via 12–24px padding + pill radii; chips oversized for dense taxonomy on touch.
Collapse: nav → compact menu; hero split → stacked; grids 3→2→1; form rows → single column; rows preserve rule-separated structure with metadata moved below titles.

## Iteration guide (adapted to this project)

1. White canvas or one full-width deep-green/navy band — never mid-tone page backgrounds
2. One `button-primary` per view; companion action is `button-secondary` (underlined text)
3. Media-rich spots: rounded 22px cards, never invented product imagery (our media is the live app itself)
4. Editorial surfaces: `blog-filter-chip`-style taxonomy + `research-table` rows for the register list
5. Honesty: placeholder product frames over invented content; the Cohere spec explicitly forbids fake data in mockups — same ethics as this repo's evidence rules

## Known gaps (kept as-specified)
- Proprietary Cohere fonts not bundled — we ship `Space Grotesk`/`Inter` fallbacks only
- Mobile behavior inferred from desktop system
- Some upstream page blocks lazy-load late (blank testimonial placeholders are skeletons, not missing data)

## Adaptation notes for the Risk Register module

- Register rows = `research-table` pattern: title left, mono chips center (L/I, treatment), date right; no grid cards per row
- Summary cards = `capability-card`/`product-card` restraint: mono label, huge numeral, thin top rule, no boxes — not six identical white boxes
- Heatmap = the one place color appears (semantic); keep green→amber→red, flat, no gradients
- Status/treatment badges = `blog-filter-chip` pattern (pale coral for taxonomy-ish states is rejected in favor of semantic neutrals; coral reserved for Critical emphasis only)
- CTA hierarchy: New entry = `button-primary` pill; Export/Print = `button-secondary` underlined text; Suggest = `button-pill-outline`
- The dark band moment: drawer header or the hero stat strip may use Deep Green/Navy as the product-band anchor; rest of page stays white

## App-wide rollout (page by page, sequential)

Scope decision 2026-11-13: adopt the Cohere language app-wide, one wave at a time — global foundation first, then demo-path pages, never breaking upstream behavior.

- **Wave A — Foundation (`docs/design/design-system.md` + `frontend/src/static/cohere-global.css`)**: tokens, body canvas, sidebar, Button/DataTable/inputs/cards/tags/paginator/focus rings/scrollbars — app-wide overrides, no component logic changes.
- **Wave B — Dashboard** (`/`): editorial masthead per spec; dark-hero or white + one dark stat band; recent-activity rows; no card-per-metric boxes.
- **Wave C — Assets list** (`/assets`): research-table pattern; hairline rows; mono label column; chips; inline detail preview optional.
- **Wave D — Asset Detail** (`/assets/:id`): editorial section rules; Redesigned tabs; register tab styling; keep tab count unchanged.
- **Wave E — Login** (`/login`): minimal ink-on-paper hero; single pill CTA; mono micro-labels; the one full-page brand moment.
- **Waves F+** — remainder of the app (Assets breakdown, Sites, Compliance, Audit Logs, Print pages) restyled against the same tokens where they are demo-relevant; anything not restyled inherits the Wave A chrome and still looks coherent.

Validation bar per wave: `npm run build`, `npm run test:unit`, `npm run i18n:validate`, browser eyeball of the changed page(s), zero console errors.
