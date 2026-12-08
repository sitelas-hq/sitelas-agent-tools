"""Shared by every Sitelas tool: one client per call, API errors as JSON the model can read."""

from typing import Any, Callable

from dify_plugin import Tool

from tools.sitelas_client import SitelasClient, SitelasError


def client_for(credentials: dict[str, Any]) -> SitelasClient:
    return SitelasClient(
        api_key=str(credentials.get("sitelas_api_key") or "").strip(),
        user_agent="dify-plugin-sitelas/0.1.2",
    )


def run(tool: Tool, call: Callable[[SitelasClient], Any]) -> dict:
    try:
        sitelas = client_for(tool.runtime.credentials)
    except ValueError as err:  # no API key
        return {"error": {"code": "missing_api_key", "message": str(err)}}
    try:
        result = call(sitelas)
    except SitelasError as err:
        return {"error": {"code": err.code, "message": err.message}}
    # A JSON message must be an object: lists come back under "items".
    return result if isinstance(result, dict) else {"items": result}
