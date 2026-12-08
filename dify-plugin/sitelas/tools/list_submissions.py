from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools.common import run


def _limit(value: Any) -> int:
    try:
        return int(value or 20)
    except (TypeError, ValueError):
        return 20


class ListSubmissionsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        def p(key: str) -> Any:
            value = tool_parameters.get(key)
            return value.strip() if isinstance(value, str) else value

        yield self.create_json_message(run(self, lambda sitelas: sitelas.list_submissions(p('site_id'), _limit(p('limit')), p('form_type') or None)))
