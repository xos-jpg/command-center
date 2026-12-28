---
trigger: model_decision
description: "Apply whenever designing, building, styling, or reviewing visual deliverables across any project: webpages, microsites, dashboards, interactive generative UI widgets, HTML-to-PDF documents, slides, or SVGs/charts."
---

# Universal Design Principles (Cross-Project Standard)

Apply these positive, evidence-based UI/UX, typographic, accessibility, and information-design standards—grounded in **Nielsen Norman Group (NN/g)**, **Apple Human Interface Guidelines (HIG)**, **Material Design 3 (M3)**, **GOV.UK Design System**, **WCAG 2.2 AA**, ***Refactoring UI***, **Matthew Butterick (*Practical Typography*)**, **Robert Bringhurst (*The Elements of Typographic Style*)**, **Josef Müller-Brockmann (*Grid Systems in Graphic Design*)**, and **Edward Tufte**—whenever creating or editing visual deliverables.

## 1. System Precedence & Visual Direction
- **Respect Project Tokens First**: Always defer to existing project or host design systems when present (e.g., `command-center` themes, `lcup-med-studio/config.json` subject palettes and `.fig-grid-2` layout specs, or `generative_ui` host CSS variables `--background`, `--card`, `--foreground`, `--primary`, `--card-border`).
- **Core Aesthetic Triad (*Apple HIG*)**: Optimize for **Clarity** (legible text, unambiguous hierarchy and controls), **Deference** (chrome steps back so content and data lead), and **Depth** (distinct surface layers and spatial relationships that orient the user).
- **Domain-Matched Visual Identity**: Match color, typography, density, and visual warmth to the deliverable's purpose rather than forcing a single uniform template across unrelated domains.

## 2. Visual Hierarchy, Surfaces & Elevation
- **Grayscale-First Hierarchy (*Refactoring UI*)**: Validate layout, size contrast, weight, and spacing in grayscale before relying on color. Create clear focal hierarchy by pairing strong primary anchors with intentionally de-emphasized secondary metadata (smaller scale, lighter weight/muted ink).
- **Tonal Surfaces & Restrained Depth (*Material Design 3*)**: Separate content layers primarily through subtle tonal surface shifts (`surface`, `surface-container`, `surface-elevated`) and crisp `1px` low-opacity borders; reserve soft, layered drop shadows for genuinely elevated/floating elements (popovers, modals, sticky bars, primary cards).
- **Gestalt Grouping**:
  - *Proximity*: Bind labels closely to their controls/values; separate unrelated sections with noticeably larger whitespace.
  - *Similarity*: Style peer actions, links, and status indicators consistently; visually distinguish primary from secondary actions.
  - *Figure-Ground & Continuity*: Keep foreground content cleanly separated from the canvas and align metrics, tables, and controls along shared axes.

## 3. Color Systems & Accessibility (*M3*, *GOV.UK*, *WCAG 2.2 AA*)
- **Semantic Color Roles**: Define palettes by functional role (`surface`, `on-surface`, `muted`, `border`, `primary`, `on-primary`, `success`, `warning`, `error`) using structured shade scales (e.g., 50–950) rather than ad-hoc hex values.
- **Intentional Color Distribution**: Keep neutrals as the structural backbone (~60–90% of canvas) and apply chromatic accents deliberately to guide attention to primary CTAs, active states, and semantic signals.
- **WCAG 2.2 AA Contrast & Independence**:
  - Maintain `>= 4.5:1` contrast for normal text and `>= 3:1` for large text (`>= 18pt` or `14pt bold`) and UI borders/icons.
  - On tinted surfaces, shift muted text toward the background hue rather than placing flat gray over color.
  - Never rely on color alone to convey meaning—pair error, warning, and status states with clear text labels or icons.

## 4. Typography & Micro-Typography (*Bringhurst*, *Butterick*)
- **Typeface Discipline**: Limit each deliverable to **1–2 well-crafted font families** with at least 4 weights (e.g., a clean sans-serif for UI/headings paired with a readable sans or editorial serif for long-form copy). Load at most 2 external font families per page to protect render performance.
- **Harmonic Type Scale**: Use a consistent modular ratio (`1.20` Minor Third for dense UI/dashboards; `1.25` Major Third or `1.333` Perfect Fourth for editorial/landing pages) exposed via `--text-*` tokens or fluid `clamp()`.
- **Measure & Leading**:
  - Constrain body prose to **45–75 characters per line** (~66 ch ideal; `max-width: 65ch` on web, multi-column grids in wide print).
  - Use loose line-height for body copy (`1.45–1.65`) and tighter line-height for display headings (`1.1–1.2`). Keep screen body weights `>= 400`.
- **Typographic Craft**:
  - Use `font-variant-numeric: tabular-nums` on KPIs, tables, lab values, timers, and calculators.
  - Use true typographic punctuation (`“ ”`, `‘ ’`, em-dash `—`, en-dash `–` for ranges) and never underline non-link text.
  - Prevent single-line orphans/widows in editorial and PDF layouts (`orphans: 2; widows: 2; break-after: avoid` on headings).

## 5. Grid, Spacing & Rhythm (*Müller-Brockmann*)
- **Systematic Spacing Scale**: Derive all padding, gaps, and margins from a constrained 4px/8px scale (`4, 8, 12, 16, 24, 32, 48, 64px` or `--space-*`). Keep intra-group spacing tight and inter-section spacing decisively wider.
- **Grid Discipline & Generous Whitespace**: Align text blocks, cards, and media to a coherent column grid; give dense layouts more breathing room than feels necessary on a first pass. Use whitespace as an active grouping tool before adding extra divider lines.

## 6. Usability, Cognitive Load & Interactive States (*NN/g*, *Laws of UX*, *GOV.UK*)
- **NN/g Core Heuristics**:
  - *Visibility of system status*: Surface clear, timely feedback for loading, saving, empty, and error states.
  - *Plain, user-centered language*: Write concise, human-readable labels, headings, and error messages that explain what happened and how to recover.
  - *Consistency & recognition over recall*: Follow platform conventions (Jakob's Law) and keep key context/actions visible without forcing memorization.
  - *Progressive disclosure*: Chunk dense content into 3–7 scannable groups (Miller's/Hick's Laws) and tuck secondary controls into drawers, tabs, or menus.
- **Interactive Polish & Accessibility**:
  - Design complete interaction states for every control: default, `:hover`, `:active`, `:focus-visible`, `:disabled`, and error.
  - Provide unmistakable `:focus-visible` outlines (never strip focus rings without a high-contrast replacement) and respect `prefers-reduced-motion`.
  - Keep primary interactive targets comfortable (`>= 44×44px` on touch per Apple HIG; `>= 24×24px` WCAG 2.2 AA minimum) with at most one filled primary CTA per focal region.

## 7. Information Design & Data Visualization (*Edward Tufte*)
- **High Data-Ink Ratio**: Let data carry the visual weight—avoid heavy chart grids, 3D effects, and redundant legends when direct labels are clearer.
- **Small Multiples & Micro/Macro**: Compare parallel metrics using consistent scales and repeating visual structures; present the macro takeaway first with clean paths to micro-details.

## 8. Medium-Specific Guardrails & Visual Verification
- **Webpages & Dashboards**: Use semantic HTML landmarks (`<header>`, `<nav>`, `<main>`, `<section>`), responsive CSS Grid/Flexbox with zero unintended horizontal overflow, and centralized CSS custom properties.
- **Generative UI (`<agent-embed>`)**: Bind to host CSS variables (`--card`, `--foreground`, `--primary`, etc.), keep text/SVG labels `>= 12px`, and never override `:root` theme colors.
- **HTML-to-PDF & Study Transes**: Enforce `break-inside: avoid` on figures, callouts, and compact tables; keep high-contrast structural anchors (section bars, callout fills, scannable tables) intact; preserve high-DPI rasters or crisp vector SVGs and `lcup-med-studio` subject themes.
- **Slides & Presentations (Applies to ALL Decks — Themed, Academic, Defense & Minimal)**:
  - **Zero Internal Metadata Leakage**: Never put presenter timing (`Target Runtime`, `Max 20 min`, `(15 min)`), slide-count tags (`10 Slides`), prompt/rubric labels (`NOT raw data`, `TIOC Arc`, `Option A`), file hashes/versions, protocol/ethics admin boxes (`Protocol Code`, `SDG Alignment`, `Institutional Pillar`, `Departmental Agenda`), or AI disclosures on the slide canvas. Keep all timing, rubric caveats, protocol codes, and governance notes strictly in **speaker notes** or companion documents.
  - **Title Slide Purity**: Restrict Title Slides to **Title, Authors, Adviser/Presenter, and Institution/Course/Date** only — zero metadata cards, agenda boxes, or runtime footers.
  - **Scannable, Non-Verbose Copy**: One core message per slide; prefer short scannable bullets (3–5 points per card/column, ~6–12 words each, generous whitespace, `>= 14–16pt` on dense academic slides and `>= 18pt` on standard slides; `>= 26–28pt` headings). Put full prose, exact verbatim quotes, and methodological caveats in speaker notes rather than crowding the canvas.
  - **"Simple / No-Fluff" Mode (Vince's Default Minimal Deck)**: Whenever Vince asks for a *simple*, *minimal*, *clean*, or *no-fluff* presentation (unless he asks for a themed deck), strictly use:
    - **Canvas & Palette**: Pure white (`#FFFFFF`) background and pure black (`#000000`) text only — zero accent colors, gradients, tinted cards, boxes, borders, divider lines, icons, logos, footers, or slide numbers.
    - **Typography**: `Arial` only (Bold for titles, Regular for body/subtitles).
    - **Title Slide**: Left-aligned bold title (~44–46pt, 1–3 words) in the lower-middle-left; **omit the subtitle** unless it adds genuinely required info (never add filler subtitles).
    - **Content Slides**: Asymmetric two-column layout — short stacked bold heading (~36pt, 1–2 blunt words, e.g., `Shoot`, `Agenda`) in the left column (~28% width, top-aligned) and 3–5 ultra-short bullets (~2–6 words each, ~18pt regular with generous blank-line spacing) in the right column.
    - **Copy Discipline (Zero Fluff)**: Use natural, plain phrasing — no corporate filler (`alignment`, `buffer`), no parenthetical timeboxes (`(15 min)`), and no meta-labels (`— optional`) on the slide canvas. Don't pad speculative bullets (a simple `Others` is fine); keep timing and facilitation notes in speaker notes or chat only.
- **Rendered Visual QA**: Before finishing visual changes, inspect the actual rendered output (browser preview, PDF QA sheet, or `<agent-embed>` view) to verify contrast, typography, alignment, zero clipping/overflow, and clean responsive/page breaks.
