# 8. Design System: "The Scouting Archive"

The look is a collage scrapbook built around an exact analytics core. **The ornament sits around the data, never on top of it.** Tables, charts and money figures render on clean paper surfaces, use tabular numerals and meet AA contrast. Texture, tape and stamps belong to frames, headers and transitions.

## 8.1 Tokens

| Token | Value (light) | Use |
|---|---|---|
| `--paper` | `#F3ECDD` | Page background (cream newsprint) |
| `--paper-raised` | `#FBF7EE` | Data sheets (cleaner, for legibility) |
| `--ink` | `#1F1E1C` | Body text, table text |
| `--ink-soft` | `#5B574F` | Metadata, typewriter captions |
| `--navy` | `#1D2B4A` | Headlines, primary actions, "observed" data |
| `--red` | `#A8322D` | Stamps, warnings, illegal trades, "over apron" |
| `--orange` | `#C9692C` | Highlights, the basketball, "predicted" data |
| `--green-ink` | `#3F5F45` | "Legal" stamps, positive value change |
| `--tape` | `rgba(226,212,170,.75)` | Washi/masking tape |

Dark mode is an "archive at night": charcoal board (`#1B1A18`), dim kraft paper sheets, and the same ink hues brightened to keep contrast.

**Showing what kind of number it is (consistent everywhere):**
- *Observed:* solid ink.
- *Predicted:* orange with an interval whisker, or a fan chart.
- *Simulated:* a distribution graphic with a small "SIM" stamp.
- *Assumed (user input):* a handwritten-style annotation with a pencil underline.

## 8.2 Type

| Role | Typeface (Google Fonts) |
|---|---|
| Headlines / cut-out display | **Anton** or **Bebas Neue** (condensed sports-page) |
| Metadata, labels, IDs | **Special Elite** for decoration, **IBM Plex Mono** for anything dense |
| Annotations | **Caveat**, used sparingly, never for numbers you need to read |
| Body and tables | **IBM Plex Sans** with `font-variant-numeric: tabular-nums` |

## 8.3 Module personalities

- **Player DNA (scouting archive):** dossier folders with tabs. Each player is a **scouting card** with a halftone portrait, an archetype badge stamp, a skill radar drawn like a pencil sketch and a stat strip. The comparison board pins two cards, with red string between matching attributes. The archetype map is a UMAP scatter on graph paper, with clusters circled in marker.
- **Trade Lab (the desk):** the two franchises' sheets sit side by side. Player cards and **pick slips** (ticket-stub style, with the protections printed) can be dragged between them. The CBA result lands as a stamp: green **LEGAL** or red **VOID**, with the list of rules checked clipped underneath. Each side's value change shows as interval bars.
- **Front Office (GM's notebook):** ruled-paper roster sheets. A ledger-style payroll with tax and apron lines drawn as thresholds. A magnetic rotation board. Multi-season fan charts on graph paper.
- **AI GM (analyst's notebook):** answers appear as typed memos. Each figure has a footnote marker that opens the tool result behind it. The confidence and limitations sit in a margin note.

## 8.4 Motion

- Cards lift 2px on hover, with a slight rotation (±0.6°) and a shadow.
- Stamps animate scale 1.15 → 1 with a 40 ms ink bleed. They play once, never on loop.
- Paper shifts on route change (translate 6px with a fade).
- `prefers-reduced-motion` turns off all of the above and the loader animation.

## 8.5 The Swish loader

- **Render:** an SVG rim and backboard, with the net drawn on `<canvas>` as a **Verlet mass-spring mesh** (about 6×8 nodes, constraint relaxation each frame). When the ball, a stylised orange sphere with seams, collides with the net nodes, they get a downward impulse. The net stretches and then springs back. Total JS for the loader is about 6 KB or less, with no physics library.
- **Timing:** the loader only appears if loading takes longer than **300 ms**. Once content is ready, the current drop finishes (≤ 450 ms) and the page cuts in with a short net-snap. It never holds a ready app. Route changes use a 600 ms swish wipe.
- **Branding:** a **SWISH** wordmark set in condensed cut-out letters on a paper texture. It rotates through captions in typewriter type: "Building the next contender…", "Crunching the numbers…", "Preparing the scouting report…".
- **Reduced motion:** a static frame of the ball in the net, with the caption.

## 8.6 Imagery

Player headshots and NBA marks are NBA property. Phase 7 needs a decision: use official headshots only where the terms allow it, or use **generated halftone silhouettes with the jersey number**. Team identity comes from a colour swatch plus abbreviation, not logos, until usage is confirmed. Vintage photo textures will come from public-domain or properly licensed archives.
