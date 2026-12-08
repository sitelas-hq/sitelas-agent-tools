import json

import pytest
import responses

from llama_index.tools.sitelas import SitelasClient, SitelasToolSpec
from llama_index.tools.sitelas import client as client_module

BASE = "https://sitelas.test"


@pytest.fixture
def spec():
    return SitelasToolSpec(api_key="stl_pat_test", base_url=BASE)


def tool(spec, name):
    return next(t for t in spec.to_tool_list() if t.metadata.name == name)


def test_six_named_tools_with_their_arguments(spec):
    tools = spec.to_tool_list()
    assert [t.metadata.name for t in tools] == SitelasToolSpec.spec_functions
    params = tool(spec, "sitelas_ask_assistant").metadata.get_parameters_dict()
    assert params["required"] == ["site_id", "instruction"]
    assert "approval" in tool(spec, "sitelas_ask_assistant").metadata.description


def test_missing_key_explains_where_to_get_one(monkeypatch):
    monkeypatch.delenv("SITELAS_API_KEY", raising=False)
    with pytest.raises(ValueError, match="API keys"):
        SitelasClient()


def test_key_is_not_in_repr(spec):
    assert "stl_pat_test" not in repr(spec)


@responses.activate
def test_list_sites_sends_bearer_key(spec):
    responses.get(f"{BASE}/api/v1/sites", json=[{"id": "s1"}])
    out = tool(spec, "sitelas_list_sites").call()
    assert json.loads(out.content) == [{"id": "s1"}]
    assert responses.calls[0].request.headers["Authorization"] == "Bearer stl_pat_test"


@responses.activate
def test_create_site_leaves_out_an_empty_subdomain(spec):
    responses.post(f"{BASE}/api/v1/sites", json={"id": "s2"}, status=201)
    tool(spec, "sitelas_create_site").call(template="soffit", name="Acme")
    assert json.loads(responses.calls[0].request.body) == {"template": "soffit", "name": "Acme"}


@responses.activate
def test_api_error_is_readable_text(spec):
    responses.post(
        f"{BASE}/api/v1/sites",
        json={"error": {"code": "daily_limit", "message": "Too many."}},
        status=403,
    )
    out = tool(spec, "sitelas_create_site").call(template="x", name="y")
    assert json.loads(out.content) == {"error": {"code": "daily_limit", "message": "Too many."}}


@responses.activate
def test_ask_assistant_polls_until_done(spec, monkeypatch):
    monkeypatch.setattr(client_module, "_POLL_SECONDS", 0)
    responses.post(f"{BASE}/api/v1/sites/s1/assistant", json={"id": "t1", "status": "working"})
    responses.get(f"{BASE}/api/v1/assistant/tasks/t1", json={"id": "t1", "status": "working"})
    responses.get(
        f"{BASE}/api/v1/assistant/tasks/t1",
        json={"id": "t1", "status": "completed", "awaiting_approval": True},
    )
    out = json.loads(tool(spec, "sitelas_ask_assistant").call(site_id="s1", instruction="Add hours").content)
    assert out["status"] == "completed"
    sent = json.loads(responses.calls[0].request.body)
    assert sent["wait"] is False and len(sent["request_id"]) == 32


@responses.activate
def test_dropped_start_is_retried_with_the_same_request_id(spec):
    responses.post(f"{BASE}/api/v1/sites/s1/assistant", status=503, json={"error": {"code": "unavailable", "message": "x"}})
    responses.post(f"{BASE}/api/v1/sites/s1/assistant", json={"id": "t1", "status": "completed"})
    out = json.loads(tool(spec, "sitelas_ask_assistant").call(site_id="s1", instruction="x").content)
    assert out["status"] == "completed"
    ids = {json.loads(c.request.body)["request_id"] for c in responses.calls}
    assert len(ids) == 1 and len(responses.calls) == 2


@responses.activate
def test_list_submissions_clamps_limit(spec):
    responses.get(f"{BASE}/api/v1/sites/s1/submissions", json=[])
    tool(spec, "sitelas_list_submissions").call(site_id="s1", limit=500, form_type="quote")
    assert "limit=100" in responses.calls[0].request.url
    assert "form_type=quote" in responses.calls[0].request.url


@responses.activate
def test_unanswered_start_returns_unknown_with_the_request_id(spec):
    url = f"{BASE}/api/v1/sites/s1/assistant"
    responses.post(url, status=504, json={"error": {"code": "timeout", "message": "x"}})
    responses.post(url, status=503, json={"error": {"code": "unavailable", "message": "x"}})
    out = json.loads(tool(spec, "sitelas_ask_assistant").call(site_id="s1", instruction="x").content)
    ids = {json.loads(c.request.body)["request_id"] for c in responses.calls}
    assert len(ids) == 1 and out["status"] == "unknown" and out["request_id"] == ids.pop()


@responses.activate
def test_a_given_request_id_is_sent_as_is(spec):
    responses.post(f"{BASE}/api/v1/sites/s1/assistant", json={"id": "t1", "status": "completed"})
    tool(spec, "sitelas_ask_assistant").call(site_id="s1", instruction="x", request_id="abc123")
    assert json.loads(responses.calls[0].request.body)["request_id"] == "abc123"
    params = tool(spec, "sitelas_ask_assistant").metadata.get_parameters_dict()
    assert "request_id" in params["properties"] and "request_id" not in params["required"]


@responses.activate
def test_requests_say_they_come_from_llamaindex(spec):
    responses.get(f"{BASE}/api/v1/sites", json=[])
    tool(spec, "sitelas_list_sites").call()
    assert responses.calls[0].request.headers["User-Agent"].startswith("llama-index-tools-sitelas/")
