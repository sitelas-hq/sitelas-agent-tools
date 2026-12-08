"""Sitelas tool spec for LlamaIndex: build, change and run real websites."""

from __future__ import annotations

import json
from typing import Any, Callable, List, Optional

from llama_index.core.tools.tool_spec.base import BaseToolSpec

from llama_index.tools.sitelas.client import (
    DEFAULT_WAIT_SECONDS,
    SitelasClient,
    SitelasError,
)


class SitelasToolSpec(BaseToolSpec):
    """Sitelas tools. Reads the key from ``SITELAS_API_KEY`` unless ``api_key`` is given.

    Each tool returns JSON text. An API error comes back as
    ``{"error": {"code", "message"}}`` so the agent can read it and adjust.
    """

    spec_functions = [
        "sitelas_list_sites",
        "sitelas_list_templates",
        "sitelas_create_site",
        "sitelas_ask_assistant",
        "sitelas_get_request",
        "sitelas_list_submissions",
    ]

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        wait_seconds: int = DEFAULT_WAIT_SECONDS,
        client: Optional[SitelasClient] = None,
    ) -> None:
        self._client = client or SitelasClient(
            api_key=api_key,
            base_url=base_url,
            user_agent="llama-index-tools-sitelas/0.1.2",
        )
        self._wait_seconds = wait_seconds

    def __repr__(self) -> str:
        return f"SitelasToolSpec(base_url={self._client.base_url!r})"

    @staticmethod
    def _safe(fn: Callable[..., Any], *args: Any) -> str:
        try:
            return json.dumps(fn(*args), ensure_ascii=False)
        except SitelasError as err:
            return json.dumps({"error": {"code": err.code, "message": err.message}})

    def sitelas_list_sites(self) -> str:
        """List the websites on the Sitelas account: id, subdomain, whether it is
        published, its preview or live URL and plan. Call this first to find the
        site_id the other Sitelas tools need."""
        return self._safe(self._client.list_sites)

    def sitelas_list_templates(self) -> str:
        """List Sitelas website templates (slug, name, category, one-line
        description). Pick the one that best fits the business before creating a
        site."""
        return self._safe(self._client.list_templates)

    def sitelas_create_site(
        self, template: str, name: str, subdomain: Optional[str] = None
    ) -> str:
        """Create a new website on Sitelas from a template, as a draft (not
        published). Returns the site id and its preview URL. To fill it with the
        business's own words, photos and pages, follow up with
        sitelas_ask_assistant.

        Args:
            template: Template slug from sitelas_list_templates.
            name: The business or site name, up to 60 characters.
            subdomain: Optional address: 3-32 of a-z, 0-9 and '-' (name.sitelas.com).
        """
        return self._safe(self._client.create_site, template, name, subdomain)

    def sitelas_ask_assistant(
        self,
        site_id: str,
        instruction: str,
        image_urls: Optional[List[str]] = None,
        request_id: Optional[str] = None,
    ) -> str:
        """Ask the Sitelas website assistant to change a site: copy, pages,
        sections, images, theme, SEO, collections. It does the work and replies
        with what it did and a preview URL. It never publishes: the change waits
        for the owner's approval (awaiting_approval, approve_url). Uses the
        owner's Sitelas AI credits. Can take a few minutes; if it is still
        running it returns status 'working' and an id for sitelas_get_request.
        If it returns status 'unknown', follow its note (resend with the same
        request_id); never start the same change twice.

        Args:
            site_id: The site id from sitelas_list_sites.
            instruction: What to do, in plain words, up to 4000 characters.
            image_urls: Up to 5 public https image URLs it may use.
            request_id: Only to recover a request whose start got no answer: pass
                the request_id that answer gave, with the same site_id,
                instruction and image_urls. Leave empty otherwise.
        """
        return self._safe(
            self._client.ask_assistant,
            site_id,
            instruction,
            image_urls,
            self._wait_seconds,
            request_id,
        )

    def sitelas_get_request(self, request_id: str) -> str:
        """Check an assistant request that came back with status 'working':
        returns its status now, and the reply and preview URL once it is done.

        Args:
            request_id: The id sitelas_ask_assistant returned.
        """
        return self._safe(self._client.get_task, request_id)

    def sitelas_list_submissions(
        self, site_id: str, limit: int = 20, form_type: Optional[str] = None
    ) -> str:
        """Read the newest form submissions (contact, quote and booking requests)
        visitors sent through a Sitelas site.

        Args:
            site_id: The site id from sitelas_list_sites.
            limit: How many, newest first (1-100).
            form_type: Only this kind: contact, quote, booking, ...
        """
        return self._safe(self._client.list_submissions, site_id, limit, form_type)
