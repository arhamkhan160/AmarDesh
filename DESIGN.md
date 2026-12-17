---
name: AmarDesh
description: Street problems in Dhaka, painted onto the public record.
colors:
  asphalt: "#2b2a27"
  asphalt-2: "#34322e"
  asphalt-line: "#46433d"
  rice: "#f4f2ea"
  rice-dim: "#cbc6b8"
  green: "#0a7a55"
  red: "#d42838"
  yellow: "#f3b31b"
  grey: "#6f6e68"
  lime: "#eceee8"
  lime-2: "#e0e3db"
  ink: "#1f1e1b"
  ink-dim: "#4c4a44"
  rule: "#c4c7be"
  green-ink: "#00603f"
  red-ink: "#b81d2c"
  yellow-ink: "#6e4d00"
  paper: "#ffffff"
typography:
  display:
    fontFamily: "Anek Bangla, Noto Sans Bengali, Nirmala UI, system-ui, sans-serif"
    fontSize: "clamp(2rem, 5.2vw, 4.9rem)"
    fontWeight: 700
    lineHeight: 1.12
  headline:
    fontFamily: "Anek Bangla, Noto Sans Bengali, Nirmala UI, system-ui, sans-serif"
    fontSize: "clamp(1.8rem, 3.4vw, 2.8rem)"
    fontWeight: 700
    lineHeight: 1.12
  headline-app:
    fontFamily: "Anek Bangla, Noto Sans Bengali, Nirmala UI, system-ui, sans-serif"
    fontSize: "clamp(1.5rem, 2.4vw, 1.9rem)"
    fontWeight: 700
    lineHeight: 1.12
  title:
    fontFamily: "Anek Bangla, Noto Sans Bengali, Nirmala UI, system-ui, sans-serif"
    fontSize: "1.35rem"
    fontWeight: 700
    lineHeight: 1.2
  body:
    fontFamily: "Anek Bangla, Noto Sans Bengali, Nirmala UI, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Anek Bangla, Noto Sans Bengali, Nirmala UI, system-ui, sans-serif"
    fontSize: "0.9rem"
    fontWeight: 600
    lineHeight: 1.3
rounded:
  hairline: "2px"
  plate: "3px"
spacing:
  s1: "4px"
  s2: "8px"
  s3: "12px"
  s4: "16px"
  s5: "24px"
  s6: "32px"
  s7: "56px"
  s8: "clamp(72px, 9vw, 128px)"
  edge: "clamp(20px, 4vw, 56px)"
components:
  plate-go:
    backgroundColor: "{colors.yellow}"
    textColor: "{colors.ink}"
    rounded: "{rounded.plate}"
    padding: "8px 18px"
    height: "44px"
  plate-go-hover:
    backgroundColor: "{colors.rice}"
    textColor: "{colors.ink}"
  plate-go-app-hover:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.yellow}"
  plate-line:
    backgroundColor: "transparent"
    textColor: "{colors.rice}"
    rounded: "{rounded.plate}"
    padding: "8px 18px"
    height: "44px"
  plate-line-hover:
    backgroundColor: "{colors.rice}"
    textColor: "{colors.ink}"
  plate-lg:
    padding: "10px 22px"
    height: "56px"
  chip-waiting:
    backgroundColor: "{colors.red}"
    textColor: "{colors.paper}"
    rounded: "{rounded.plate}"
    padding: "3px 10px"
    typography: "{typography.label}"
  chip-being-fixed:
    backgroundColor: "{colors.yellow}"
    textColor: "{colors.ink}"
    rounded: "{rounded.plate}"
    padding: "3px 10px"
  chip-fixed:
    backgroundColor: "{colors.green}"
    textColor: "{colors.paper}"
    rounded: "{rounded.plate}"
    padding: "3px 10px"
  chip-turned-down:
    backgroundColor: "{colors.grey}"
    textColor: "{colors.paper}"
    rounded: "{rounded.plate}"
    padding: "3px 10px"
  logo-chip:
    backgroundColor: "{colors.rice}"
    rounded: "{rounded.plate}"
    padding: "4px 10px"
  field:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.plate}"
    padding: "8px 12px"
    height: "44px"
  filter-on:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.rice}"
    rounded: "{rounded.plate}"
    padding: "4px 12px"
    height: "40px"
  app-bar:
    backgroundColor: "{colors.asphalt}"
    textColor: "{colors.rice}"
    padding: "10px clamp(20px, 4vw, 56px) 16px"
---

# Design System: AmarDesh

## Overview

**Creative North Star: "Alpana on the Asphalt"**

The street is the page, and a report is paint on the road: a mark the city cannot drive past. The landing page is warm asphalt from top to bottom, never pure black, painted in the alpana technique of Pohela Boishakh road art. That means thick rice-white line work and flat fills of flag green, flag red and turmeric yellow, laid out like road markings. The vocabulary is lane lines, a dashed centre line, a yellow cross-hatched box junction, a zebra crossing and a shapla (water lily) alpana. Nothing is decoration that a painter could not lay down with a brush on tarmac.

The working app moves onto a whitewashed limewash wall so it reads in daylight. It keeps asphalt only for its top bar (with a painted yellow centre line), brand panels, popups and toasts. On the wall, paint carries state, never ornament: red waiting, yellow being worked, green fixed, grey turned down. The four colours mean the same four things everywhere.

Key headings and primary actions are bilingual, Bangla first, in one typeface. Controls are painted plates with hard edges: thick borders, a 3px corner, no shadows, no glass, no smooth gradients, no cards on cards. The AmarDesh logo keeps its own colours on a rice-white painted chip.

**Key Characteristics:**
- Asphalt ground across the whole landing page; limewash ground only inside the app.
- Flat paint in four colours, each locked to one case status.
- Thick rice-white line work (3-6px), roughened by one SVG displacement filter.
- One variable typeface (Anek Bangla) for both scripts, Bangla stacked over English.
- Hard-edged painted plates as the single control family, with 3px corners.
- Depth by ground change, borders and paint; no shadows.

## Colors

Asphalt and limewash grounds, rice-white line paint, and the flag's green and red plus turmeric yellow as flat paint.

### Primary
- **Turmeric Yellow** (yellow): the go colour. It fills the primary Report plate and the box junction. It is also the app bar centre line, the active-tab bar, focus rings, selection, the toast border, English heading lines on asphalt and the FAQ plus icon. It doubles as the "being fixed" status.
- **Flag Green** (green): "fixed". Used for chips, status track step three, map tags, overview bars and the set-location plate.
- **Flag Red** (red): "waiting" and "reopened". Used for chips, status track step one, map tags and default category thumbs.

### Neutral
- **Warm Asphalt** (asphalt): landing ground, app bar, sign-in brand panel, waiting screen, map popups, toasts.
- **Lighter Asphalt** (asphalt-2): alternate road bands (How it works, the case strip, the FAQ, the footer).
- **Asphalt Seam** (asphalt-line): dividers on asphalt, including the FAQ rules.
- **Rice Paint** (rice): line work, text and outline plates on asphalt; the logo chip.
- **Dry Rice** (rice-dim): secondary text on asphalt.
- **Road Grey** (grey): the "turned down" status only.
- **Limewash** (lime) and **Limewash Shade** (lime-2): the app ground; the shade fills empty severity bars and the map loading ground.
- **Ink** (ink) and **Faded Ink** (ink-dim): text, borders and selected filters on limewash.
- **Chalk Rule** (rule): list dividers, ghost step outlines, thread borders.
- **Paper** (paper): fields, selected rows and queue cards on limewash; text on red, green and grey paint.

### Tertiary
- **Deep Green / Deep Red / Deep Turmeric** (green-ink, red-ink, yellow-ink): the paints darkened so they pass AA as text and thin marks on limewash. Used for links, errors, overview figures and severity fills.

### Named Rules
**The Paint Is Status Rule.** Red means waiting or reopened, yellow means verified, assigned or in progress, green means resolved and grey means rejected. Never use them for any other meaning. The one exception is yellow as the go, focus and heading-accent colour.

**The Ink Twin Rule.** On limewash, paint used as text or a thin mark switches to its ink twin. Full-strength paint appears there only as filled areas.

**The Road Then Wall Rule.** The landing page stays on asphalt end to end. Limewash belongs to the app. Do not drop a pale band into the middle of the road.

**The Warm Black Rule.** The darkest ground is asphalt (#2b2a27), never pure black.

## Typography

**Display Font:** Anek Bangla (with Noto Sans Bengali, Nirmala UI, system-ui)
**Body Font:** Anek Bangla

**Character:** One variable family with a width axis covers both scripts. Bangla runs wide (112%) in headings and plates, and condensed (88%) in the hero so it fits the lane.

### Hierarchy
- **Display** (700, clamp(2rem, 5.2vw, 4.9rem), 1.12): landing hero only, max 22ch. The English line is clamp(1.3rem, 2.3vw, 2.1rem) in yellow.
- **Headline** (700, clamp(1.8rem, 3.4vw, 2.8rem)): landing section headings, Bangla in rice with the English line in yellow.
- **Headline (app)** (700, clamp(1.5rem, 2.4vw, 1.9rem)): app page headings, with the English line in green-ink.
- **Title** (700, 1.35rem): step headings and case titles. On bilingual titles the English line is 1.05rem, weight 500, dimmed.
- **Body** (400, 1.0625rem, 1.55): running text, with measures held at 34-42rem.
- **Label** (600, 0.85-0.95rem): chips, filters, metadata and tabular figures.

### Named Rules
**The Bangla First Rule.** In a bilingual heading, Bangla stacks on top (line-height 1.3, width 112%) with English beneath at a gap of 0.15em. In a bilingual plate, Bangla comes first, separated from the English by a 2px rule in the text colour.

**The One Family Rule.** Anek Bangla is the only typeface.

## Layout

Spacing follows a fixed scale (s1-s8). The page edge is fluid (clamp 20-56px) and so is the section rhythm (clamp 72-128px). Landing sections are full-bleed road bands alternating asphalt and asphalt-2. Content centres at a max of 1120px in a 5:7 split (heading on the left, sticky in How it works) that collapses at 860px. The case strip scrolls sideways as a road strip.

The app is a sticky asphalt bar over limewash. Issues use a list-detail split (list 320-420px, detail max 900px), and the map sits beside a 300-380px side list. Both stack at 860px. The ward queue is a three-column board that collapses at 900px, and the report form is a 5:7 split that collapses at 760px. Targets are at least 40px, and primary controls and fields are 44px.

## Elevation & Depth

The system is flat. There are no shadows; the map library's controls and popups have theirs removed. Depth comes from ground change (asphalt to asphalt-2 to limewash to paper), thick borders (2-6px) and paint. A selected row turns paper white with a 2px ink border instead of rising.

### Named Rules
**The Painted Not Lifted Rule.** Nothing casts a shadow. To stand out, an element gets a heavier border, a paper ground or paint.

## Shapes

Every plate, chip, field, card, photo, tag and the logo chip has a 3px corner; thin bars use 2px. Circles are reserved for route stops, case dots and status dots. Lines are thick: 2px for app chrome, 3px for plates and photos, 4-6px for landing marks and the box junction. Repeating hard-stop stripes (lane lines, centre lines, zebra crossing, cross-hatch) are road paint and belong to the world. Line art on asphalt goes through one SVG turbulence filter (`#paint`) so its edges read as brushed. Steps not yet reached are dashed ghost outlines.

## Components

### Buttons (Painted Plates)
- **Shape:** 3px corner and a 3px border in the text colour (2px at the small app size).
- **Go:** turmeric fill and ink text, 44px minimum height (56px large). On asphalt the hover turns rice; in the app it turns ink with yellow text.
- **Line:** transparent with a border in the text colour. Hover fills with that colour and inverts the text.
- **Press:** moves down 2px over 0.15s on the shared ease-out curve. Disabled plates sit at 55% opacity.
- **Bilingual:** Bangla first at 110% width, then a 2px rule, then English.

### Chips (Status Paint)
Flat status fill with a 3px corner, 3px 10px padding, weight 600 and no border.

### Case Marks (landing)
A painted status dot (40px, 5px rice ring, brushed by the filter) beside the case title on asphalt-2, underlined with a 6px bar in the status paint. They sit on a road strip with a dashed rice centre line and 5px rice edges.

### Cards / Containers (app)
3px corners, paper on limewash, a 2px chalk-rule border (ink when emphasised), 12-24px padding and no shadow.

### Inputs / Fields
Paper fill, 2px ink border, 3px corner, 44px minimum height. Focus shows a 3px yellow outline. On error the border turns red-ink, with the message in red-ink. The photo drop zone uses a 3px dashed border that turns solid once a photo is added.

### Filters and Segmented Toggles
A 2px ink outline, 3px corner and 40px minimum height. When pressed, the fill turns ink with rice text and the count turns yellow.

### Navigation
- **Landing header:** sticky asphalt with a 2px seam below. The logo sits on its rice chip at top left. Links are rice text with a 3px yellow underline on hover. Below 860px the links move into a rice-bordered asphalt menu.
- **App bar:** sticky asphalt with a dashed yellow centre line along its foot. Tabs carry a 4px bottom bar that is dim on hover and yellow when current.

### FAQ (landing)
It sits on asphalt-2 between 2px seam rules. Questions are rice and turn yellow on hover, answers are dry rice, and a yellow plus icon rotates to a cross when open.

### Status Track (signature)
Steps sit in equal columns. Steps that have been reached fill with their paint: red, then yellow, then green (grey if rejected). Steps not yet reached are dashed chalk outlines.

### Map Case Tags (signature)
A 58px photo tag framed in its status paint, with a painted pointer below. The selected tag scales to 1.15 with an ink outline. Tags drop in with a 40ms stagger.

### Alpana Line Work (signature motion)
The yellow route line draws itself on scroll, and the shapla blooms in ring by ring on load. With reduced motion, both appear already drawn.

## Do's and Don'ts

### Do:
- **Do** keep every status in its paint, everywhere it appears.
- **Do** keep the landing page on asphalt from header to footer.
- **Do** set key headings and primary actions in Bangla and English, Bangla first.
- **Do** use the 3px corner and 2-6px solid borders on every control and container.
- **Do** switch to the ink twins when paint is used as text on limewash.
- **Do** draw road markings as repeating hard-stop stripes, and pass alpana line work through the `#paint` filter.
- **Do** show the logo in its own colours on the rice-white chip.
- **Do** give every animation a reduced-motion fallback that shows the finished drawing.

### Don't:
- **Don't** add shadows, glass, blur or smooth colour gradients.
- **Don't** use pure black.
- **Don't** put a pale limewash band on the landing page.
- **Don't** nest cards inside cards.
- **Don't** add a second typeface or an icon font.
- **Don't** invent figures, testimonials or counts.
