"""Every route of every service, through the gateway where it has one.

Needs the running stack with 999_dev_seed_data applied; uses its own accounts, so it
does not eat into e2e_rate_limit.py's quota. CI runs it inside the issues-service image.
Env: GATEWAY_URL, SUPABASE_JWT_SECRET, DATABASE_URL, MEDIA_BASE (serves frontend/public/img).
"""

import asyncio
import os
import time
import uuid

import asyncpg
import httpx
import jwt

GATEWAY = os.environ.get("GATEWAY_URL", "http://gateway")
SECRET = os.environ["SUPABASE_JWT_SECRET"]
MEDIA = os.environ.get("MEDIA_BASE", "http://img:8000/issues")
INTERNAL = {"x-internal-token": os.environ.get("INTERNAL_SERVICE_TOKEN", "dev-only-internal-token-change-me")}
AUTHORITY, ADMIN = (f"10000000-0000-0000-0000-00000000000{n}" for n in (2, 3))
WARD = "00000000-0000-0000-0000-000000000001"
LAT, LNG = 23.8103, 90.4125  # centre of Demo Ward 1

failures: list[str] = []
passed = 0


def check(name: str, ok: bool, got="") -> None:
    global passed
    if ok:
        passed += 1
    else:
        failures.append(f"{name}: got {str(got)[:220]}")


async def main() -> None:
    db = await asyncpg.connect(os.environ["DATABASE_URL"])
    client = httpx.AsyncClient(timeout=60)

    async def person(role: str) -> str:
        uid = str(uuid.uuid4())
        await db.execute("insert into auth.users (id, email) values ($1, $2)", uid, f"{uid}@test.invalid")
        await db.execute("insert into profiles (id, full_name, role) values ($1, 'Test', $2)", uid, role)
        return uid

    async def call(method, path, who=None, base=GATEWAY, headers=None, **kw):
        h = dict(headers or {})
        if who:
            h["Authorization"] = "Bearer " + jwt.encode({"sub": who, "exp": int(time.time()) + 600}, SECRET, algorithm="HS256")
        r = await client.request(method, base + path, headers=h, **kw)
        try:
            return r.status_code, r.json()
        except ValueError:
            return r.status_code, r.text

    async def expect(name, code, *args, **kw):
        got, body = await call(*args, **kw)
        check(name, got == code, f"{got} {body}")
        return body

    ann, bob, shop = await person("citizen"), await person("citizen"), await person("business")

    # ── issues-service: reference data and identity ──
    cats = {c["slug"]: c for c in await expect("categories", 200, "GET", "/categories")}
    check("nine categories", len(cats) == 9, len(cats))
    await expect("jurisdictions", 200, "GET", "/jurisdictions?all=true")
    await expect("jurisdictions by parent", 200, "GET", "/jurisdictions?parent_id=00000000-0000-0000-0000-000000000002")
    for who, role in ((ann, "citizen"), (AUTHORITY, "authority"), (ADMIN, "admin"), (shop, "business")):
        check(f"/me {role}", (await expect("/me", 200, "GET", "/me", who))["role"] == role)
    await expect("no token", 401, "GET", "/me")
    await expect("junk token", 401, "GET", "/me", headers={"Authorization": "Bearer junk"})
    await expect("public map", 200, "GET", "/issues/public")
    await expect("upload needs sign-in", 401, "POST", "/media/upload", files={"file": b"x"})
    await expect("empty upload", 422, "POST", "/media/upload", ann, files={"file": ("a.jpg", b"")})

    def report(photo="pothole.jpg", lat=LAT, lng=LNG, slug="pothole", **over):
        data = {
            "pothole": {"road_type": "Alley", "estimated_size": "Small (under 1 ft)", "traffic_impact": "No impact"},
            "garbage": {"waste_type": "Household waste", "accumulation_duration": "Just noticed", "is_recurring": False},
        }[slug]
        return {"category_id": cats[slug]["id"], "structured_data": {**data, "title": "Test"}, "latitude": lat, "longitude": lng,
                "media_url": f"{MEDIA}/{photo}", **over}

    # ── submitting ──
    # spots are random so a rerun on the same database never meets an earlier run's cases
    here = LAT + (uuid.uuid4().int % 1000) / 50000, LNG + (uuid.uuid4().int % 1000) / 50000
    first = await expect("submit", 201, "POST", "/issues", ann, json=report(lat=here[0], lng=here[1]))
    check("first report is not a duplicate", first["status"] in ("verified", "pending_review"), first["status"])
    check("routed to a ward", first["jurisdiction_id"] == WARD, first["jurisdiction_id"])
    far = await expect("submit far away", 201, "POST", "/issues", ann, json=report("flood.jpg", here[0] - 0.01, here[1]))
    check("another place, another photo: not a duplicate", far["status"] != "duplicate", far["status"])
    far2 = await expect("submit same photo far away", 201, "POST", "/issues", bob, json=report(lat=here[0] - 0.02, lng=here[1]))
    check("same photo 2 km away: not a duplicate", far2["status"] != "duplicate", far2["status"])
    dup = await expect("submit same spot", 201, "POST", "/issues", bob, json=report(lat=here[0], lng=here[1]))
    check("same photo, same spot joins the first case", dup.get("duplicate_of_issue_id") == first["id"], dup)
    seen = await expect("list", 200, "GET", "/issues?limit=500", ADMIN)
    check("the case counts both reports", next(i for i in seen if i["id"] == first["id"]).get("report_count") == 2)
    for name, photo in (("photo host down", "nope.jpg"), ("not an image", "CREDITS.txt")):
        r = await expect(name, 201, "POST", "/issues", bob, json=report(photo, here[0] + 0.01, here[1]))
        check(f"{name}: a person checks it", isinstance(r, dict) and r["status"] == "pending_review", r)
        check(f"{name}: in the review queue", isinstance(r, dict) and await db.fetchval("select count(*) from issue_review_queue where issue_id = $1", r["id"]) == 1)
    await expect("missing form answers", 422, "POST", "/issues", ann, json=report(structured_data={}))
    await expect("unknown category", 404, "POST", "/issues", ann, json=report(category_id=str(uuid.uuid4())))
    await expect("latitude off the globe", 422, "POST", "/issues", ann, json=report(lat=91))
    await expect("title too long", 422, "POST", "/issues", ann, json=report(structured_data={"title": "x" * 300}))
    await expect("photo link is not http", 422, "POST", "/issues", ann, json=report(media_url="javascript:alert(1)"))
    await expect("office cannot report", 403, "POST", "/issues", AUTHORITY, json=report())

    # ── reading ──
    await expect("bad status filter", 422, "GET", "/issues?status=nope", ADMIN)
    check("limit", len(await expect("page", 200, "GET", "/issues?limit=1", ADMIN)) == 1)
    await expect("unknown issue", 404, "GET", f"/issues/{uuid.uuid4()}", ann)
    hidden = await db.fetchval("select id::text from issues where status = 'pending_review' and reporter_id = $1 limit 1", bob)
    await expect("own unverified report", 200, "GET", f"/issues/{hidden}", bob)
    await expect("someone else's unverified report", 404, "GET", f"/issues/{hidden}", ann)
    await expect("its history either", 404, "GET", f"/issues/{hidden}/history", ann)

    # ── review queue ──
    queue = await expect("review queue", 200, "GET", "/review-queue?status=pending", AUTHORITY)
    await expect("review queue is staff only", 403, "GET", "/review-queue", ann)
    await expect("bad review filter", 422, "GET", "/review-queue?status=nope", ADMIN)
    todo = [q for q in queue if await db.fetchval("select reporter_id::text from issues where id = $1", q["issue_id"]) == bob]
    rejected = await expect("reject with a reason", 200, "PATCH", f"/review-queue/{todo[0]['id']}", AUTHORITY,
                            json={"decision": "reject", "note": "Already fixed last week."})
    check("rejected", rejected["status"] == "rejected", rejected)
    history = await expect("history", 200, "GET", f"/issues/{todo[0]['issue_id']}/history", bob)
    check("the reporter reads the reason", isinstance(history, list) and history[-1]["note"] == "Already fixed last week.", history)
    await expect("already reviewed", 409, "PATCH", f"/review-queue/{todo[0]['id']}", AUTHORITY, json={"decision": "approve"})
    await expect("recategorise to nothing", 404, "PATCH", f"/review-queue/{todo[1]['id']}", AUTHORITY,
                 json={"decision": "recategorize", "category_id": str(uuid.uuid4())})
    await expect("recategorise", 200, "PATCH", f"/review-queue/{todo[1]['id']}", AUTHORITY,
                 json={"decision": "recategorize", "category_id": cats["garbage"]["id"]})

    # ── lifecycle ──
    # a garbage case (marketplace eligible), verified whichever way the gate sent it
    case = await expect("submit garbage", 201, "POST", "/issues", ann, json=report("drain.jpg", here[0], here[1] - 0.012, "garbage"))
    if case["status"] == "pending_review":
        q = await db.fetchval("select id::text from issue_review_queue where issue_id = $1", case["id"])
        await expect("approve", 200, "PATCH", f"/review-queue/{q}", AUTHORITY, json={"decision": "approve"})
    cid = case["id"]
    status = lambda s, who=AUTHORITY: ("PATCH", f"/issues/{cid}/status", who)
    await expect("citizen cannot move it", 403, *status("assigned", ann), json={"status": "assigned"})
    await expect("cannot skip steps", 409, *status("resolved"), json={"status": "resolved"})
    await db.execute("update issues set jurisdiction_id = '00000000-0000-0000-0000-000000000002' where id = $1", cid)
    await expect("another ward's case", 403, *status("assigned"), json={"status": "assigned"})
    await db.execute("update issues set jurisdiction_id = $2 where id = $1", cid, WARD)
    for s in ("assigned", "in_progress", "resolved"):
        await expect(s, 200, *status(s), json={"status": s, "note": f"note {s}"})
    await expect("dispute by a stranger", 403, "POST", f"/issues/{cid}/disputes", bob, json={"reason": "no"})
    await expect("dispute", 201, "POST", f"/issues/{cid}/disputes", ann, json={"reason": "Still there"})
    for s in ("in_progress", "resolved"):
        await expect(f"again {s}", 200, *status(s), json={"status": s})
    both = await asyncio.gather(*(call(*status("reopened"), json={"status": "reopened"}) for _ in range(6)))
    check("six clicks at once: one wins", sorted(c for c, _ in both) == [200] + [409] * 5, [c for c, _ in both])
    await expect("follow-up", 201, "POST", f"/issues/{cid}/follow-ups", ann, json={"note": "More"})
    await expect("follow-up by a stranger", 403, "POST", f"/issues/{cid}/follow-ups", bob, json={"note": "More"})
    await expect("vote", 204, "POST", f"/issues/{cid}/votes", bob, json={"vote_type": "up"})
    await expect("vote twice", 409, "POST", f"/issues/{cid}/votes", bob, json={"vote_type": "up"})
    await expect("vote for your own", 403, "POST", f"/issues/{cid}/votes", ann, json={"vote_type": "up"})
    await expect("vote sideways", 422, "POST", f"/issues/{cid}/votes", bob, json={"vote_type": "side"})

    # ── people ──
    await expect("people", 200, "GET", "/users", ADMIN)
    await expect("people is admin only", 403, "GET", "/users", AUTHORITY)
    await expect("office needs a ward", 400, "PATCH", f"/users/{bob}/role", ADMIN, json={"role": "authority"})
    await expect("ward must exist", 400, "PATCH", f"/users/{bob}/role", ADMIN, json={"role": "authority", "jurisdiction_id": str(uuid.uuid4())})
    await expect("own role", 400, "PATCH", f"/users/{ADMIN}/role", ADMIN, json={"role": "citizen"})
    await expect("promote", 200, "PATCH", f"/users/{bob}/role", ADMIN, json={"role": "authority", "jurisdiction_id": WARD})
    await expect("demote", 200, "PATCH", f"/users/{bob}/role", ADMIN, json={"role": "citizen"})

    # ── rewards-service ──
    rewards = "http://rewards-service:8000"
    ledger = [e["action_code"] for e in await expect("ledger", 200, "GET", "/rewards/ledger", ann)]
    check("first report in a category pays once each", ledger.count("first_report_in_category") == len({"pothole", "garbage"} if first["status"] == "verified" or far["status"] == "verified" else {"garbage"}), ledger)
    check("resolved twice, paid once", ledger.count("report_resolved") == 1, ledger)
    check("balance", (await expect("balance", 200, "GET", "/rewards/balance", ann))["points_balance"] > 0)
    await expect("negative limit", 422, "GET", "/rewards/ledger?limit=-1", ann)
    await expect("catalog", 200, "GET", "/reward-catalog")
    prize, old_prize, dear = [str(uuid.uuid4()) for _ in range(3)]
    await db.executemany("insert into reward_catalog (id, title, points_cost, stock_remaining, valid_until) values ($1, 'Prize', $2, 1, now() + $3 * interval '1 day')",
                         [(prize, 1, 5), (old_prize, 1, -5), (dear, 10**6, 5)])
    listed = {c["id"] for c in await expect("catalog lists", 200, "GET", "/reward-catalog")}
    check("expired prizes are not offered", prize in listed and old_prize not in listed)
    await expect("redeem", 200, "POST", f"/reward-catalog/{prize}/redeem", ann)
    await expect("out of stock", 409, "POST", f"/reward-catalog/{prize}/redeem", ann)
    await expect("expired prize", 404, "POST", f"/reward-catalog/{old_prize}/redeem", ann)
    await expect("too dear", 409, "POST", f"/reward-catalog/{dear}/redeem", ann)
    for job in ("recompute-leaderboards", "expire-redemptions"):
        await expect(f"{job} is internal", 403, "POST", f"/internal/jobs/{job}", base=rewards)
        check(job, (await call("POST", f"/internal/jobs/{job}", base=rewards, headers=INTERNAL))[0] in (200, 204))
    await db.execute("insert into leaderboard_snapshots (jurisdiction_id, period_type, period_start, subject_type, subject_id, rank, score) values ($1, 'weekly', '2020-01-06', 'citizen', $2, 1, 999) on conflict do nothing", WARD, ann)
    board = await expect("leaderboard", 200, "GET", f"/leaderboards?jurisdiction_id={WARD}&period_type=weekly&subject_type=citizen")
    check("only this week's board", bool(board) and all(b["score"] != 999 for b in board), board[:2])
    await expect("bad period", 422, "GET", "/leaderboards?period_type=nope")

    # ── notification-service ──
    notes = await expect("notifications", 200, "GET", "/notifications", ann)
    check("the reporter was told", any(n["template_code"] == "issue_resolved" for n in notes), [n["template_code"] for n in notes])
    await expect("mark read", 200, "PATCH", f"/notifications/{notes[0]['id']}/read", ann)
    await expect("someone else's", 404, "PATCH", f"/notifications/{notes[0]['id']}/read", bob)
    await expect("cannot send from outside", 403, "POST", "/notifications", ann, json={"user_id": ann, "template_code": "issue_verified"})
    await expect("set preference", 200, "PATCH", "/notification-preferences", ann, json={"channel": "push", "category": "rewards", "enabled": False})
    await expect("unknown channel", 422, "PATCH", "/notification-preferences", ann, json={"channel": "pigeon", "category": "rewards", "enabled": True})
    check("preferences", len(await expect("preferences", 200, "GET", "/notification-preferences", ann)) == 1)

    # ── business-service ──
    biz = "http://business-service:8000"
    await expect("bid before registering", 403, "POST", "/ad-campaigns", shop, json={"title": "x", "budget_per_day": 5})
    firm = (await expect("register", 201, "POST", "/businesses", shop, json={"name": "Test Paints", "jurisdiction_id": WARD}))["id"]
    await expect("register in no ward", 422, "POST", "/businesses", shop, json={"name": "x", "jurisdiction_id": str(uuid.uuid4())})
    await expect("document", 201, "POST", f"/businesses/{firm}/documents", shop, json={"document_type": "licence", "file_url": "https://x.example/a.pdf"})
    await expect("document by a stranger", 403, "POST", f"/businesses/{firm}/documents", bob, json={"document_type": "a", "file_url": "https://x.example"})
    pledge = {"issue_id": cid, "amount": 100}
    await expect("sponsor unverified", 403, "POST", "/sponsorships", shop, json=pledge)
    for _ in range(2):  # verifying twice must not mint two badges
        await expect("verify", 200, "PATCH", f"/businesses/{firm}/verification", ADMIN, json={"verification_status": "verified"})
    await expect("verify is admin only", 403, "PATCH", f"/businesses/{firm}/verification", shop, json={"verification_status": "verified"})
    check("one verified badge", (await expect("profile", 200, "GET", f"/businesses/{firm}"))["active_merits"].count("verified") == 1)
    await expect("negative money", 422, "POST", "/sponsorships", shop, json={**pledge, "amount": -5})
    await expect("absurd money", 422, "POST", "/sponsorships", shop, json={**pledge, "amount": 1e12})
    sp = (await expect("sponsor", 201, "POST", "/sponsorships", shop, json=pledge)).get("id")
    await expect("escrow", 200, "POST", f"/sponsorships/{sp}/escrow", shop)
    await expect("escrow twice", 409, "POST", f"/sponsorships/{sp}/escrow", shop)
    await expect("verify work", 200, "POST", f"/sponsorships/{sp}/verify", AUTHORITY, json={"proof_media_url": "https://x.example/p.jpg"})
    await expect("release", 200, "POST", f"/sponsorships/{sp}/release", ADMIN, json={"disbursement_reference": "T1"})
    sp2 = (await expect("sponsor again", 201, "POST", "/sponsorships", shop, json=pledge)).get("id")
    await expect("escrow again", 200, "POST", f"/sponsorships/{sp2}/escrow", shop)
    await expect("dispute it", 200, "POST", f"/sponsorships/{sp2}/dispute", ann)
    await expect("refund", 200, "POST", f"/sponsorships/{sp2}/refund", ADMIN)

    leads = await expect("leads", 200, "GET", "/marketplace/leads?status=open", shop)
    await expect("bad lead filter", 422, "GET", "/marketplace/leads?status=nope", shop)
    lead = next((l["id"] for l in leads if l["issue_id"] == cid), None)
    check("the garbage case became a lead", lead is not None)
    offer = {"proposed_amount": 500, "eta_days": 2}
    await expect("negative bid", 422, "POST", f"/marketplace/leads/{lead}/bids", shop, json={**offer, "proposed_amount": -1})
    await db.execute("update marketplace_leads set bidding_closes_at = now() - interval '1 minute' where id = $1", lead)
    await expect("bid after closing time", 409, "POST", f"/marketplace/leads/{lead}/bids", shop, json=offer)
    await db.execute("update marketplace_leads set bidding_closes_at = now() + interval '1 day' where id = $1", lead)
    bid = (await expect("bid", 201, "POST", f"/marketplace/leads/{lead}/bids", shop, json=offer)).get("id")
    await expect("pick a bid", 200, "PATCH", f"/marketplace/leads/{lead}/select-bid", AUTHORITY, json={"bid_id": bid})
    await expect("job done", 200, "POST", f"/marketplace/leads/{lead}/complete", shop)
    fee = await db.fetchval("select id::text from marketplace_commissions where lead_id = $1", lead)
    await expect("pay commission", 200, "POST", f"/marketplace/commissions/{fee}/pay", shop)
    await expect("pay it twice", 409, "POST", f"/marketplace/commissions/{fee}/pay", shop)

    review = {"rating": 5, "related_sponsorship_id": sp}
    other = (await expect("another firm", 201, "POST", "/businesses", await person("business"), json={"name": "Rival"}))["id"]
    await expect("review the wrong firm", 403, "POST", f"/businesses/{other}/reviews", ann, json=review)
    await expect("review", 201, "POST", f"/businesses/{firm}/reviews", ann, json=review)
    await expect("review twice", 409, "POST", f"/businesses/{firm}/reviews", ann, json=review)
    await expect("review by a stranger", 403, "POST", f"/businesses/{firm}/reviews", bob, json=review)
    await expect("review the job", 201, "POST", f"/businesses/{firm}/reviews", ann, json={"rating": 4, "related_lead_id": lead})

    ad = {"title": "Paint", "budget_per_day": 10, "target_jurisdiction_id": WARD}
    await expect("ads need a paid tier", 403, "POST", "/ad-campaigns", shop, json=ad)
    await db.execute("update businesses set tier = 'enterprise' where id = $1", firm)
    camp = (await expect("campaign", 201, "POST", "/ad-campaigns", shop, json=ad)).get("id")
    await expect("start campaign", 200, "PATCH", f"/ad-campaigns/{camp}", shop, json={"status": "active"})
    check("ad is served", camp in [c["id"] for c in await expect("active ads", 200, "GET", f"/ad-campaigns/active?jurisdiction_id={WARD}")])
    await expect("impression", 204, "POST", f"/ad-campaigns/{camp}/impressions", json={"clicked": True})
    for job in ("recompute-merits", "recompute-merits", "close-expired-bidding", "check-sponsorship-timeouts"):
        await expect(job, 200, "POST", f"/internal/jobs/{job}", base=biz, headers=INTERNAL)
    check("a badge is held once", await db.fetchval("select max(n) from (select count(*) n from business_merits where business_id = $1 group by merit_type) t", firm) == 1)

    # ── analytics-service ──
    await expect("kpis", 200, "GET", "/analytics/kpis", ADMIN)
    await expect("kpis are staff only", 403, "GET", "/analytics/kpis", ann)
    impact = await expect("impact", 200, "GET", f"/analytics/business-impact?jurisdiction_id={WARD}")
    row = next(r for r in impact if r["business_id"] == firm)
    # one release of 100, seen past two reviews and several badges
    check("released money is not multiplied", float(row["total_sponsorship_released"]) == 100, row["total_sponsorship_released"])
    growth = await expect("growth", 200, "GET", f"/analytics/city-growth?jurisdiction_id={WARD}&days=1", ADMIN)
    made = await db.fetchval("select count(*) from issues where jurisdiction_id = $1 and created_at::date = current_date", WARD)
    check("each issue counted once a day", growth[0]["issues_created"] == made, (growth, made))
    await expect("growth for an enterprise firm", 200, "GET", "/analytics/city-growth", shop)
    await expect("growth is not for citizens", 403, "GET", "/analytics/city-growth", ann)

    await expect("ai-engine is not public", 404, "POST", "/analyze", json={})
    await expect("ai-engine needs the token", 403, "POST", "/analyze", base="http://ai-engine-service:8000",
                 json={"media_url": "http://x", "latitude": 1, "longitude": 1, "claimed_category_id": str(uuid.uuid4())})


try:
    asyncio.run(main())
finally:  # also after a crash: what failed before it usually explains it
    print(f"{passed} checks passed, {len(failures)} failed")
    for f in failures:
        print("FAIL", f)
assert not failures
