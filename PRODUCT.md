# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
- **Citizens of Dhaka** who see something broken on their street (a pothole, rubbish, a dark streetlight, a flooded lane) and want it on record and fixed. Mostly on a phone, outdoors, often in a hurry, often in bright light or rain.
- **Ward office staff** (Dhaka North and Dhaka South city corporations) who work a queue of reports for their ward, worst first, and post status updates.
- **Admins** who manage people and roles.
- **Anyone, signed in or not**, who looks at the public map to see what is broken where.

## Product Purpose
AmarDesh turns a photo and a map pin into a public case the ward office has to answer. Success: a report reaches the right ward office, the office moves it through its statuses, and the reporter and the public can see every move.

## Positioning
Reports are public by default and tied to a ward office. Duplicate reports of the same spot merge into one case, so ten reports make one stronger case rather than ten ignored ones. The public map needs no account.

## Operating Context
- Filing: photo, category, pin on the map, short description. Mock mode for tests; live mode on GitHub Pages with a Render gateway and Supabase.
- Statuses (live): pending, verified, assigned, in progress, reopened, resolved, rejected.
- Live categories: pothole, garbage, streetlight, water leak, drainage/waterlogging, graffiti, illegal parking, traffic signal, other.
- Severity score orders the ward office queue.
- Dhaka has 129 wards: 54 in Dhaka North, 75 in Dhaka South.

## Capabilities and Constraints
- React 19 + Vite app (`frontend/src/app`) and a static landing page (`frontend/index.html`).
- Routes: issues, map, report, your reports, ward office queue, overview, people (admin), sign in, public map.
- Playwright e2e and unit tests cover routes, roles and workflows; copy changes must update the tests.

## Brand Commitments
- The AmarDesh logo (`frontend/public/img/logo.webp`, `logo-mark.png`) stays.
- Colours: Bangladesh flag green and red stay as brand colours, with yellow added to the scheme (user decision, 2026-12-17).
- Bilingual: key headings and actions in Bangla and English together (user decision, 2026-12-17).
- Copy must read as written by a person: plain, specific, impactful; no slogans or generated-sounding lines (user decision, 2026-12-17).

## Evidence on Hand
- Seven real issues in the live database with Wikimedia Commons photographs (Buriganga and Botanical Garden rubbish, FR Tower and Bangabazar fires, Sylhet and Baridhara DOHS floods, a fallen tree in Rajshahi), credited in their descriptions.
- Mock issue photos in `frontend/public/img/issues/`.
- No testimonials, user counts, response-time figures or press. Do not invent any.

## Product Principles
1. The public record is the product: every report and every status change is visible.
2. Filing takes under a minute on a phone, one hand, outdoors.
3. The ward office sees the worst first.
4. Say what happened and what happens next; never promise a fix time.

## Accessibility & Inclusion
Bangla and English readers; low-end Android phones on slow connections; bright outdoor light; WCAG AA contrast.
