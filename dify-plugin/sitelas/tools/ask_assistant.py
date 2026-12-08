from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.common import run


class AskAssistantTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        def p(key: str) -> Any:
            value = tool_parameters.get(key)
            return value.strip() if isinstance(value, str) else value

        yield self.create_json_message(run(self, lambda sitelas: sitelas.ask_assistant(p('site_id'), p('instruction'), [u.strip() for u in (p('image_urls') or '').split(',') if u.strip()] or None, wait_seconds=85, request_id=p('request_id') or None)))
