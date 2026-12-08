"""A small client for the Sitelas REST API (https://sitelas.com/api/v1).

Auth is a Sitelas API key (``stl_pat_…``): sitelas.com → Dashboard → Account →
API keys. Creating a site or asking the assistant needs a key with read & write
permission; reading sites, templates and form submissions works with a
read-only key.
"""

from __future__ import annotations

import os
import time
import uuid
from typing import Any, Optional

import requests

DEFAULT_BASE_URL = "https://sitelas.com"
#: How long ``ask_assistant`` waits for the assistant before returning the
#: request as still working. One request can take several minutes.
DEFAULT_WAIT_SECONDS = 600
_POLL_SECONDS = 5
#: Worth one retry of the POST: no answer, or the store briefly unavailable.
_RETRY_STATUSES = {0, 502, 503, 504}
_TIMEOUT = 30
#: Starting an assistant request answers at once, but give it room.
_START_TIMEOUT = 120


class SitelasError(Exception):
    """The API refused a request. ``code`` is the API's error code."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(f"{message} ({code}, HTTP {status})")
        self.status = status
        self.code = code
        self.message = message


def _unknown_start(site_id: str, request_id: str) -> dict:
    """Neither start attempt got an answer: the request may or may not exist."""
    return {
        "status": "unknown",
        "request_id": request_id,
        "site_id": site_id,
        "note": (
            "Sitelas did not answer, so this request may or may not have started. "
            "Do not send it as a new request. To find out without paying twice, "
            "ask the assistant again with the same site_id, instruction and "
            f"image_urls and request_id '{request_id}': it returns the existing "
            "request if it started, or starts it once if it did not."
        ),
    }


class SitelasClient:
    """Calls the Sitelas REST API with one API key."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
        user_agent: str = "sitelas-agent-tools",
    ) -> None:
        key = api_key or os.environ.get("SITELAS_API_KEY")
        if not key:
            raise ValueError(
                "Set SITELAS_API_KEY or pass api_key. Create a key at "
                "sitelas.com → Dashboard → Account → API keys."
            )
        self.api_key = key
        self.base_url = (
            base_url or os.environ.get("SITELAS_BASE_URL") or DEFAULT_BASE_URL
        ).rstrip("/")
        self.session = session or requests.Session()
        #: Says which integration is calling, so Sitelas can count each one.
        self.user_agent = user_agent

    def _request(
        self, method: str, path: str, timeout: float = _TIMEOUT, **kwargs: Any
    ) -> Any:
        try:
            res = self.session.request(
                method,
                f"{self.base_url}/api/v1{path}",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Accept": "application/json",
                    "User-Agent": self.user_agent,
                },
                timeout=timeout,
                **kwargs,
            )
        except requests.RequestException as err:
            raise SitelasError(0, "network_error", f"Could not reach Sitelas: {err}") from err
        try:
            body = res.json()
        except ValueError:
            body = None
        if res.status_code >= 400:
            err = (body or {}).get("error") if isinstance(body, dict) else None
            code = (err or {}).get("code", "http_error")
            message = (err or {}).get("message") or res.reason or "Request failed"
            raise SitelasError(res.status_code, code, message)
        return body

    # --- reads -------------------------------------------------------------

    def me(self) -> dict:
        """The account this key belongs to: ``{id, email}``."""
        return self._request("GET", "/me")

    def list_sites(self) -> list:
        """The account's sites, newest first."""
        return self._request("GET", "/sites")

    def list_templates(self) -> list:
        """The template catalogue: ``slug``, ``name``, ``category``, ``description``."""
        return self._request("GET", "/templates")

    def list_submissions(
        self, site_id: str, limit: int = 20, form_type: Optional[str] = None
    ) -> list:
        """A site's newest form submissions (contact, quote, booking…)."""
        params: dict = {"limit": max(1, min(int(limit), 100))}
        if form_type:
            params["form_type"] = form_type
        return self._request("GET", f"/sites/{site_id}/submissions", params=params)

    def get_task(self, task_id: str, timeout: float = _TIMEOUT) -> dict:
        """One assistant request, as it stands now."""
        return self._request("GET", f"/assistant/tasks/{task_id}", timeout=timeout)

    # --- writes ------------------------------------------------------------

    def create_site(
        self, template: str, name: str, subdomain: Optional[str] = None
    ) -> dict:
        """Create a draft site from a template. It is not published."""
        body: dict = {"template": template, "name": name}
        if subdomain:
            body["subdomain"] = subdomain
        return self._request("POST", "/sites", json=body)

    def ask_assistant(
        self,
        site_id: str,
        instruction: str,
        image_urls: Optional[list] = None,
        wait_seconds: int = DEFAULT_WAIT_SECONDS,
        request_id: Optional[str] = None,
    ) -> dict:
        """Ask the Sitelas assistant to change a site, in plain words.

        The request runs on the owner's AI credits and never publishes: the
        change waits for the owner's approval (``awaiting_approval``,
        ``approve_url``). The whole call takes at most about ``wait_seconds``;
        a request still running then comes back with status ``working`` and
        its ``id`` (read it later with :meth:`get_task`).

        Each call sends a ``request_id`` (``request_id`` if given, else a new
        one), so a retry after a dropped connection returns the same request
        instead of paying for a second. If neither start attempt gets an
        answer, the result has status ``unknown`` and the ``request_id``:
        calling again with the same site, instruction, images and
        ``request_id`` returns that request if it started, or starts it once.
        """
        deadline = time.monotonic() + max(0, wait_seconds)

        def left() -> float:
            return deadline - time.monotonic()

        body: dict = {
            "instruction": instruction,
            "wait": False,
            "request_id": (request_id or "").strip() or uuid.uuid4().hex,
        }
        if image_urls:
            body["image_urls"] = list(image_urls)[:5]
        path = f"/sites/{site_id}/assistant"
        try:
            task = self._request(
                "POST", path, timeout=min(_START_TIMEOUT, max(15, left())), json=body
            )
        except SitelasError as err:
            if err.status not in _RETRY_STATUSES:
                raise
            # Same request_id: if the first attempt reached Sitelas, this
            # returns that request rather than starting (and charging) another.
            try:
                task = self._request("POST", path, timeout=15, json=body)
            except SitelasError as again:
                if again.status not in _RETRY_STATUSES:
                    raise
                return _unknown_start(site_id, body["request_id"])

        while task.get("status") == "working" and left() > 0:
            time.sleep(min(_POLL_SECONDS, left()))
            try:
                task = self.get_task(task["id"], timeout=max(1, min(_TIMEOUT, left())))
            except SitelasError as err:
                return {
                    **task,
                    "note": (
                        f"Could not check on the request just now ({err.message}). "
                        "It is still running: check it later with its id. "
                        "Do not send it again."
                    ),
                }
        return task
