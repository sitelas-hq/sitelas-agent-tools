# llama-index-tools-sitelas

Sitelas tools for LlamaIndex agents: build, change and run real websites.
[Sitelas](https://sitelas.com) is the website builder for AI agents.

```bash
pip install llama-index-tools-sitelas
export SITELAS_API_KEY=stl_pat_...   # sitelas.com → Dashboard → Account → API keys
```

```python
from llama_index.core.agent.workflow import FunctionAgent
from llama_index.llms.anthropic import Anthropic
from llama_index.tools.sitelas import SitelasToolSpec

agent = FunctionAgent(
    tools=SitelasToolSpec().to_tool_list(),
    llm=Anthropic(model="claude-sonnet-5-5"),
)
await agent.run(
    "Make a site for Rosa's Bakery in Austin: opening hours Tue-Sun 7-3 and a contact form."
)
```

## Tools

| Tool | What it does |
| --- | --- |
| `sitelas_list_sites` | The websites on your account |
| `sitelas_list_templates` | The template catalogue |
| `sitelas_create_site` | A new draft site from a template. Not published |
| `sitelas_ask_assistant` | Change a site in plain words: copy, pages, sections, images, theme, SEO |
| `sitelas_get_request` | The status and reply of an assistant request still running |
| `sitelas_list_submissions` | Contact, quote and booking requests visitors sent |

Each tool returns JSON. API errors come back as `{"error": {"code", "message"}}`
so the agent can read them and adjust, instead of an exception.

Creating a site or asking the assistant needs a key with read & write
permission. The assistant never publishes: its changes wait for the owner's
approval at sitelas.com/assistant. It runs on the owner's Sitelas AI credits.

MIT licensed. Source: https://github.com/sitelas-hq/sitelas-agent-tools
