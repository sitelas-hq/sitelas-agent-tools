# langchain-sitelas

Sitelas tools for LangChain and LangGraph agents: build, change and run real
websites. [Sitelas](https://sitelas.com) is the website builder for AI agents.

```bash
pip install langchain-sitelas
export SITELAS_API_KEY=stl_pat_...   # sitelas.com → Dashboard → Account → API keys
```

```python
from langchain.agents import create_agent
from langchain_sitelas import SitelasToolkit

agent = create_agent("anthropic:claude-sonnet-5-5", tools=SitelasToolkit().get_tools())
agent.invoke({"messages": [{"role": "user", "content":
    "Make a site for Rosa's Bakery in Austin: opening hours Tue-Sun 7-3 and a contact form."}]})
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

The assistant never publishes: its changes wait for the owner's approval at
sitelas.com/assistant. It runs on the owner's Sitelas AI credits.

Use one tool on its own:

```python
from langchain_sitelas import SitelasListSites
print(SitelasListSites().invoke({}))
```

MIT licensed. Source: https://github.com/sitelas-hq/sitelas-agent-tools
