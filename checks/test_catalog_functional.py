# SPDX-License-Identifier: MIT

"""catalog-service, functional (gluon all-Rust Stage A, catalog; ADM-12..18 catch-up):
what gshop's catalogue screens (`frontends/gshop/src/services/catalogClient.ts`), the
admin catalogue, `seed-watches.sh`, us-01/us-28 and the readiness probe rely on —
statuses, fields, order, totals and the error reasons — not the bytes.

Expectations come from the reference: the capture `contracts/catalog-service/20261209`
(taken by its `capture.sh`), the Scala `CatalogRoutes`/`CatalogStore`/
`CatalogListCache` and its tracks' `contract-deltas.md`. Never from the implementation
under test.
"""

import json
import uuid

import pytest
from catalog_support import (
    MISSING,
    OPERATOR,
    ORIGIN,
    WRITE,
    captured_json,
    entry_body,
    flush_cache,
    new_entry,
    page,
    read_entry,
    update_body,
)
from support import JSON, answered, call, probe

from gluon_contract.harness import Harness

pytestmark = pytest.mark.service("catalog-service")
"""catalog-service's contract: deselected in a run for another service (RPN-3)."""

PROBE_TIMEOUT_S = 1.0
"""kubelet's default readiness timeout (the gluon chart sets none)."""

LIST_TTL_S = 60
"""`redis.list-ttl-seconds` (application.conf; capture redis-ttl.txt)."""

FIELDS = {
    "id",
    "name",
    "description",
    "priceCents",
    "sku",
    "longDescription",
    "imageUrl",
    "imageAlt",
    "status",
    "createdAt",
    "updatedAt",
}
SUMMARY_FIELDS = FIELDS - {"longDescription"}
GEN = "catalog-list:gen"
"""The list cache's generation key (ADM-12)."""
IMAGE = {"imageUrl": "https://images.example.com/mug.jpg", "imageAlt": "A white mug"}
LONG = "Glazed stoneware.\n\nDishwasher safe."
WRONG_TOKENS = {
    "none": {},
    "wrong": {"Authorization": "Bearer nope"},
    "basic": {"Authorization": "Basic ZGV2LW9wZXJhdG9yLXRva2Vu"},
    "empty": {"Authorization": "Bearer "},
}
"""Each way a write fails the token (capture http/*-401-*.txt)."""
TOKEN_REFUSED = {"error": "Invalid operator token"}


def a_term() -> str:
    """A search term no other check's entry holds."""
    return f"zq{uuid.uuid4().hex[:8]}"


@pytest.mark.behaviour("CATALOG-F1")
def test_creating_answers_the_entry(harness: Harness) -> None:
    """201 with every field as sent, status active and createdAt = updatedAt.

    Source: capture http/create-201.txt, create-201-second.txt.
    """
    sku = f"SKU-{uuid.uuid4().hex[:8]}"
    first = new_entry(harness, sku=sku, longDescription=LONG, **IMAGE)
    assert set(first) == set(captured_json("create-201")) == FIELDS
    assert (first["sku"], first["longDescription"], first["imageUrl"], first["imageAlt"]) == (
        sku,
        LONG,
        IMAGE["imageUrl"],
        IMAGE["imageAlt"],
    )
    assert first["status"] == "active"
    assert first["createdAt"] == first["updatedAt"]
    bare = new_entry(harness, priceCents=0, description="")
    assert (bare["priceCents"], bare["description"]) == (0, "")
    assert (bare["longDescription"], bare["imageUrl"], bare["imageAlt"]) == (None, None, None)


@pytest.mark.behaviour("CATALOG-F1")
def test_a_used_sku_is_a_conflict_and_nothing_is_stored(harness: Harness) -> None:
    """The same sku again is 409 "sku already exists: <sku>"; still one entry with it.

    Source: capture http/create-409-duplicate-sku.txt; Scala V3 `catalog_sku_key`.
    """
    sku = f"SKU-{a_term()}"
    new_entry(harness, sku=sku)
    again = call(harness, "POST", "/catalogs", body=entry_body(sku=sku), headers=WRITE)
    assert answered(again, 409, "POST used sku").json() == {"error": f"sku already exists: {sku}"}
    assert set(captured_json("create-409-duplicate-sku")) == {"error"}
    _, total = page(harness, f"?status=all&q={sku}")
    assert total == 1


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
    response = call(harness, "POST", "/catalogs", body=entry_body(**fields), headers=WRITE)
    assert answered(response, 400, "POST /catalogs, invalid").json() == {"error": reason}


@pytest.mark.behaviour("CATALOG-F2")
def test_an_undecodable_body_is_400(harness: Harness) -> None:
    """Malformed JSON or a missing field is 400.

    Source: capture http/create-400-body-*.txt.
    """
    for body in (b'{"name":', b'{"name":"n","priceCents":1,"sku":"S"}'):
        response = call(harness, "POST", "/catalogs", body=body, headers=WRITE)
        answered(response, 400, f"POST /catalogs {body!r}")


@pytest.mark.behaviour("CATALOG-F3")
def test_an_entry_reads_back_and_a_missing_one_is_404(harness: Harness) -> None:
    """GET answers the entry as created; an unknown id 404; a malformed one 400.

    Source: capture http/get-200.txt, get-404.txt, get-400-malformed-id.txt.
    """
    entry = new_entry(harness, longDescription=LONG, **IMAGE)
    assert read_entry(harness, entry["id"]) == entry
    missing = answered(call(harness, "GET", f"/catalogs/{MISSING}"), 404, "GET missing")
    assert missing.json() == captured_json("get-404") == {"error": "Catalog not found"}
    answered(call(harness, "GET", "/catalogs/not-a-uuid"), 400, "GET /catalogs/not-a-uuid")


@pytest.mark.parametrize("method", ["PATCH", "PUT"])
@pytest.mark.behaviour("CATALOG-F4")
def test_an_update_replaces_the_details_and_keeps_the_sku(harness: Harness, method: str) -> None:
    """Both replace name, description, priceCents and the copy/media fields; sku and
    createdAt stay, updatedAt moves; an omitted optional field is cleared; an invalid
    body is 400 before the lookup; a missing entry 404.

    Source: capture http/patch-200.txt, put-200.txt (full replace), patch-400-*.txt,
    patch-404.txt; catalog-copy-media contract-deltas.
    """
    entry = new_entry(harness)
    path = f"/catalogs/{entry['id']}"
    body = update_body(priceCents=1599, longDescription=LONG, **IMAGE)
    updated = answered(call(harness, method, path, body=body, headers=WRITE), 200, method).json()
    assert (updated["name"], updated["description"], updated["priceCents"]) == (
        "Classic Mug v2",
        "350ml",
        1599,
    )
    assert (updated["longDescription"], updated["imageUrl"], updated["imageAlt"]) == (
        LONG,
        IMAGE["imageUrl"],
        IMAGE["imageAlt"],
    )
    assert (updated["sku"], updated["createdAt"]) == (entry["sku"], entry["createdAt"])
    assert updated["updatedAt"] > entry["updatedAt"]
    assert read_entry(harness, entry["id"]) == updated
    cleared = call(harness, method, path, body=update_body(), headers=WRITE)
    plain = answered(cleared, 200, f"{method} without the optional fields").json()
    assert (plain["longDescription"], plain["imageUrl"], plain["imageAlt"]) == (None, None, None)
    invalid = call(
        harness, method, f"/catalogs/{MISSING}", body=update_body(name=""), headers=WRITE
    )
    assert answered(invalid, 400, f"{method} invalid").json() == {"error": "name must not be blank"}
    missing = call(harness, method, f"/catalogs/{MISSING}", body=update_body(), headers=WRITE)
    assert answered(missing, 404, f"{method} missing").json() == {"error": "Catalog not found"}


@pytest.mark.behaviour("CATALOG-F5")
def test_deleting_is_204_then_the_entry_is_gone(harness: Harness) -> None:
    """204; then GET and a second DELETE are 404.

    Source: capture http/delete-204.txt, delete-404.txt, get-404-deleted.txt.
    """
    path = f"/catalogs/{new_entry(harness)['id']}"
    answered(call(harness, "DELETE", path, headers=OPERATOR), 204, "DELETE /catalogs/{id}")
    answered(call(harness, "GET", path), 404, "GET deleted")
    answered(call(harness, "DELETE", path, headers=OPERATOR), 404, "DELETE again")


@pytest.mark.behaviour("CATALOG-F6")
def test_the_list_pages_newest_first_with_the_true_total(harness: Harness) -> None:
    """Newest first; limit/offset page it; X-Total-Count is the total whatever the page;
    past the end is [] with the total; items are summaries, without longDescription.

    Source: capture http/list-200.txt, list-200-page.txt, list-200-past-end.txt;
    CatalogStore `ORDER BY created_at DESC, id DESC`; `CatalogSummaryResponse`.
    """
    made = [new_entry(harness, name=f"Entry {n}", longDescription=LONG) for n in range(3)]
    flush_cache(harness)
    first, total = page(harness)
    assert total >= 3
    assert [e["id"] for e in first[:3]] == [e["id"] for e in reversed(made)]
    assert len(first) == min(total, 20)
    assert all(set(e) == SUMMARY_FIELDS for e in first)
    assert set(captured_json("list-200")[0]) == SUMMARY_FIELDS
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


def generation(harness: Harness) -> int:
    """The list cache's generation: missing is 0."""
    assert harness.redis is not None
    return int(harness.redis.command("GET", GEN) or "0")


@pytest.mark.behaviour("CATALOG-F8")
def test_a_page_is_cached_under_the_generation_and_every_write_moves_it(
    harness: Harness,
) -> None:
    """A page is stored at catalog-list:g<gen>:<status>:<limit>:<offset> for 60 s as
    {"catalogs", "total"}; a create, an update and a delete each increment the
    generation, so the next list sees the write.

    Source: capture redis-keys.txt, redis-ttl.txt, redis-value.txt, redis-gen*.txt,
    http/list-200-after-write.txt; catalog-copy-media and catalog-retire
    contract-deltas.
    """
    assert harness.redis is not None
    new_entry(harness)
    flush_cache(harness)
    before, total = page(harness, "?limit=7&offset=0")
    key = "catalog-list:g0:active:7:0"
    assert 0 < int(harness.redis.command("TTL", key)) <= LIST_TTL_S
    cached = json.loads(harness.redis.command("GET", key))
    assert (cached["catalogs"], cached["total"]) == (before, total)
    added = new_entry(harness, name="Made after the page was cached")
    assert generation(harness) == 1
    fresh, fresh_total = page(harness, "?limit=7&offset=0")
    assert (fresh[0]["id"], fresh_total) == (added["id"], total + 1)
    assert harness.redis.command("EXISTS", "catalog-list:g1:active:7:0") == "1"
    path = f"/catalogs/{added['id']}"
    renamed = call(harness, "PUT", path, body=update_body(name="Renamed"), headers=WRITE)
    answered(renamed, 200, "PUT")
    assert generation(harness) == 2
    assert page(harness, "?limit=7&offset=0")[0][0]["name"] == "Renamed"
    answered(call(harness, "DELETE", path, headers=OPERATOR), 204, "DELETE")
    assert generation(harness) == 3
    assert page(harness, "?limit=7&offset=0")[1] == total


@pytest.mark.behaviour("CATALOG-F8")
def test_a_page_the_scala_service_cached_is_served_as_cached(harness: Harness) -> None:
    """A switch keeps Redis: a page in the Scala format, under the current generation,
    is answered as it is.

    Source: capture redis-value.txt (the Scala `CatalogListCacheEntry`).
    """
    assert harness.redis is not None
    flush_cache(harness)
    scala = captured_json("list-200-page")
    harness.redis.command(
        "SET",
        "catalog-list:g0:active:3:9",
        json.dumps({"catalogs": scala, "total": 99}),
        "EX",
        "60",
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
    """The preflight allows PATCH with Content-Type and Authorization for any origin; a
    list answered to an origin exposes X-Total-Count.

    Source: capture http/cors-preflight.txt, cors-simple.txt; Scala Cors;
    catalog-operator-token contract-deltas (CORS).
    """
    headers = ORIGIN | {
        "Access-Control-Request-Method": "PATCH",
        "Access-Control-Request-Headers": "Content-Type, Authorization",
    }
    preflight = call(harness, "OPTIONS", "/catalogs", headers=headers)
    answered(preflight, 200, "OPTIONS /catalogs")
    assert str(preflight.header("Access-Control-Allow-Origin")) == "*"
    assert "PATCH" in str(preflight.header("Access-Control-Allow-Methods"))
    allowed = str(preflight.header("Access-Control-Allow-Headers")).lower()
    assert "content-type" in allowed
    assert "authorization" in allowed
    listed = answered(call(harness, "GET", "/catalogs", headers=ORIGIN), 200, "GET with Origin")
    assert str(listed.header("Access-Control-Allow-Origin")) == "*"
    assert "X-Total-Count" in str(listed.header("Access-Control-Expose-Headers"))


@pytest.mark.parametrize("token", list(WRONG_TOKENS), ids=list(WRONG_TOKENS))
@pytest.mark.behaviour("CATALOG-F11")
def test_a_write_without_the_operator_token_is_401_and_changes_nothing(
    harness: Harness, token: str
) -> None:
    """POST, PATCH, PUT and DELETE without the token (or another scheme, or a wrong one)
    are 401 "Invalid operator token"; nothing is stored, changed or deleted, and the
    list cache isn't invalidated.

    Source: capture http/create-401-*.txt, patch-401-no-token.txt, put-401-no-token.txt,
    delete-401-no-token.txt; catalog-operator-token contract-deltas.
    """
    headers = WRONG_TOKENS[token]
    entry = new_entry(harness)
    path = f"/catalogs/{entry['id']}"
    before = generation(harness)
    sku = f"SKU-{a_term()}"
    writes = [
        ("POST", "/catalogs", entry_body(sku=sku)),
        ("PATCH", path, update_body(name="Changed")),
        ("PUT", path, update_body(name="Changed")),
        ("DELETE", path, None),
    ]
    for method, target, body in writes:
        sent = JSON | headers if body is not None else headers
        response = call(harness, method, target, body=body, headers=sent)
        assert answered(response, 401, f"{method} {token} token").json() == TOKEN_REFUSED
    assert captured_json("create-401-no-token") == TOKEN_REFUSED
    assert read_entry(harness, entry["id"]) == entry
    assert page(harness, f"?status=all&q={sku}") == ([], 0)
    assert generation(harness) == before


@pytest.mark.behaviour("CATALOG-F11")
def test_the_token_is_judged_before_the_body_the_lookup_and_the_conflict(
    harness: Harness,
) -> None:
    """Without the token, an invalid body, a missing entry and a used sku are each 401,
    not 400/404/409; an undecodable body is still 400; the scheme is any case; reads
    need no token.

    Source: capture http/create-401-before-400.txt, create-401-before-409.txt,
    patch-401-before-404.txt, delete-401-before-404.txt,
    create-400-malformed-before-401.txt, create-201-scheme-lowercase.txt.
    """
    used = new_entry(harness)
    refused = [
        ("POST", "/catalogs", entry_body(name="  ")),
        ("POST", "/catalogs", entry_body(sku=used["sku"])),
        ("PATCH", f"/catalogs/{MISSING}", update_body()),
        ("PUT", f"/catalogs/{MISSING}", update_body(name="")),
        ("DELETE", f"/catalogs/{MISSING}", None),
    ]
    for method, target, body in refused:
        response = call(harness, method, target, body=body, headers=JSON if body else {})
        assert answered(response, 401, f"{method} {target}, no token").json() == TOKEN_REFUSED
    malformed = call(harness, "POST", "/catalogs", body=b'{"name":', headers=JSON)
    answered(malformed, 400, "POST malformed, no token")
    lower = {"Authorization": "bearer dev-operator-token"} | JSON
    answered(call(harness, "POST", "/catalogs", body=entry_body(), headers=lower), 201, "bearer")
    answered(call(harness, "GET", f"/catalogs/{used['id']}"), 200, "GET, no token")


@pytest.mark.parametrize(
    ("fields", "capture"),
    [
        pytest.param({"imageAlt": "x"}, "create-400-alt-without-url", id="alt-without-url"),
        pytest.param(
            {"imageUrl": "https://images.example.com/" + "a" * 2030, "imageAlt": "x"},
            "create-400-url-too-long",
            id="url-too-long",
        ),
        pytest.param(
            {"imageUrl": "http://images.example.com/a.jpg", "imageAlt": "x"},
            "create-400-url-not-https",
            id="url-not-https",
        ),
        pytest.param(
            {"imageUrl": "/a.jpg", "imageAlt": "x"}, "create-400-url-relative", id="url-relative"
        ),
        pytest.param(
            {"imageUrl": "https://images.example.com/a.jpg"},
            "create-400-url-without-alt",
            id="url-without-alt",
        ),
        pytest.param(
            {"imageUrl": "https://images.example.com/a.jpg", "imageAlt": "  "},
            "create-400-alt-blank",
            id="alt-blank",
        ),
        pytest.param(
            {"imageUrl": "https://images.example.com/a.jpg", "imageAlt": "a" * 301},
            "create-400-alt-too-long",
            id="alt-too-long",
        ),
        pytest.param(
            {"imageAlt": "x", "imageUrl": None, "name": "  "},
            "create-400-name-blank",
            id="name-before-image",
        ),
    ],
)
@pytest.mark.behaviour("CATALOG-F12")
def test_an_image_is_a_url_and_alt_pair(
    harness: Harness, fields: dict[str, object], capture: str
) -> None:
    """Each rule break is 400 with the captured reason; create and PATCH judge alike.

    Source: capture http/create-400-alt-*.txt, create-400-url-*.txt,
    patch-400-url-without-alt.txt; catalog-copy-media contract-deltas (check order).
    """
    reason = captured_json(capture)
    created = call(harness, "POST", "/catalogs", body=entry_body(**fields), headers=WRITE)
    assert answered(created, 400, f"POST {capture}").json() == reason
    entry = new_entry(harness)
    patched = call(
        harness, "PATCH", f"/catalogs/{entry['id']}", body=update_body(**fields), headers=WRITE
    )
    expected = {"error": "name must not be blank"} if "name" in fields else reason
    assert answered(patched, 400, f"PATCH {capture}").json() == expected


@pytest.mark.behaviour("CATALOG-F12")
def test_the_long_description_is_free_text(harness: Harness) -> None:
    """Empty and long copy are both kept as sent.

    Source: catalog-copy-media contract-deltas ("uncapped, may be empty").
    """
    for copy in ("", "x" * 20_000):
        assert new_entry(harness, longDescription=copy)["longDescription"] == copy


@pytest.mark.behaviour("CATALOG-F13")
def test_an_entry_retires_and_stays_retired_until_set_back(harness: Harness) -> None:
    """status=retired retires it; an update without status keeps it; GET still answers
    it; status=active brings it back; another value is 400, after the field rules.

    Source: capture http/patch-200-retire.txt, patch-200-status-omitted.txt,
    get-200-retired.txt, patch-400-status-unknown.txt, patch-400-name-before-status.txt.
    """
    entry = new_entry(harness)
    path = f"/catalogs/{entry['id']}"

    def update(method: str, **fields: object) -> dict[str, object]:
        response = call(harness, method, path, body=update_body(**fields), headers=WRITE)
        body: dict[str, object] = answered(response, 200, f"{method} {fields}").json()
        return body

    assert update("PATCH", status="retired")["status"] == "retired"
    assert update("PUT", description="still retired")["status"] == "retired"
    assert update("PATCH", status=None)["status"] == "retired"
    assert read_entry(harness, entry["id"])["status"] == "retired"
    assert update("PUT", status="active")["status"] == "active"
    unknown = call(harness, "PATCH", path, body=update_body(status="gone"), headers=WRITE)
    assert answered(unknown, 400, "PATCH status gone").json() == captured_json(
        "patch-400-status-unknown"
    )
    both = call(harness, "PATCH", path, body=update_body(name="", status="gone"), headers=WRITE)
    assert answered(both, 400, "PATCH name and status").json() == {
        "error": "name must not be blank"
    }


@pytest.mark.behaviour("CATALOG-F13")
def test_the_list_filters_by_status(harness: Harness) -> None:
    """active (the default) hides retired entries; retired shows only them; all shows
    both; the total follows the filter; another value is 400, after pagination.

    Source: capture http/list-200-status-retired.txt, list-200-status-all.txt,
    list-400-status-unknown.txt, list-400-pagination-before-status.txt.
    """
    term = a_term()
    live = new_entry(harness, name=f"{term} live")
    gone = new_entry(harness, name=f"{term} gone")
    retire = call(
        harness,
        "PATCH",
        f"/catalogs/{gone['id']}",
        body=update_body(name=f"{term} gone", status="retired"),
        headers=WRITE,
    )
    answered(retire, 200, "retire")
    flush_cache(harness)
    for query, expected in (
        (f"?q={term}", [live]),
        (f"?q={term}&status=active", [live]),
        (f"?q={term}&status=retired", [gone]),
        (f"?q={term}&status=all", [gone, live]),
    ):
        entries, total = page(harness, query)
        assert ([e["id"] for e in entries], total) == ([e["id"] for e in expected], len(expected))
    active, active_total = page(harness, "?limit=100")
    every, every_total = page(harness, "?status=all&limit=100")
    assert gone["id"] not in {e["id"] for e in active}
    assert every_total > active_total
    assert {e["status"] for e in every} == {"active", "retired"}
    unknown = answered(call(harness, "GET", "/catalogs?status=gone"), 400, "status=gone")
    assert unknown.json() == captured_json("list-400-status-unknown")
    first = answered(call(harness, "GET", "/catalogs?limit=0&status=gone"), 400, "limit and status")
    assert first.json() == {"error": "Invalid pagination parameters"}


@pytest.mark.behaviour("CATALOG-F14")
def test_search_matches_name_or_sku_in_any_case(harness: Harness) -> None:
    """q matches a substring of name or sku, any case, trimmed; blank is no search;
    X-Total-Count counts the matches; limit/offset page them.

    Source: capture http/list-200-q.txt, list-200-q-sku.txt, list-200-q-blank.txt;
    catalog-search contract-deltas.
    """
    term = a_term()
    by_name = new_entry(harness, name=f"Watch {term.upper()} Steel")
    by_sku = new_entry(harness, sku=f"SKU-{term}-X")
    new_entry(harness, name="Unrelated")
    entries, total = page(harness, f"?q=%20{term}%20")
    assert ([e["id"] for e in entries], total) == ([by_sku["id"], by_name["id"]], 2)
    second, second_total = page(harness, f"?q={term}&limit=1&offset=1")
    assert ([e["id"] for e in second], second_total) == ([by_name["id"]], 2)
    flush_cache(harness)
    blank, blank_total = page(harness, "?q=%20%20")
    assert (blank, blank_total) == page(harness, "")


@pytest.mark.behaviour("CATALOG-F14")
def test_search_wildcards_are_literal(harness: Harness) -> None:
    """%, _ and \\ in q match themselves only.

    Source: capture http/list-200-q-literal-percent.txt; catalog-search contract-deltas.
    """
    term = a_term()
    literal = new_entry(harness, name=f"{term} 100%_off\\now")
    new_entry(harness, name=f"{term} 100 off now")
    for q in ("100%25_off", "%25", "_off", "%5Cnow"):
        entries, _ = page(harness, f"?q={q}&limit=100")
        ids = {e["id"] for e in entries}
        assert literal["id"] in ids, f"q={q} misses the literal entry"
        assert all(term not in e["name"] or e["id"] == literal["id"] for e in entries), q


@pytest.mark.behaviour("CATALOG-F14")
def test_a_long_search_is_400_and_searches_are_not_cached(harness: Harness) -> None:
    """Over 100 characters (after trimming) is 400, after pagination and status; 100 is
    fine; a search writes no cache page.

    Source: capture http/list-400-q-too-long.txt, list-400-status-before-q.txt;
    catalog-search contract-deltas ("Searches are not cached").
    """
    assert harness.redis is not None
    long_q = "a" * 101
    too_long = answered(call(harness, "GET", f"/catalogs?q={long_q}"), 400, "q 101")
    assert too_long.json() == captured_json("list-400-q-too-long")
    page(harness, f"?q=%20{'a' * 100}%20")
    status_first = call(harness, "GET", f"/catalogs?status=gone&q={long_q}")
    assert answered(status_first, 400, "status and q").json() == captured_json(
        "list-400-status-before-q"
    )
    paging_first = call(harness, "GET", f"/catalogs?limit=0&q={long_q}")
    assert answered(paging_first, 400, "limit and q").json() == {
        "error": "Invalid pagination parameters"
    }
    flush_cache(harness)
    page(harness, f"?q={a_term()}")
    assert harness.redis.command("KEYS", "catalog-list:g*") == ""
