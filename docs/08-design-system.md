# 8. Design System: "Volt Grid"

_Owner decision, 2026-11-26: replaces the earlier "Scouting Archive" collage-scrapbook look. The owner supplied a neo-brutalist fashion-site reference (bold green header, grid paper, outlined blocks with hard shadows, a circle set into a headline letter, a diagonal sale ribbon) and asked for something in that spirit without copying its colours._

The look is neo-brutalist and loud around the edges, exact in the middle. **Decoration frames the data and never sits on top of it.** Tables, charts and money figures render on plain surfaces with tabular numerals and meet AA contrast. Grid paper, offset shadows, the ball and the ribbon belong to headers, cards and transitions.

## 8.1 Tokens

Defined in `apps/web/src/app/globals.css`.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#F2F4EA` | `#121311` | Page background, with a 120px grid of `--grid` lines |
| `--surface` | `#FFFFFF` | `#1B1C19` | Data surfaces (tables, cards) |
| `--surface-2` | `#F7F8F1` | `#222420` | Table headers, row hover, gauge track |
| `--ink` / `--line` | `#0E0E0E` | `#F2F3EC` | Text and the 2px outlines |
| `--ink-soft` | `#55584E` | `#A7AB9D` | Metadata, captions |
| `--volt` | `#CFFF2E` | `#C8F72B` | The one loud accent: header, primary buttons, ranges, "under" chips |
| `--on-volt` | `#0E0E0E` | `#0E0E0E` | Text on volt, both modes |
| `--orange` | `#FF5B1F` | `#FF7B47` | The basketball; tax and apron lines; "over" chips |
| `--red` | `#D42A24` | `#FF6B63` | Missing values, errors |
| `--shadow-color` | ink | volt | Hard offset shadows (6px cards, 4px buttons) |

**Showing what kind of number it is (consistent everywhere):**
- *Observed:* bold, solid.
- *Assumed:* dashed underline, always with its low–high range beside it.
- *Missing:* a red `MISSING` chip. Never a blank that looks like zero.
- *Predicted* (Phase 3+): orange with an interval whisker or fan chart.
- *Simulated* (Phase 5+): a distribution graphic with a `SIM` chip.

## 8.2 Type

| Role | Typeface (Google Fonts) |
|---|---|
| Display headlines | **Bricolage Grotesque**, large, tight tracking (−0.035em) |
| Body and tables | **Space Grotesk** with `font-variant-numeric: tabular-nums` |
| Labels, chips, metadata | **JetBrains Mono**, uppercase, wide tracking |

## 8.3 Components

- **Box:** surface + 2px ink outline. With `box-shadow`, a 6px hard offset shadow. Clickable boxes **press in** on hover (shift 3px, shadow halves) and fully on click.
- **Button:** volt fill, ink outline, 4px hard shadow, presses in the same way. Arrows `↘` mark forward actions.
- **Chips:** pill, 2px outline, mono caps. Volt = under, orange = over, dashed = range crosses or unknown, red = missing.
- **Ball in a word:** an orange ball in a volt ring replaces an "o" in hero headlines ("Every payr●ll", "Find a pr●"). It is the stand-in for the reference's circled photos; we do not use player photos (§8.6).
- **Ribbon:** a volt band tilted −4°, scrolling slowly. **Its items must be facts computed from the data** (e.g. teams over the tax), never slogans dressed as data. Screen readers get the list once, plainly.
- **Payroll gauge:** outlined track; volt band = payroll range; ink bar = estimate; solid ink tick = salary cap; dashed orange ticks = tax and aprons. Values are listed in the chips beside it.

## 8.4 Motion

- Boxes and buttons press in on hover and click (120 ms).
- Pages fade up 8px on load (220 ms).
- The ribbon scrolls continuously (38 s loop).
- `prefers-reduced-motion` turns all of it off, ribbon included.

## 8.5 Loading

**Intro splash** (`apps/web/src/components/IntroSplash.tsx`, home page): on the first hard load of a session, a full-screen hoop on grid paper. The ball drops from off-screen *through* the rim (the hoop is drawn in two layers, back and front, so the ball passes behind the front of the rim and the net), the net stretches and snaps back, then the hoop fades and the same ball spins up and shrinks into the "o" of "payroll" (`#hero-ball`). About 2 s.
- Plays once per browser session (`sessionStorage`); any click or key skips it.
- Never plays with `prefers-reduced-motion`, and never shows without JavaScript: an inline script decides before first paint and sets `html[data-intro="play"]`; the splash is `display:none` otherwise, so repeat visits don't flash it.
- If the "o" is off-screen (page reloaded while scrolled), the ball fades out instead of flying.

**Route loading** (`app/loading.tsx`): shown only if a page takes longer than **300 ms**; never holds a page that is ready. An outlined backboard and rim with the ball dropping through, captioned "Pulling the file…". Reduced motion shows a static frame.

## 8.6 Imagery

Player headshots and NBA marks are NBA property. Until usage is confirmed, players are shown as **initials in a volt circle**, and teams as their abbreviation, not logos or team colours. Phase 7 decides whether official headshots can be used where the terms allow.

## 8.7 Module personalities (to build)

- **Player DNA:** the player file grows an archetype chip, a skill radar drawn in ink with a volt fill, and a comparison view that pins two files side by side.
- **Trade Lab:** two team ledgers side by side; players and pick slips move between them; the CBA result lands as a big chip, volt **LEGAL** or red **VOID**, with the rules checked listed underneath; each side's value change as interval bars.
- **Front Office:** the payroll board and ledger (built), a rotation board, and multi-season fan charts on the grid.
- **AI GM:** answers as boxed memos; every figure has a footnote that opens the tool result behind it; confidence and limits in a side note.
