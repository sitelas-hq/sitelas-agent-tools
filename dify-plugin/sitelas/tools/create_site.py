from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.common import run


class CreateSiteTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        def p(key: str) -> Any:
            value = tool_parameters.get(key)
            return value.strip() if isinstance(value, str) else value

        yield self.create_json_message(run(self, lambda sitelas: sitelas.create_site(p('template'), p('name'), p('subdomain') or None)))
