"""Boundary-value tests for the DB schema in app/db/models/models.py.

Needs a throwaway Postgres: set TEST_DATABASE_URL (postgresql+asyncpg://...). Tables are
created and dropped per test, so never point it at a real database.
"""
import asyncio
import os
import uuid

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.db.database import Base
from app.db.models.models import Issue, IssueCategory, IssueStatus, User, UserAddress, UserLocation, UserRole, AddressType

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL not set")


def run(fn):
    """Fresh schema per test; fn(session) runs inside it."""
    async def go():
        engine = create_async_engine(URL, poolclass=NullPool)
        async with engine.begin() as c:
            await c.run_sync(Base.metadata.drop_all)
            await c.run_sync(Base.metadata.create_all)
        try:
            async with AsyncSession(engine, expire_on_commit=False) as s:
                return await fn(s)
        finally:
            async with engine.begin() as c:
                await c.run_sync(Base.metadata.drop_all)
            await engine.dispose()
    return asyncio.run(go())


def user(**kw):
    d = dict(email=f"{uuid.uuid4().hex[:8]}@x.bd", hashed_password="h", full_name="Rahim")
    d.update(kw)
    return User(**d)


def issue(reporter, **kw):
    d = dict(title="Pothole", description="Deep", category=IssueCategory.pothole, status=IssueStatus.pending,
             latitude=23.8, longitude=90.4, image_path="/img/x.jpg", reporter=reporter)
    d.update(kw)
    return Issue(**d)


async def accepts(s, *objs):
    s.add_all(objs)
    await s.commit()
    return True


async def rejects(s, *objs):
    s.add_all(objs)
    try:
        await s.commit()
    except (DBAPIError, IntegrityError):
        await s.rollback()
        return True
    return False


# --- string length boundaries: max accepted, max+1 rejected ---

LIMITS = [
    ("users.email", 255, lambda n: user(email="a" * (n - 5) + "@x.bd")),
    ("users.full_name", 255, lambda n: user(full_name="a" * n)),
    ("issues.title", 255, lambda n: issue(user(), title="a" * n)),
    ("user_addresses.address_line", 500, lambda n: UserAddress(user=user(), address_type=AddressType.permanent, address_line="a" * n, city="Dhaka", country="BD")),
    ("user_addresses.city", 100, lambda n: UserAddress(user=user(), address_type=AddressType.permanent, address_line="x", city="a" * n, country="BD")),
    ("user_addresses.state", 100, lambda n: UserAddress(user=user(), address_type=AddressType.permanent, address_line="x", city="D", state="a" * n, country="BD")),
    ("user_addresses.country", 100, lambda n: UserAddress(user=user(), address_type=AddressType.permanent, address_line="x", city="D", country="a" * n)),
    ("user_addresses.postal_code", 20, lambda n: UserAddress(user=user(), address_type=AddressType.permanent, address_line="x", city="D", country="BD", postal_code="1" * n)),
]


@pytest.mark.parametrize("name,limit,make", LIMITS, ids=[l[0] for l in LIMITS])
def test_length_at_max_accepted(name, limit, make):
    assert run(lambda s: accepts(s, make(limit)))


@pytest.mark.parametrize("name,limit,make", LIMITS, ids=[l[0] for l in LIMITS])
def test_length_over_max_rejected(name, limit, make):
    assert run(lambda s: rejects(s, make(limit + 1)))


def test_issue_description_is_unbounded_text():
    assert run(lambda s: accepts(s, issue(user(), description="a" * 100_000)))


# --- required fields ---

@pytest.mark.parametrize("field", ["email", "hashed_password", "full_name"])
def test_user_required_field(field):
    assert run(lambda s: rejects(s, user(**{field: None})))


@pytest.mark.parametrize("field", ["title", "description", "category", "status", "latitude", "longitude", "image_path"])
def test_issue_required_field(field):
    assert run(lambda s: rejects(s, issue(user(), **{field: None})))


def test_issue_requires_reporter():
    assert run(lambda s: rejects(s, issue(None)))


# --- uniqueness, defaults, enums ---

def test_duplicate_email_rejected():
    assert run(lambda s: rejects(s, user(email="same@x.bd"), user(email="same@x.bd")))


def test_user_defaults():
    async def go(s):
        u = user()
        await accepts(s, u)
        await s.refresh(u)
        return u.role, u.trust_score, u.is_active, u.created_at is not None
    assert run(go) == (UserRole.citizen, 50.0, True, True)


@pytest.mark.parametrize("table,col,enum_type", [
    ("users", "role", "user_role_enum"),
    ("issues", "category", "issue_category_enum"),
    ("issues", "status", "issue_status_enum"),
    ("user_addresses", "address_type", "address_type_enum"),
])
def test_enum_rejects_unknown_value(table, col, enum_type):
    async def go(s):
        try:
            await s.execute(text(f"SELECT 'superuser'::{enum_type}"))
        except DBAPIError:
            return True
        return False
    assert run(go)


def test_enum_values_match_db():
    async def go(s):
        rows = (await s.execute(text("SELECT t.typname, e.enumlabel FROM pg_enum e JOIN pg_type t ON t.oid = e.enumtypid"))).all()
        got = {}
        for t, label in rows:
            got.setdefault(t, set()).add(label)
        return got
    got = run(go)
    assert got["issue_category_enum"] == {c.name for c in IssueCategory}
    assert got["issue_status_enum"] == {c.name for c in IssueStatus}
    assert got["user_role_enum"] == {c.name for c in UserRole}


# --- relations and cascades ---

def test_one_location_per_user():
    async def go(s):
        u = user()
        await accepts(s, u)
        return await rejects(s, UserLocation(user_id=u.id, latitude=1, longitude=1), UserLocation(user_id=u.id, latitude=2, longitude=2))
    assert run(go)


def test_deleting_user_deletes_their_issues():
    async def go(s):
        u = user()
        await accepts(s, issue(u), issue(u))
        await s.delete(u)
        await s.commit()
        return (await s.execute(select(Issue))).all()
    assert run(go) == []


def test_deleting_original_issue_nulls_duplicate_link():
    async def go(s):
        u = user()
        orig = issue(u)
        await accepts(s, orig)
        dup = issue(u, is_duplicate=True, duplicate_of_id=orig.id)
        await accepts(s, dup)
        await s.execute(text("DELETE FROM issues WHERE id = :i"), {"i": orig.id})
        await s.commit()
        await s.refresh(dup)
        return dup.duplicate_of_id
    assert run(go) is None


# --- numeric and blank-text boundaries (CHECK constraints) ---

def location(lat, lng):
    return UserLocation(user=user(), latitude=lat, longitude=lng)


def address(lat, lng):
    return UserAddress(user=user(), address_type=AddressType.office, address_line="x", city="D", country="BD", latitude=lat, longitude=lng)


COORD_TABLES = [
    ("issues", lambda lat, lng: issue(user(), latitude=lat, longitude=lng)),
    ("user_location", location),
    ("user_addresses", address),
]


@pytest.mark.parametrize("table,make", COORD_TABLES, ids=[t[0] for t in COORD_TABLES])
@pytest.mark.parametrize("lat,lng", [(90, 180), (-90, -180), (0, 0)])
def test_coordinates_at_bounds_accepted(table, make, lat, lng):
    assert run(lambda s: accepts(s, make(lat, lng)))


@pytest.mark.parametrize("table,make", COORD_TABLES, ids=[t[0] for t in COORD_TABLES])
@pytest.mark.parametrize("lat,lng", [(90.0001, 0), (-90.0001, 0), (0, 180.0001), (0, -180.0001)])
def test_coordinates_out_of_range_rejected(table, make, lat, lng):
    assert run(lambda s: rejects(s, make(lat, lng)))


def test_address_without_coordinates_accepted():
    assert run(lambda s: accepts(s, address(None, None)))


@pytest.mark.parametrize("score", [0, 10])
def test_severity_at_bounds_accepted(score):
    assert run(lambda s: accepts(s, issue(user(), severity_score=score)))


@pytest.mark.parametrize("score", [-0.1, 10.1])
def test_severity_out_of_range_rejected(score):
    assert run(lambda s: rejects(s, issue(user(), severity_score=score)))


@pytest.mark.parametrize("score", [0, 100])
def test_trust_score_at_bounds_accepted(score):
    assert run(lambda s: accepts(s, user(trust_score=score)))


@pytest.mark.parametrize("score", [-0.1, 100.1])
def test_trust_score_out_of_range_rejected(score):
    assert run(lambda s: rejects(s, user(trust_score=score)))


BLANK = [
    ("email", lambda v: user(email=v)),
    ("full_name", lambda v: user(full_name=v)),
    ("title", lambda v: issue(user(), title=v)),
]


@pytest.mark.parametrize("field,make", BLANK, ids=[b[0] for b in BLANK])
@pytest.mark.parametrize("value", ["", "   "])
def test_blank_text_rejected(field, make, value):
    assert run(lambda s: rejects(s, make(value)))


@pytest.mark.parametrize("field,make", BLANK, ids=[b[0] for b in BLANK])
def test_one_char_text_accepted(field, make):
    assert run(lambda s: accepts(s, make("a")))
