import json

import pytest
import responses

from langchain_sitelas import SitelasClient, SitelasToolkit
from langchain_sitelas import client as client_module

BASE = "https://sitelas.test"


@pytest.fixture
def toolkit():
    return SitelasToolkit(api_key="stl_pat_test", base_url=BASE)


def tool(toolkit, name):
    return next(t for t in toolkit.get_tools() if t.name == name)


def test_toolkit_has_six_named_tools(toolkit):
    assert [t.name for t in toolkit.get_tools()] == [
        "sitelas_list_sites",
        "sitelas_list_templates",
        "sitelas_create_site",
        "sitelas_ask_assistant",
        "sitelas_get_request",
        "sitelas_list_submissions",
    ]


def test_missing_key_explains_where_to_get_one(monkeypatch):
    monkeypatch.delenv("SITELAS_API_KEY", raising=False)
    with pytest.raises(ValueError, match="API keys"):
        SitelasClient()


@responses.activate
def test_list_sites_sends_bearer_key(toolkit):
    responses.get(f"{BASE}/api/v1/sites", json=[{"id": "s1", "subdomain": "bakery"}])
    out = json.loads(tool(toolkit, "sitelas_list_sites").invoke({}))
    assert out == [{"id": "s1", "subdomain": "bakery"}]
    assert responses.calls[0].request.headers["Authorization"] == "Bearer stl_pat_test"


@responses.activate
def test_create_site_body(toolkit):
    responses.post(f"{BASE}/api/v1/sites", status=201, json={"id": "s2"})
    out = tool(toolkit, "sitelas_create_site").invoke(
        {"template": "soffit", "name": "Acme Roofing", "subdomain": "acme-roof"}
    )
    assert json.loads(out) == {"id": "s2"}
    assert json.loads(responses.calls[0].request.body) == {
        "template": "soffit",
        "name": "Acme Roofing",
        "subdomain": "acme-roof",
    }


@responses.activate
def test_api_error_is_returned_as_text_not_raised(toolkit):
    responses.post(
        f"{BASE}/api/v1/sites",
        status=403,
        json={"error": {"code": "daily_limit", "message": "Too many."}},
    )
    out = json.loads(
        tool(toolkit, "sitelas_create_site").invoke({"template": "x", "name": "y"})
    )
    assert out == {"error": {"code": "daily_limit", "message": "Too many."}}


@responses.activate
def test_ask_assistant_polls_until_done(toolkit, monkeypatch):
    monkeypatch.setattr(client_module, "_POLL_SECONDS", 0)
    responses.post(
        f"{BASE}/api/v1/sites/s1/assistant",
        json={"id": "t1", "status": "working"},
    )
    responses.get(
        f"{BASE}/api/v1/assistant/tasks/t1", json={"id": "t1", "status": "working"}
    )
    responses.get(
        f"{BASE}/api/v1/assistant/tasks/t1",
        json={"id": "t1", "status": "completed", "reply": "Done", "awaiting_approval": True},
    )
    out = json.loads(
        tool(toolkit, "sitelas_ask_assistant").invoke(
            {"site_id": "s1", "instruction": "Add opening hours", "image_urls": ["https://x.test/a.jpg"]}
        )
    )
    assert out["status"] == "completed"
    assert out["awaiting_approval"] is True
    sent = json.loads(responses.calls[0].request.body)
    assert len(sent.pop("request_id")) == 32
    assert sent == {
        "instruction": "Add opening hours",
        "wait": False,
        "image_urls": ["https://x.test/a.jpg"],
    }
    assert "auto_publish" not in sent  # never publishes


@responses.activate
def test_submissions_limit_is_clamped(toolkit):
    responses.get(f"{BASE}/api/v1/sites/s1/submissions", json=[])
    tool(toolkit, "sitelas_list_submissions").invoke({"site_id": "s1", "limit": 500})
    assert "limit=100" in responses.calls[0].request.url


@responses.activate
def test_network_failure_is_returned_as_text(toolkit):
    import requests as rq

    responses.get(f"{BASE}/api/v1/sites", body=rq.ConnectionError("refused"))
    out = json.loads(tool(toolkit, "sitelas_list_sites").invoke({}))
    assert out["error"]["code"] == "network_error"


@responses.activate
def test_failed_check_keeps_the_request_id(toolkit, monkeypatch):
    monkeypatch.setattr(client_module, "_POLL_SECONDS", 0)
    responses.post(f"{BASE}/api/v1/sites/s1/assistant", json={"id": "t1", "status": "working"})
    responses.get(
        f"{BASE}/api/v1/assistant/tasks/t1",
        status=503,
        json={"error": {"code": "unavailable", "message": "Try again."}},
    )
    out = json.loads(
        tool(toolkit, "sitelas_ask_assistant").invoke({"site_id": "s1", "instruction": "x"})
    )
    assert out["id"] == "t1" and out["status"] == "working"
    assert "Do not send it again" in out["note"]


@responses.activate
def test_dropped_start_is_retried_with_the_same_request_id(toolkit):
    import requests as rq

    url = f"{BASE}/api/v1/sites/s1/assistant"
    responses.post(url, body=rq.ConnectionError("reset"))
    responses.post(url, json={"id": "t1", "status": "completed"})
    out = json.loads(
        tool(toolkit, "sitelas_ask_assistant").invoke({"site_id": "s1", "instruction": "x"})
    )
    assert out["status"] == "completed"
    ids = {json.loads(c.request.body)["request_id"] for c in responses.calls}
    assert len(ids) == 1


@responses.activate
def test_refused_start_is_not_retried(toolkit):
    responses.post(
        f"{BASE}/api/v1/sites/s1/assistant",
        status=402,
        json={"error": {"code": "no_credits", "message": "Out of credits."}},
    )
    out = json.loads(
        tool(toolkit, "sitelas_ask_assistant").invoke({"site_id": "s1", "instruction": "x"})
    )
    assert out["error"]["code"] == "no_credits"
    assert len(responses.calls) == 1


def test_api_key_stays_out_of_repr_and_dumps():
    from langchain_sitelas import SitelasListSites

    t = SitelasListSites(api_key="stl_pat_SECRET")
    k = SitelasToolkit(api_key="stl_pat_SECRET")
    for text in (repr(t), str(t.model_dump()), repr(k), str(k.model_dump()), repr(k.get_tools())):
        assert "stl_pat_SECRET" not in text
    assert k.get_tools()[0]._client().api_key == "stl_pat_SECRET"


@responses.activate
def test_unanswered_start_returns_unknown_with_the_request_id(toolkit):
    import requests as rq

    url = f"{BASE}/api/v1/sites/s1/assistant"
    responses.post(url, body=rq.ConnectionError("reset"))
    responses.post(url, status=503, json={"error": {"code": "unavailable", "message": "x"}})
    out = json.loads(
        tool(toolkit, "sitelas_ask_assistant").invoke({"site_id": "s1", "instruction": "x"})
    )
    ids = {json.loads(c.request.body)["request_id"] for c in responses.calls}
    assert len(responses.calls) == 2 and len(ids) == 1
    assert out["status"] == "unknown" and out["request_id"] == ids.pop()
    assert out["site_id"] == "s1" and out["request_id"] in out["note"]


@responses.activate
def test_refused_retry_is_an_error_not_unknown(toolkit):
    import requests as rq

    url = f"{BASE}/api/v1/sites/s1/assistant"
    responses.post(url, body=rq.ConnectionError("reset"))
    responses.post(url, status=402, json={"error": {"code": "no_credits", "message": "Out."}})
    out = json.loads(
        tool(toolkit, "sitelas_ask_assistant").invoke({"site_id": "s1", "instruction": "x"})
    )
    assert out["error"]["code"] == "no_credits"


@responses.activate
def test_a_given_request_id_is_sent_as_is(toolkit):
    responses.post(f"{BASE}/api/v1/sites/s1/assistant", json={"id": "t1", "status": "completed"})
    tool(toolkit, "sitelas_ask_assistant").invoke(
        {"site_id": "s1", "instruction": "x", "request_id": "abc123"}
    )
    assert json.loads(responses.calls[0].request.body)["request_id"] == "abc123"


@responses.activate
def test_requests_say_they_come_from_langchain(toolkit):
    responses.get(f"{BASE}/api/v1/sites", json=[])
    tool(toolkit, "sitelas_list_sites").invoke({})
    assert responses.calls[0].request.headers["User-Agent"].startswith("langchain-sitelas/")
