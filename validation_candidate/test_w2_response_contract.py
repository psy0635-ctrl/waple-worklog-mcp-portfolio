
import asyncio
from dataclasses import dataclass
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest
import requests


KEY = "w2-synthetic"
DATE = "2026-12-24"
DRAFT = "synthetic cached draft"
DIRECT = "synthetic direct memo"
DETAIL = "forbidden synthetic exception detail"


@dataclass
class Response:
    status_code: int
    body: object

    def json(self):
        if isinstance(self.body, ValueError):
            raise self.body
        return self.body


KEY_OK = Response(200, {"data": {"scopes": ["diary:write"]}})
EMPTY = Response(200, {"status": True, "data": []})
EXISTING = Response(200, {"status": True, "data": [{"ttl": "synthetic existing"}]})
POST_OK = Response(201, {"status": True, "message": DETAIL})


class HTTP:
    def __init__(self):
        self.auth = KEY_OK
        self.lookup = EMPTY
        self.submit = POST_OK
        self.calls = []
        self.redirect_flags = []

    def get(self, url, headers, **options):
        assert url.startswith("https://waple.invalid/")
        self.redirect_flags.append(options.get("allow_redirects"))
        if url.endswith("/api/api-key/validate"):
            self.calls.append(("validate", headers["X-Api-Key"]))
            result = self.auth
        else:
            assert url.endswith("/api/mcp/diary")
            assert options["params"] == {"bgngYmd": DATE, "endYmd": DATE}
            self.calls.append(("lookup", headers["X-Api-Key"]))
            result = self.lookup
        if isinstance(result, Exception):
            raise result
        return result

    def post(self, url, headers, json, **options):
        assert url == "https://waple.invalid/api/mcp/diary"
        assert json["taskBgngYmd"] == DATE
        self.redirect_flags.append(options.get("allow_redirects"))
        self.calls.append(("post", headers["X-Api-Key"], json["memo"]))
        if isinstance(self.submit, Exception):
            raise self.submit
        return self.submit


@pytest.fixture
def app(monkeypatch, tmp_path):
    # Import independently of legacy test modules that replace server globals at collection.
    spec = importlib.util.spec_from_file_location(
        "w2_contract_server", Path(__file__).with_name("server.py")
    )
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "WAPLE_API_KEY", KEY)
    env = tmp_path / "synthetic.env"
    monkeypatch.setattr(module, "_get_env_path", lambda: env)
    monkeypatch.setenv("WAPLE_API_KEY", KEY)
    http = HTTP()
    monkeypatch.setattr(module.requests, "get", http.get)
    monkeypatch.setattr(module.requests, "post", http.post)
    return module, http, env


def run(module, name, **kwargs):
    return asyncio.run(module.call_tool(name, kwargs))[0].text


def submit(module, memo=DIRECT):
    return run(module, "submit_worklog", memo=memo, target_date=DATE)


def seed(module):
    module._LAST_DRAFT.update(date=DATE, submission_memo=DRAFT)


def assert_preserved(module):
    assert module._LAST_DRAFT == {"date": DATE, "submission_memo": DRAFT}


AUTH_FAILURES = [
    pytest.param(Response(301, {"data": {"scope": "diary:write"}}), id="redirect"),
    pytest.param(Response(401, {}), id="401"),
    pytest.param(Response(403, {}), id="403"),
    pytest.param(Response(500, {"data": {"scopes": ["diary:write"]}}), id="500-with-scope"),
    pytest.param(Response(200, {"data": {"scopes": []}}), id="no-write-empty"),
    pytest.param(Response(200, {"data": {"scopes": ["diary:write-extra"]}}), id="no-write-other-scope"),
    pytest.param(Response(200, {}), id="missing-data"),
    pytest.param(Response(200, {"data": {"scope": 1}}), id="scope-number"),
    pytest.param(Response(200, {"data": {"scopes": [1, "diary:write"]}}), id="scope-mixed-list"),
    pytest.param(Response(200, {"data": {"scope": "diary:write,,read"}}), id="scope-empty-token"),
    pytest.param(Response(200, {"data": {"scopes": ["diary:write"], "scope": "read"}}), id="scope-ambiguous"),
    pytest.param(Response(200, []), id="non-object"),
    pytest.param(Response(200, ValueError(DETAIL)), id="invalid-json"),
    pytest.param(requests.Timeout(DETAIL), id="timeout"),
    pytest.param(requests.ConnectionError(DETAIL), id="connection"),
]


@pytest.mark.parametrize("failure", AUTH_FAILURES)
def test_auth_rejected_without_save_or_post(app, failure):
    module, http, env = app
    http.auth = failure
    seed(module)
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("WAPLE_API_KEY", KEY)
        login = run(module, "waple_login", api_key="w2-rejected")
        outcome = submit(module)
        assert not login.startswith("✅")
        assert not outcome.startswith("✅")
        assert DETAIL not in login + outcome
        assert not env.exists()
        assert module.WAPLE_API_KEY == KEY
        assert module.os.environ["WAPLE_API_KEY"] == KEY
    assert http.calls == [("validate", "w2-rejected"), ("validate", KEY)]
    assert_preserved(module)


@pytest.mark.parametrize("shape", [
    pytest.param({"scopes": ["diary:write"]}, id="list"),
    pytest.param({"scope": "read, diary:write"}, id="csv-alias"),
])
def test_stdio_login_writes_synthetic_key(app, shape):
    module, http, env = app
    http.auth = Response(200, {"data": shape})
    assert run(module, "waple_login", api_key="w2-new-key").startswith("✅")
    assert env.read_text().strip() == "WAPLE_API_KEY=w2-new-key"
    assert module.WAPLE_API_KEY == module.os.environ["WAPLE_API_KEY"] == "w2-new-key"
    assert http.calls == [("validate", "w2-new-key")]


@pytest.mark.parametrize("header", ["missing", "invalid", "valid"])
def test_http_header_boundary(app, header):
    module, http, env = app
    keys = {"missing": {}, "invalid": {"x-api-key": "w2-http-bad"}, "valid": {"x-api-key": "w2-http-good"}}
    ctx = SimpleNamespace(request_context=SimpleNamespace(request=SimpleNamespace(headers=keys[header])))
    if header == "invalid":
        http.auth = Response(401, {})
    result = asyncio.run(module._tool_waple_login(ctx, "w2-argument"))
    assert result.startswith("✅") == (header == "valid")
    if header == "missing":
        assert http.calls == []
        assert not asyncio.run(module._tool_submit_worklog(ctx, DIRECT, DATE)).startswith("✅")
        assert http.calls == []
    else:
        assert http.calls == [("validate", keys[header]["x-api-key"])]
    assert module.WAPLE_API_KEY == KEY and not env.exists()


@pytest.mark.parametrize("failure", [
    pytest.param(Response(302, {"status": True, "data": []}), id="redirect"),
    pytest.param(Response(404, {}), id="404"),
    pytest.param(Response(500, {"status": True, "data": []}), id="500"),
    pytest.param(Response(200, ValueError(DETAIL)), id="invalid-json"),
    pytest.param(Response(200, None), id="null-json"),
    pytest.param(Response(200, []), id="non-object"),
    pytest.param(Response(200, {"status": False, "data": []}), id="status-false"),
    pytest.param(Response(200, {"status": "true", "data": []}), id="status-string"),
    pytest.param(Response(200, {"data": []}), id="status-missing"),
    pytest.param(Response(200, {"status": True}), id="data-missing"),
    pytest.param(Response(200, {"status": True, "data": None}), id="data-null"),
    pytest.param(Response(200, {"status": True, "data": {}}), id="data-object"),
    pytest.param(Response(200, {"status": True, "data": [1]}), id="record-number"),
    pytest.param(Response(200, {"status": True, "data": [{}]}), id="record-empty"),
    pytest.param(Response(200, {"status": True, "data": [{"ttl": 7}]}), id="record-title-number"),
    pytest.param(requests.Timeout(DETAIL), id="timeout"),
    pytest.param(requests.ConnectionError(DETAIL), id="connection"),
])
def test_lookup_failure_stops_post(app, failure):
    module, http, _ = app
    http.lookup = failure
    seed(module)
    text = submit(module)
    assert "조회" in text and not text.startswith("✅") and DETAIL not in text
    assert http.calls == [("validate", KEY), ("lookup", KEY)]
    assert_preserved(module)


@pytest.mark.parametrize("failure", [
    pytest.param(Response(200, {"status": False}), id="false"),
    pytest.param(Response(200, {"status": "false"}), id="string-false"),
    pytest.param(Response(200, {"status": "true"}), id="string-true"),
    pytest.param(Response(200, {"status": 1}), id="number-one"),
    pytest.param(Response(200, {"status": 0}), id="number-zero"),
    pytest.param(Response(200, {"status": None}), id="status-null"),
    pytest.param(Response(200, {}), id="status-missing"),
    pytest.param(Response(200, {"status": [True]}), id="status-array"),
    pytest.param(Response(200, {"status": {"ok": True}}), id="status-object"),
    pytest.param(Response(200, []), id="non-object"),
    pytest.param(Response(200, ValueError(DETAIL)), id="invalid-json"),
    pytest.param(Response(302, {"status": True}), id="redirect"),
    pytest.param(Response(500, {"status": True}), id="500-truthy"),
    pytest.param(requests.ConnectionError(DETAIL), id="connection"),
])
def test_post_failure_preserves_cache(app, failure):
    module, http, _ = app
    http.submit = failure
    seed(module)
    text = submit(module)
    assert not text.startswith("✅") and DETAIL not in text
    if isinstance(failure, Exception) or failure.status_code == 500 or failure.status_code == 200 and (
        not isinstance(failure.body, dict) or failure.body.get("status") is not False
    ):
        assert "확정" in text and "확인" in text
    assert http.calls == [("validate", KEY), ("lookup", KEY), ("post", KEY, DRAFT)]
    assert_preserved(module)


def test_timeout_then_explicit_retry(app):
    module, http, _ = app
    seed(module)
    http.submit = requests.Timeout(DETAIL)
    failed = submit(module)
    assert not failed.startswith("✅") and "확정" in failed and "확인" in failed
    assert DETAIL not in failed
    assert http.calls == [("validate", KEY), ("lookup", KEY), ("post", KEY, DRAFT)]
    assert_preserved(module)
    http.submit = POST_OK
    assert submit(module, memo="changed caller memo").startswith("✅")
    assert http.calls == [("validate", KEY), ("lookup", KEY), ("post", KEY, DRAFT)] * 2
    assert module._LAST_DRAFT == {"date": None, "submission_memo": None}


@pytest.mark.parametrize("lookup,has_cache", [
    pytest.param(EMPTY, False, id="empty-direct"),
    pytest.param(EXISTING, True, id="existing-cached"),
])
def test_success_order_notice_and_payload(app, lookup, has_cache):
    module, http, _ = app
    http.lookup = lookup
    if has_cache:
        seed(module)
    text = submit(module)
    assert text.startswith("✅")
    assert ("덮어씁니다" in text) == has_cache
    assert ("synthetic existing" in text) == has_cache
    assert http.calls == [("validate", KEY), ("lookup", KEY), ("post", KEY, DRAFT if has_cache else DIRECT)]
    assert module._LAST_DRAFT == {"date": None, "submission_memo": None}


def test_success_does_not_echo_response_or_follow_redirects(app):
    module, http, _ = app
    assert DETAIL not in submit(module)
    assert http.redirect_flags == [False, False, False]
