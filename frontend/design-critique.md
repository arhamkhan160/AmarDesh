# Design Critique: AmarDesh app (sign-in, dashboard and all app pages)

Reviewed at 1440×900 and 375×812, in both sample-data mode and live mode (the real Supabase account, which has no issues yet).

## Overall Impression
The issue screens (list + detail, queue, map) already have a clear system: green ink, a yellow accent and status chips. The two screens people see first don't use it. Sign-in is a 240px column floating in an empty cream page. The live dashboard, with no data yet, is four zeros and three empty boxes. Those two screens make the product look unfinished.

## Usability
| Finding | Severity | Recommendation |
|---|---|---|
| Sign-in gives no hint of what AmarDesh is or why you'd sign in; 85% of a desktop screen is empty | 🔴 Critical | Two-panel layout: a brand panel (what it does, live proof) beside a form at a usable width |
| Sign in / Create account is a link that sits 60px below the form, easy to miss | 🟡 Moderate | A segmented switch above the form; the form keeps its place when switching |
| No way to see the password you're typing | 🟡 Moderate | Show/hide toggle in the password field |
| Loading and "server waking up" states are a single grey line in the middle of a blank page; Render's cold start takes up to a minute | 🔴 Critical | Branded wait screen that says the free server is waking, with progress and an automatic retry |
| The live dashboard with no issues: 0 / 0 / 0 / 0.0 and three empty boxes with no explanation | 🔴 Critical | Empty states that say what goes there and what to do next (for example, "No reports yet. Citizens' reports appear here") |
| The People page has no count, no search, and its table runs off narrow screens | 🟡 Moderate | Header with counts per role, a filter box, and a table that wraps into cards on small screens |
| The role badge in the live header ("Admin") sits off-centre: a span styled as a radio | 🟢 Minor | A proper badge with the user's name or email |

## Visual Hierarchy
- **What draws the eye first:** on the dashboard, the dark "Open issues" card. With data that's right; at 0 it shouts about nothing.
- **Reading flow:** H1, then stats, then panels: fine. Panel titles (14px semibold) are too close in size to body text, so the panels read as one grey mass.
- **Emphasis:** on sign-in, nothing leads. The heading, labels and button are all small and the same weight of green.

## Consistency
| Element | Issue | Recommendation |
|---|---|---|
| Header right side | Sample mode has a 3-way role switch; live mode has a fake radio plus "Sign out" | One account cluster: role badge, name, sign out |
| Panel titles | `.ad-panel h2` sizes vary per view | One section-title token |
| Sign-in / loading screens | Don't use the app shell or tokens (no header, no surface colour) | Build them from the same tokens (`--p-inv-bg` panel, surface cards) |
| Letter avatars ("Ga", "Br") for issues without photos | Look like placeholder initials | Category glyph on a tinted tile |

## Accessibility
- **Colour contrast:** ink #0b3b2c on #f7f4ea is about 12:1, and muted #4c5f56 is about 6:1, so both pass. Yellow #f5c518 must only ever carry dark text, which holds today.
- **Touch targets:** header tabs and chips are about 32px tall, under the 44px mobile minimum. Raise them on touch screens.
- **Text readability:** 12–13px meta text in lists is small; use 13px as the floor and `tabular-nums` for counts.

## What Works Well
- The status system (red / yellow / green / grey dots, chips and map columns) is consistent and readable everywhere.
- The list + detail layout and the kanban queue are clear and fast to scan.
- The type and colour choices (Familjen Grotesk, deep green, signal yellow) feel local and civic rather than generic SaaS.

## Priority Recommendations
1. **Rebuild sign-in** as a two-panel screen: a deep-green brand side with a real street photo and plain copy, and a form side with a sign-in/create switch, a password toggle and a full-width button.
2. **Give the dashboard empty and wait states**: a branded cold-start screen with automatic retry, and every panel saying what will appear there.
3. **One account cluster in the header** and a tidier People page (counts, filter, responsive rows), all from shared tokens.

---

## Design System Audit (app layer)

### Summary
**Scope:** `public/assets/system.css` (the shared kit) and `src/app/app.css` (the app layer). **Issues found:** 7. **Score:** 72/100.

The kit is sound. It has spacing `--s-1…10` on a 4px base, a type scale `--t-label…--t-h1`, radii `--r-sm/md/lg`, motion `--ease`/`--dur`, and colour roles `--bg/--surface/--ink/--muted/--accent/--action` with an inverse set `--p-inv-*`. The app layer mostly uses it: 98 spacing-token uses against 34 hard-coded px values. Where it drifts, the screens look off.

### Token Coverage
| Category | Defined | Hard-coded in app.css |
|---|---|---|
| Colour | roles plus `--st-*` status colours | 16 hex values: status shades, map tints, `#e9e4d2`, category tints |
| Spacing | `--s-1…10` | 34 px paddings and gaps (12px 8px table cells, 6px 10px selects…) |
| Type | `--t-*` scale | 26 raw font sizes: 13/14/15/16/17/18px used beside `--t-label` (13) and `--t-small` (14) |
| Radius | `--r-sm/md/lg` | the People select uses a `--r-sm, 8px` fallback; most other radii use tokens |
| Motion | `--ease`, `--dur` (180ms), app `--ease` override | the view-transition duration (.45s) and toast timing are raw |

### Component Completeness
| Component | States | Variants | Notes | Score |
|---|---|---|---|---|
| Button | ✅ hover/active/disabled | primary, secondary, sm, arrow | the disabled style was missing in the app; now fixed | 8/10 |
| Field / input | ⚠️ no invalid styling beyond the message | text, select | no password toggle | 6/10 |
| Status chip | ✅ | 4 statuses | good | 9/10 |
| Panel / card | ⚠️ no empty state | stat, panel | empty panels collapse to a bare title | 5/10 |
| Account badge | ❌ | — | in live mode, a span posing as a radio | 2/10 |
| Wait / error screen | ❌ | — | bare text | 2/10 |

### Priority Actions
1. Add **empty-state**, **wait-screen** and **account-badge** patterns, built only from existing tokens.
2. Move the app's raw font sizes onto `--t-label`/`--t-small`/`--t-body`, and spacing onto `--s-*`, in the screens being rebuilt.
3. Name one section-title role (`.ad-panel__title`, 16px/600) and use it on every panel.
