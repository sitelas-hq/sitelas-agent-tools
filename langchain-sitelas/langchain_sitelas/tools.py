"""LangChain tools for Sitelas: build, change and run real websites."""

from __future__ import annotations

import json
from typing import Any, List, Optional, Type

from langchain_core.tools import BaseTool, BaseToolkit
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from langchain_sitelas.client import SitelasClient, SitelasError

USER_AGENT = "langchain-sitelas/0.1.2"


def _secret(value: Optional[SecretStr]) -> Optional[str]:
    return value.get_secret_value() if value is not None else None


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


class _SitelasTool(BaseTool):
    """Shared plumbing: one client, API errors returned as text the model can read."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    client: Optional[SitelasClient] = Field(default=None, exclude=True, repr=False)
    api_key: Optional[SecretStr] = Field(default=None, exclude=True, repr=False)
    base_url: Optional[str] = None

    def _client(self) -> SitelasClient:
        if self.client is None:
            self.client = SitelasClient(
                api_key=_secret(self.api_key),
                base_url=self.base_url,
                user_agent=USER_AGENT,
            )
        return self.client

    def _safe(self, fn: Any, *args: Any, **kwargs: Any) -> str:
        try:
            return _json(fn(*args, **kwargs))
        except SitelasError as err:
            return _json({"error": {"code": err.code, "message": err.message}})


class _NoInput(BaseModel):
    pass


class SitelasListSites(_SitelasTool):
    name: str = "sitelas_list_sites"
    description: str = (
        "List the websites on the Sitelas account: id, subdomain, whether it is "
        "published, its preview or live URL and plan. Call this first to find "
        "the site_id the other Sitelas tools need."
    )
    args_schema: Type[BaseModel] = _NoInput

    def _run(self, **_: Any) -> str:
        return self._safe(self._client().list_sites)


class SitelasListTemplates(_SitelasTool):
    name: str = "sitelas_list_templates"
    description: str = (
        "List Sitelas website templates (slug, name, category, one-line "
        "description). Pick the one that best fits the business before "
        "creating a site."
    )
    args_schema: Type[BaseModel] = _NoInput

    def _run(self, **_: Any) -> str:
        return self._safe(self._client().list_templates)


class _CreateSiteInput(BaseModel):
    template: str = Field(description="Template slug from sitelas_list_templates.")
    name: str = Field(description="The business or site name, up to 60 characters.")
    subdomain: Optional[str] = Field(
        default=None,
        description="Optional address: 3-32 of a-z, 0-9 and '-' (name.sitelas.com).",
    )


class SitelasCreateSite(_SitelasTool):
    name: str = "sitelas_create_site"
    description: str = (
        "Create a new website on Sitelas from a template, as a draft (not "
        "published). Returns the site id and its preview URL. To fill it with "
        "the business's own words, photos and pages, follow up with "
        "sitelas_ask_assistant."
    )
    args_schema: Type[BaseModel] = _CreateSiteInput

    def _run(self, template: str, name: str, subdomain: Optional[str] = None) -> str:
        return self._safe(self._client().create_site, template, name, subdomain)


class _AskInput(BaseModel):
    site_id: str = Field(description="The site id from sitelas_list_sites.")
    instruction: str = Field(
        description=(
            "What to do, in plain words, up to 4000 characters: e.g. 'Rewrite the "
            "home page for a family bakery in Austin, add an opening-hours "
            "section and a contact form.'"
        )
    )
    image_urls: Optional[List[str]] = Field(
        default=None, description="Up to 5 public https image URLs it may use."
    )
    request_id: Optional[str] = Field(
        default=None,
        description=(
            "Only to recover a request whose start got no answer: pass the request_id that answer gave, with"
            " the same site_id, instruction and image_urls. Leave empty otherwise."
        ),
    )


class SitelasAskAssistant(_SitelasTool):
    name: str = "sitelas_ask_assistant"
    description: str = (
        "Ask the Sitelas website assistant to change a site: copy, pages, "
        "sections, images, theme, SEO, collections. It does the work and "
        "replies with what it did and a preview URL. It never publishes: the "
        "change waits for the owner's approval (awaiting_approval, "
        "approve_url). Uses the owner's Sitelas AI credits. Can take a few "
        "minutes; if it is still running it returns status 'working' and an id "
        "for sitelas_get_request. If it returns status 'unknown', follow its note (resend with the "
        "same request_id); never start the same change twice."
    )
    args_schema: Type[BaseModel] = _AskInput
    wait_seconds: int = 600

    def _run(
        self,
        site_id: str,
        instruction: str,
        image_urls: Optional[List[str]] = None,
        request_id: Optional[str] = None,
    ) -> str:
        return self._safe(
            self._client().ask_assistant,
            site_id,
            instruction,
            image_urls,
            self.wait_seconds,
            request_id,
        )


class _GetRequestInput(BaseModel):
    request_id: str = Field(description="The id sitelas_ask_assistant returned.")


class SitelasGetRequest(_SitelasTool):
    name: str = "sitelas_get_request"
    description: str = (
        "Check an assistant request that came back with status 'working': "
        "returns its status now, and the reply and preview URL once it is done."
    )
    args_schema: Type[BaseModel] = _GetRequestInput

    def _run(self, request_id: str) -> str:
        return self._safe(self._client().get_task, request_id)


class _SubmissionsInput(BaseModel):
    site_id: str = Field(description="The site id from sitelas_list_sites.")
    limit: int = Field(default=20, description="How many, newest first (1-100).")
    form_type: Optional[str] = Field(
        default=None, description="Only this kind: contact, quote, booking, ..."
    )


class SitelasListSubmissions(_SitelasTool):
    name: str = "sitelas_list_submissions"
    description: str = (
        "Read the newest form submissions (contact, quote and booking requests) "
        "visitors sent through a Sitelas site."
    )
    args_schema: Type[BaseModel] = _SubmissionsInput

    def _run(self, site_id: str, limit: int = 20, form_type: Optional[str] = None) -> str:
        return self._safe(self._client().list_submissions, site_id, limit, form_type)


class SitelasToolkit(BaseToolkit):
    """All Sitelas tools, sharing one API key.

    Reads the key from ``SITELAS_API_KEY`` unless ``api_key`` is given.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    api_key: Optional[SecretStr] = Field(default=None, exclude=True, repr=False)
    base_url: Optional[str] = None
    client: Optional[SitelasClient] = Field(default=None, exclude=True, repr=False)

    def get_tools(self) -> List[BaseTool]:
        client = self.client or SitelasClient(
            api_key=_secret(self.api_key),
            base_url=self.base_url,
            user_agent=USER_AGENT,
        )
        return [
            SitelasListSites(client=client),
            SitelasListTemplates(client=client),
            SitelasCreateSite(client=client),
            SitelasAskAssistant(client=client),
            SitelasGetRequest(client=client),
            SitelasListSubmissions(client=client),
        ]
