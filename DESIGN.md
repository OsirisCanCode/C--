---
name: C--
description: "Safety by Removal: a compiler explorer and course for a memory-safe language with C's explicit style (v0.2.0)."
colors:
  zinc-ground: "#09090b"
  zinc-surface: "#0f0f12"
  zinc-raised: "#17171b"
  zinc-hover: "#1f1f24"
  code-well: "#0b0b0e"
  hairline: "#1e1e23"
  hairline-strong: "#2a2a31"
  hairline-emphasis: "#45454e"
  ink: "#f4f4f5"
  ink-secondary: "#a8a8b2"
  ink-muted: "#8b8b95"
  ink-faint: "#80808a"
  signal-blue: "#7c9cff"
  signal-blue-strong: "#9fb5ff"
  verdict-ok: "#4ade80"
  verdict-err: "#f87171"
  verdict-warn: "#fbbf24"
  syntax-keyword: "#9db4ff"
  syntax-type: "#d0b8ff"
  syntax-string: "#86e1a3"
  syntax-number: "#f5b97a"
  syntax-function: "#7fd4e6"
  syntax-comment: "#8a8a96"
  light-ground: "#ffffff"
  light-surface: "#fafafa"
  light-hairline: "#ebebee"
  light-ink: "#09090b"
  light-signal-blue: "#3355d6"
  light-verdict-ok: "#15803d"
  light-verdict-err: "#dc2626"
  light-verdict-warn: "#b45309"
typography:
  display:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"
    fontSize: "44px"
    fontWeight: 700
    lineHeight: 1.08
    letterSpacing: "-0.03em"
  headline:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"
    fontSize: "34px"
    fontWeight: 700
    lineHeight: 1.12
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"
    fontSize: "22px"
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: "-0.015em"
  verdict:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"
    fontSize: "24px"
    fontWeight: 700
    lineHeight: 1.1
    letterSpacing: "-0.02em"
  reading:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.7
  body:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.55
    fontFeature: "\"cv11\", \"ss03\""
  label:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"
    fontSize: "12.5px"
    fontWeight: 500
    lineHeight: 1.4
  code:
    fontFamily: "JetBrains Mono, Fira Code, ui-monospace, Menlo, Consolas, monospace"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: "21px"
    fontFeature: "\"liga\" 0, \"calt\" 0"
rounded:
  s: "4px"
  md: "6px"
  l: "10px"
  modal: "12px"
spacing:
  "1": "4px"
  "2": "8px"
  "3": "12px"
  "4": "16px"
  "5": "20px"
  "6": "24px"
  "8": "32px"
  "12": "48px"
  "14": "56px"
  "20": "80px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.zinc-ground}"
    typography: "{typography.label}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "30px"
  button-primary-hover:
    backgroundColor: "#ffffff"
  button-secondary:
    backgroundColor: "{colors.zinc-raised}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "30px"
  button-secondary-hover:
    backgroundColor: "{colors.zinc-hover}"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "30px"
  input-filter:
    backgroundColor: "{colors.zinc-surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "36px"
  nav-tab:
    backgroundColor: "transparent"
    textColor: "{colors.ink-muted}"
    typography: "{typography.label}"
    padding: "0 12px"
    height: "52px"
  nav-tab-active:
    textColor: "{colors.ink}"
  card-link:
    backgroundColor: "{colors.zinc-surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.l}"
    padding: "14px 40px 14px 16px"
  code-figure:
    backgroundColor: "{colors.code-well}"
    textColor: "{colors.ink}"
    typography: "{typography.code}"
    rounded: "{rounded.l}"
  callout:
    backgroundColor: "{colors.signal-blue}"
    textColor: "{colors.zinc-ground}"
    size: "19px"
  verdict-accepted:
    textColor: "{colors.verdict-ok}"
    typography: "{typography.verdict}"
  verdict-wrong-answer:
    textColor: "{colors.verdict-err}"
    typography: "{typography.verdict}"
  verdict-compile-error:
    textColor: "{colors.verdict-warn}"
    typography: "{typography.verdict}"
---

# Design System: C--

## Overview

**Creative North Star: "The Compiler's Workbench"**

C-- looks like a well-kept instrument: a near-black zinc ground, hairline rules instead of boxes, one cool blue signal, and code shown exactly as it is typed. Nothing decorates. Every visible mark is either structure (a 1px rule, a tonal step from ground to surface to raised) or information (a diagnostic, a verdict, a progress fill). The density is that of a developer tool: 13px UI text, 30px controls, tight 4px steps. Long-form reading opens up to a 16px column with generous line height.

The course is the workbench's sharpest expression, a judge bench. A calm reading column sits beside an editor and a grader. The grader shows input, expected output and the learner's output side by side, then gives a single large verdict word. Colour there is never mood. Green, red and amber mean accepted, wrong and did-not-compile, and they appear nowhere else as ornament.

Dark is the default theme; a full light theme mirrors every token through `html[data-theme]`. Both are first-class.

**Key Characteristics:**
- Zinc tonal layering (ground, surface, raised, hover) with hairline borders; almost no shadow.
- One accent, signal blue, for focus, callouts, progress and links.
- Semantic colours (ok, err, warn) carry meaning only: verdicts, diagnostics, hints.
- Inter for UI and reading; JetBrains Mono only for code, test data and diagnostics, never with ligatures.
- Tabular numerals wherever numbers are compared: counts, line numbers, verdict tables.

## Colors

A neutral zinc ramp with one blue signal and three semantic lights; the palette is quiet so that meaning can be loud.

### Primary
- **Signal Blue** (`signal-blue`; light theme `light-signal-blue`): the focus ring on every control, numbered callouts, progress fills (unit bars, the lesson progress track), prose links, the brand's "--" and the resume flag. Its soft tint (14% in dark, 9% in light) backs the resume banner, the comparison table's C-- column and focus halos on inputs.
- **Signal Blue Strong** (`signal-blue-strong`): hover state for diagnostic location links.

### Semantic
- **Verdict Green** (`verdict-ok`): Accepted verdicts, passing test rows, solved lesson and problem markers, the online status dot, successful run labels.
- **Verdict Red** (`verdict-err`): Wrong answer and runtime error verdicts, failing rows and the learner's mismatched output, error gutter dots and lines, diagnostic kinds and carets, the "common mistake" figure border.
- **Verdict Amber** (`verdict-warn`): compile errors and step-limit verdicts, hints, the unsaved-changes indicator, the armed "show solution" state, running status.

### Neutral
- **Zinc Ground** (`zinc-ground`): page background, header, footer, pane headers, the lesson bar.
- **Zinc Surface** (`zinc-surface`): cards, panels, the workbench, code-figure heads, row hover.
- **Zinc Raised** (`zinc-raised`) and **Zinc Hover** (`zinc-hover`): secondary buttons, inline code chips, the hover step above surface.
- **Code Well** (`code-well`): editor, outputs and code figures; one step darker than surface so code reads as recessed.
- **Hairline** (`hairline`), **Hairline Strong** (`hairline-strong`), **Hairline Emphasis** (`hairline-emphasis`): rules between regions, control borders, and hover borders respectively.
- **Ink** (`ink`) through **Ink Faint** (`ink-faint`): primary text, secondary text, muted labels and metadata, line numbers and placeholders.
- **Syntax** (`syntax-*`): keyword, type, string, number, function and comment colours, shared by the editor, outputs and static references. They are a closed set for code only.

### Named Rules
**The Meaning-Only Rule.** Green, red and amber appear only when they report a result: a verdict, a diagnostic, a hint, a state. Never use them for decoration, category tags or emphasis.

**The One Signal Rule.** Signal blue is the only accent. It marks attention (focus, callouts, progress, links), never large fills; the biggest blue areas on any screen are a 4px progress bar and a 34px flag disc.

**The Token-Only Rule.** Colours live in the theme tokens and nowhere else, so both themes stay complete. A new colour means a new token in both the dark and the light block.

## Typography

**Display Font:** Inter (with -apple-system, Segoe UI, Roboto, sans-serif), self-hosted variable 100 to 900, features `cv11` and `ss03` on.
**Body Font:** Inter.
**Label/Mono Font:** JetBrains Mono (with Fira Code, ui-monospace, Menlo, Consolas), self-hosted variable with italic.

**Character:** Inter is the site's established UI face and carries every word that is read; JetBrains Mono carries only what is typed or produced by the machine. The split tells a learner at a glance what is prose and what is program.

### Hierarchy
- **Display** (700, 44px, 1.08, -0.03em): the course hub title. The home hero runs at 42px/680 with -0.045em; both drop to 32px at 860px and below.
- **Headline** (700, 34px, 1.12, -0.025em): lesson titles, 27px on small screens. Documentation page titles use 650 at 32px.
- **Title** (650, 22px, 1.25): section headings in lessons and documentation; track headings on the hub use 700 at 28px.
- **Verdict** (700, 24px, 1.1): the single verdict word in the grader.
- **Reading** (400, 16px, 1.7): lesson prose, capped at 68ch, text-wrap pretty. Documentation prose runs 14.5px at 1.75, capped at 760px.
- **Body** (400, 13px, 1.55): the default UI size for tools, tables and controls.
- **Label** (500, 12.5px): buttons, tabs, breadcrumbs, metadata. Table headers in the course are Inter 11.5 to 12.5px at weight 500 in muted ink, sentence case.
- **Code** (JetBrains Mono, 13px / 21px): editor and workbench; lesson code figures run 13.5px / 22px; outputs and verdict-table data 12.5px.

### Named Rules
**The Typed-As-Written Rule.** Code never uses ligatures: `->` and `<=` stay two characters. `liga` and `calt` are off on every `pre`, `code`, `kbd` and `textarea`, and again inside the course.

**The Mono-Means-Machine Rule.** JetBrains Mono is for code, test inputs and outputs, diagnostics, file names and line numbers. Headings, lesson prose and verdict words are Inter.

**The Tabular Rule.** Any number that sits in a column or is compared (line numbers, solved counts, test numbers, timings) uses tabular numerals.

## Layout

The site is a fixed app shell: a 52px header (brand left, centred nav tabs, command trigger and theme toggle right), a scrolling view, and a 30px footer. Documentation pages sit in a 1120px container with 56px / 32px padding. Content grids are bordered hairline grids (1px gaps over a hairline background) or simple two to four column grids with 12px gaps.

The playground and the lesson page are split screens. The playground split is resizable by a 1px rule that lights blue on hover. A lesson splits 47 : 53 between a reading column (max 720px, right-aligned against the divider) and the workbench. Below it sits a 46px lesson bar with breadcrumb on the left and solved count plus a 200px progress track on the right.

Spacing steps in 4px: 4, 8, 12, 16, 20, 24, 32, then 48, 56 and 80 for section breaks. Controls are 30px (large 38px), compact actions 24 to 26px.

Breakpoints are 1520, 1280, 1100, 860 and 520px. At 1280 the lesson split becomes even and the unit crumb hides. At 1100 and below the lesson stacks: the lesson bar becomes sticky and shows a "Problem" jump button, and the workbench takes at least a full viewport with a 420px editor. At 860 the header wraps its nav to a second scrolling row, grids collapse to one column, and the verdict table drops its Test column.

**The Readable-Without-Script Rule.** Every server-rendered page reads without JavaScript. Script-only controls carry `js-only`, and the lesson workbench degrades to a readable problem sheet.

## Elevation & Depth

Depth is tonal, not cast. Regions separate by stepping through ground, surface, raised and code well, and by 1px hairlines. Shadows are reserved for things that float above the page (modals, toasts, the home code window) and for the primary button's faint lift.

### Shadow Vocabulary
- **Lift** (`box-shadow: 0 1px 2px rgba(0,0,0,.5)`; light `rgba(0,0,0,.06)`): primary buttons only.
- **Float** (`box-shadow: 0 24px 64px -12px rgba(0,0,0,.7), 0 0 0 1px #2a2a31`): modals, toasts and the hero code window. It carries its own hairline ring.
- **Focus halo** (`box-shadow: 0 0 0 3px` signal-blue soft): inputs and selects on focus, paired with a blue border.

### Named Rules
**The Flat-By-Default Rule.** Surfaces at rest are flat. Use a tonal step or a hairline before you reach for a shadow, and use a shadow only for layers that float.

## Shapes

Gently rounded and small. Controls, chips and inline code use 4 to 6px (`rounded.s`, `rounded.md`); cards, code figures, tables and banners use 10px (`rounded.l`); modals 12px. Status dots, callouts, the resume flag and avatars are full circles. Progress and unit bars are 4px tall with 2px ends. Active tabs are marked by a 2px underline in ink with rounded top corners, never by a filled pill.

## Components

### Buttons
Compact and decisive; the primary button is inverted ink rather than accent.
- **Shape:** gently rounded (6px), 30px tall, 12px horizontal padding; large variant 38px / 16px.
- **Primary:** ink background with ground-coloured text, weight 600 and the Lift shadow. Hover goes to pure white (dark) or a lighter charcoal (light). Pressing nudges it down 1px.
- **Secondary:** raised zinc with a strong hairline border; hover steps to the hover tone and emphasis border.
- **Ghost:** transparent with secondary ink; hover gains a raised background.
- **Focus:** a 2px signal-blue outline at 2px offset, everywhere.
- **Loading:** an 11px ring spinner replaces the play icon; the cursor becomes progress.

### Chips and Pills
- **Style:** mono 10.5px, muted ink, raised background, 1px hairline, 4px radius (version tag, counts, status pill).
- **State:** status pills tint with their semantic colour (9% fill, 35% border) for running, success and error.

### Cards / Containers
- **Corner Style:** 10px.
- **Background:** zinc surface; hover steps to raised and the border to emphasis.
- **Shadow Strategy:** none (see Elevation).
- **Border:** 1px hairline.
- **Internal Padding:** 14 to 30px depending on density.

### Inputs / Fields
- **Style:** surface background, strong hairline border, 6px radius, 36px tall.
- **Focus:** the border turns signal blue with a 3px soft blue halo.

### Navigation
Inter 13px weight 500 tabs in muted ink. Hover moves to secondary ink and active to full ink, with a sliding 2px ink indicator under the header rule. Below 860px the tabs move to a second row that scrolls horizontally.

### Code Figure
Code shown in lessons and references sits in a code well with a 38px surface head (mono file name, copy and Run actions). Output follows under a dashed rule, in a label-and-value grid. A "common mistake" figure takes a red-tinted border and shows the stage name and diagnostic in red.

### Numbered Callout
A 19px signal-blue disc with a bold 11px number ties one line of code to the sentence that explains it. The disc appears both at the end of the code line and at the start of the sentence. Both are `aria-hidden` because the pairing is visual and the prose stands alone. Hovering or focusing either one lights its pair (scale 1.18 and a soft blue ring).

### Verdict Panel
The grader's answer. A large verdict word (Accepted, Wrong answer, Runtime error, compile and step-limit states) is coloured by meaning and reveals left to right with a short clip and blur. Beside it sits a tabular pass summary. Below is a test table with the columns #, Test, Input, Expected, Your output and Result. Input and output cells are mono `pre` that never wrap, and a failing row turns the learner's output red. Each Result is a dot and word: green pass, red fail, amber step limit, hollow pending.

### Unit Bars and Resume Flag
On the course hub each track shows a row of unit bars. Each bar's width is its share of the track's lessons (classes `ux-w1` to `ux-w6`, flex 1 to 6). The bar fills in signal blue as lessons are solved. Because the CSP forbids inline style attributes, dynamic widths and fills are set through CSSOM (`element.style.transform`) or by class, never with `style=""` in markup. A "You stopped here" banner (a blue flag disc, the label, the lesson link and a Resume button) marks where the learner left off. Lesson rows show a hollow, half-filled or green dot for not started, started and done.

### Lesson Bar
A 46px bar under the header: track / unit / lesson breadcrumb on the left, and solved count and a thin blue progress track on the right. At 1100px and below it sticks to the top of the scrolling view and gains a primary "Problem" button that jumps to the workbench.

## Do's and Don'ts

### Do:
- **Do** use the theme tokens for every colour and define any new token in both dark and light blocks.
- **Do** keep green, red and amber for verdicts, diagnostics and hints only (The Meaning-Only Rule).
- **Do** set code, test data and diagnostics in JetBrains Mono with ligatures off; set everything read as prose in Inter.
- **Do** use tabular numerals for counts, line numbers and test tables.
- **Do** separate regions with 1px hairlines and tonal steps before considering a shadow.
- **Do** show test input, expected output and the learner's output side by side as mono `pre`, unwrapped and scrollable.
- **Do** pass dynamic sizes through CSSOM or a class scale, because the server's CSP allows no inline style attributes.
- **Do** keep the visible version at v0.2.0 until the maintainers bump it.

### Don't:
- **Don't** put kicker or eyebrow labels above headings in the course.
- **Don't** wrap test input or output; a wrapped line reads as a newline and makes the checker look unfair.
- **Don't** use signal blue for large fills or a second accent beside it.
- **Don't** enable ligatures in any code surface.
- **Don't** add inline `style` attributes to server-rendered markup.
