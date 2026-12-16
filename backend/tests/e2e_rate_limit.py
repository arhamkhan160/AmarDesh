"""End-to-end check of the issue-submit rate limit (20/day, §13) through the gateway.

Needs the running stack with 999_dev_seed_data applied (demo citizen). CI runs it
inside the issues-service image, which already has PyJWT:
    python e2e_rate_limit.py
Env: GATEWAY_URL, SUPABASE_JWT_SECRET (same as the services'), MEDIA_URL (any image).
"""

import json
import os
import time
import urllib.error
import urllib.request

import jwt

GATEWAY = os.environ.get("GATEWAY_URL", "http://gateway")
SECRET = os.environ["SUPABASE_JWT_SECRET"]
MEDIA_URL = os.environ["MEDIA_URL"]
CITIZEN = "10000000-0000-0000-0000-000000000001"  # 999_dev_seed_data.sql
LIMIT = 20  # REPORTS_PER_DAY in issues-service


def post(token: str, body: bytes):
    req = urllib.request.Request(
        f"{GATEWAY}/issues", body,
        {"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


token = jwt.encode({"sub": CITIZEN, "exp": int(time.time()) + 600}, SECRET, algorithm="HS256")
categories = json.load(urllib.request.urlopen(f"{GATEWAY}/categories"))
body = json.dumps({
    "category_id": next(c["id"] for c in categories if c["slug"] == "pothole"),
    "latitude": 23.8103,
    "longitude": 90.4125,
    "structured_data": {"road_type": "Main road", "estimated_size": "Small (under 1 ft)", "traffic_impact": "No impact"},
    "media_url": MEDIA_URL,
}).encode()

results = [post(token, body) for _ in range(LIMIT + 1)]
codes = [code for code, _ in results]
print("statuses:", codes)
bad = next((i for i, c in enumerate(codes[:LIMIT]) if c != 201), None)
assert bad is None, f"expected {LIMIT} x 201; call {bad + 1} got {codes[bad]}: {results[bad][1][:300]}"
assert codes[LIMIT] == 429, f"expected 429 on call {LIMIT + 1}, got {codes[LIMIT]}: {results[LIMIT][1][:300]}"
assert post("not-a-token", body)[0] == 401, "bad token was not rejected"
print("rate limit e2e OK")
