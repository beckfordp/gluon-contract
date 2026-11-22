# SPDX-License-Identifier: MIT

"""catalog-service, functional (gluon all-Rust Stage A, catalog): what gshop's catalogue
screens (`frontends/gshop/src/services/catalogClient.ts`), the admin catalogue,
`seed-watches.sh`, us-01/us-28 and the readiness probe rely on — statuses, fields,
order, totals and the error reasons — not the bytes.

Expectations come from the reference: the capture `contracts/catalog-service/20261122`
(taken by its `capture.sh`) and the Scala `CatalogRoutes`/`CatalogStore`/
`CatalogListCache`. Never from the implementation under test.
"""

import json

import pytest
from catalog_support import (
    MISSING,
    ORIGIN,
    captured_json,
    entry_body,
    flush_cache,
    new_entry,
)
from support import JSON, answered, call, probe

from gluon_contract.harness import Harness

pytestmark = pytest.mark.service("catalog-service")
"""catalog-service's contract: deselected in a run for another service (RPN-3)."""

PROBE_TIMEOUT_S = 1.0
"""kubelet's default readiness timeout (the gluon chart sets none)."""

LIST_TTL_S = 60
"""`redis.list-ttl-seconds` (application.conf; capture redis-ttl.txt)."""

FIELDS = {"id", "name", "description", "priceCents", "sku", "createdAt", "updatedAt"}


def update_body(**fields: object) -> bytes:
    """A PATCH/PUT body, `fields` overriding a valid one."""
    body = {"name": "Classic Mug v2", "description": "350ml", "priceCents": 1499}
    return json.dumps(body | fields).encode()


def page(harness: Harness, query: str = "") -> tuple[list[dict[str, object]], int]:
    """`GET /catalogs<query>`: the entries and `X-Total-Count`."""
    response = answered(call(harness, "GET", f"/catalogs{query}"), 200, f"GET /catalogs{query}")
    return response.json(), int(str(response.header("X-Total-Count")))


@pytest.mark.behaviour("CATALOG-F1")
def test_creating_answers_the_entry_and_a_used_sku_is_a_new_one(harness: Harness) -> None:
    """201 with every field as sent and createdAt = updatedAt; the same sku again is a
    second entry.

    Source: capture http/create-201.txt, create-201-duplicate-sku.txt.
    """
    first = new_entry(harness, sku="SKU-MUG-001", priceCents=0, description="")
    assert set(first) == set(captured_json("create-201")) == FIELDS
    assert (first["sku"], first["priceCents"], first["description"]) == ("SKU-MUG-001", 0, "")
    assert first["createdAt"] == first["updatedAt"]
    second = new_entry(harness, sku="SKU-MUG-001")
    assert second["id"] != first["id"]


@pytest.mark.parametrize(
    ("fields", "reason"),
    [
        pytest.param({"name": "  "}, "name must not be blank", id="name-blank"),
        pytest.param({"priceCents": -1}, "priceCents must be at least 0, got -1", id="price"),
        pytest.param({"sku": " "}, "sku must not be blank", id="sku-blank"),
    ],
)
@pytest.mark.behaviour("CATALOG-F2")
def test_an_invalid_entry_is_refused_with_its_reason(
    harness: Harness, fields: dict[str, object], reason: str
) -> None:
    """400 with the JSON reason.

    Source: capture http/create-400-*.txt; Scala CatalogRules.
    """
    response = call(harness, "POST", "/catalogs", body=entry_body(**fields), headers=JSON)
    assert answered(response, 400, "POST /catalogs, invalid").json() == {"error": reason}


@pytest.mark.behaviour("CATALOG-F2")
def test_an_undecodable_body_is_400(harness: Harness) -> None:
    """Malformed JSON or a missing field is 400.

    Source: capture http/create-400-body-*.txt.
    """
    for body in (b'{"name":', b'{"name":"n","priceCents":1,"sku":"S"}'):
        response = call(harness, "POST", "/catalogs", body=body, headers=JSON)
        answered(response, 400, f"POST /catalogs {body!r}")


@pytest.mark.behaviour("CATALOG-F3")
def test_an_entry_reads_back_and_a_missing_one_is_404(harness: Harness) -> None:
    """GET answers the entry as created; an unknown id 404; a malformed one 400.

    Source: capture http/get-200.txt, get-404.txt, get-400-malformed-id.txt.
    """
    entry = new_entry(harness)
    read = answered(call(harness, "GET", f"/catalogs/{entry['id']}"), 200, "GET /catalogs/{id}")
    assert read.json() == entry
    missing = answered(call(harness, "GET", f"/catalogs/{MISSING}"), 404, "GET missing")
    assert missing.json() == captured_json("get-404") == {"error": "Catalog not found"}
    answered(call(harness, "GET", "/catalogs/not-a-uuid"), 400, "GET /catalogs/not-a-uuid")


@pytest.mark.parametrize("method", ["PATCH", "PUT"])
@pytest.mark.behaviour("CATALOG-F4")
def test_an_update_sets_the_details_and_keeps_the_sku(harness: Harness, method: str) -> None:
    """Both set name, description and priceCents; sku and createdAt stay, updatedAt
    moves; an invalid body is 400 before the lookup; a missing entry 404.

    Source: capture http/patch-200.txt, put-200.txt, patch-400-*.txt, patch-404.txt.
    """
    entry = new_entry(harness)
    path = f"/catalogs/{entry['id']}"
    response = call(harness, method, path, body=update_body(priceCents=1599), headers=JSON)
    updated = answered(response, 200, f"{method} /catalogs/{{id}}").json()
    assert (updated["name"], updated["description"], updated["priceCents"]) == (
        "Classic Mug v2",
        "350ml",
        1599,
    )
    assert (updated["sku"], updated["createdAt"]) == (entry["sku"], entry["createdAt"])
    assert updated["updatedAt"] > entry["updatedAt"]
    read = answered(call(harness, "GET", path), 200, "GET after update").json()
    assert read == updated
    invalid = call(harness, method, f"/catalogs/{MISSING}", body=update_body(name=""), headers=JSON)
    assert answered(invalid, 400, f"{method} invalid").json() == {"error": "name must not be blank"}
    missing = call(harness, method, f"/catalogs/{MISSING}", body=update_body(), headers=JSON)
    assert answered(missing, 404, f"{method} missing").json() == {"error": "Catalog not found"}


@pytest.mark.behaviour("CATALOG-F5")
def test_deleting_is_204_then_the_entry_is_gone(harness: Harness) -> None:
    """204; then GET and a second DELETE are 404.

    Source: capture http/delete-204.txt, delete-404.txt, get-404-deleted.txt.
    """
    path = f"/catalogs/{new_entry(harness)['id']}"
    answered(call(harness, "DELETE", path), 204, "DELETE /catalogs/{id}")
    answered(call(harness, "GET", path), 404, "GET deleted")
    answered(call(harness, "DELETE", path), 404, "DELETE again")


@pytest.mark.behaviour("CATALOG-F6")
def test_the_list_pages_newest_first_with_the_true_total(harness: Harness) -> None:
    """Newest first; limit/offset page it; X-Total-Count is the total whatever the page;
    past the end is [] with the total.

    Source: capture http/list-200.txt, list-200-page.txt, list-200-past-end.txt;
    CatalogStore `ORDER BY created_at DESC, id DESC`.
    """
    made = [new_entry(harness, name=f"Entry {n}") for n in range(3)]
    flush_cache(harness)
    first, total = page(harness)
    assert total >= 3
    assert [e["id"] for e in first[:3]] == [e["id"] for e in reversed(made)]
    assert len(first) == min(total, 20)
    second, same_total = page(harness, "?limit=1&offset=1")
    assert (second, same_total) == ([first[1]], total)
    past, past_total = page(harness, f"?limit=5&offset={total + 10}")
    assert (past, past_total) == ([], total)


@pytest.mark.parametrize(
    "query",
    ["?limit=0", "?limit=101", "?offset=-1"],
)
@pytest.mark.behaviour("CATALOG-F7")
def test_a_page_outside_the_limits_is_400(harness: Harness, query: str) -> None:
    """400 "Invalid pagination parameters".

    Source: capture http/list-400-*.txt; Scala Page (limit 1-100, offset ≥ 0).
    """
    response = answered(call(harness, "GET", f"/catalogs{query}"), 400, f"GET /catalogs{query}")
    assert response.json() == captured_json("list-400-limit-zero")


@pytest.mark.behaviour("CATALOG-F7")
def test_a_non_numeric_limit_is_400(harness: Harness) -> None:
    """Source: capture http/list-400-limit-text.txt."""
    answered(call(harness, "GET", "/catalogs?limit=lots"), 400, "GET /catalogs?limit=lots")


@pytest.mark.behaviour("CATALOG-F8")
def test_a_page_is_cached_until_its_entry_goes(harness: Harness) -> None:
    """The page is stored at catalog-list:<limit>:<offset> for 60 s as
    {"catalogs", "total"}; an entry made since isn't in the cached page; once the cache
    entry is gone, it is.

    Source: capture redis-keys.txt, redis-ttl.txt, redis-value.txt,
    http/list-200-cached-stale.txt, list-200-after-expiry.txt (TTL-only freshness).
    """
    assert harness.redis is not None
    new_entry(harness)
    flush_cache(harness)
    before, total = page(harness, "?limit=7&offset=0")
    key = "catalog-list:7:0"
    assert 0 < int(harness.redis.command("TTL", key)) <= LIST_TTL_S
    cached = json.loads(harness.redis.command("GET", key))
    assert (cached["catalogs"], cached["total"]) == (before, total)
    added = new_entry(harness, name="Made after the page was cached")
    stale, stale_total = page(harness, "?limit=7&offset=0")
    assert (stale, stale_total) == (before, total), "a cached page stands until it goes"
    harness.redis.command("DEL", key)
    fresh, fresh_total = page(harness, "?limit=7&offset=0")
    assert fresh[0]["id"] == added["id"]
    assert fresh_total == total + 1


@pytest.mark.behaviour("CATALOG-F8")
def test_a_page_the_scala_service_cached_is_served_as_cached(harness: Harness) -> None:
    """A switch keeps Redis: a page in the Scala format is answered as it is.

    Source: capture redis-value.txt (the Scala `CatalogListCacheEntry`).
    """
    assert harness.redis is not None
    scala = captured_json("list-200-page")
    harness.redis.command(
        "SET", "catalog-list:3:9", json.dumps({"catalogs": scala, "total": 99}), "EX", "60"
    )
    entries, total = page(harness, "?limit=3&offset=9")
    assert (entries, total) == (scala, 99)


@pytest.mark.behaviour("CATALOG-F9")
def test_readiness_follows_postgres_and_redis_down_falls_back(harness: Harness) -> None:
    """Redis down: still ready, the list answered from Postgres. Postgres down: not
    ready within the probe, a read 500; liveness stays.

    Source: Scala HealthRoutes ("Redis is not checked"), CatalogRoutes ("falls back to
    Postgres if Redis fails"; Scala's client hangs instead, all-Rust decision A10);
    capture http/health-ready-*-down.txt, get-500-postgres-down.txt.
    """
    assert harness.redis is not None
    entry = new_entry(harness)
    harness.redis.stop()
    try:
        ready = probe(harness, "/health/ready", PROBE_TIMEOUT_S)
        assert ready == 200, f"ready, Redis down: answered {ready}, expected 200"
        entries, _ = page(harness, "?limit=100")
        assert entry["id"] in {e["id"] for e in entries}
    finally:
        harness.redis.start_again()
    harness.postgres.stop()
    try:
        ready = probe(harness, "/health/ready", PROBE_TIMEOUT_S)
        assert ready != 200, f"ready, Postgres down: answered {ready}, expected 503 or nothing"
        answered(call(harness, "GET", "/health"), 200, "health, Postgres down")
        read = probe(harness, f"/catalogs/{MISSING}", 20.0)
        assert read == 500, f"GET, Postgres down: answered {read}, expected 500"
    finally:
        harness.postgres.start()


@pytest.mark.behaviour("CATALOG-F10")
def test_gshops_origin_may_call_it_from_the_browser(harness: Harness) -> None:
    """The preflight allows PATCH with Content-Type for any origin; a list answered to
    an origin exposes X-Total-Count.

    Source: capture http/cors-preflight.txt, cors-simple.txt; Scala Cors.
    """
    headers = ORIGIN | {
        "Access-Control-Request-Method": "PATCH",
        "Access-Control-Request-Headers": "Content-Type",
    }
    preflight = call(harness, "OPTIONS", "/catalogs", headers=headers)
    answered(preflight, 200, "OPTIONS /catalogs")
    assert str(preflight.header("Access-Control-Allow-Origin")) == "*"
    assert "PATCH" in str(preflight.header("Access-Control-Allow-Methods"))
    assert "content-type" in str(preflight.header("Access-Control-Allow-Headers")).lower()
    listed = answered(call(harness, "GET", "/catalogs", headers=ORIGIN), 200, "GET with Origin")
    assert str(listed.header("Access-Control-Allow-Origin")) == "*"
    assert "X-Total-Count" in str(listed.header("Access-Control-Expose-Headers"))
