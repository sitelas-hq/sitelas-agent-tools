# Sitelas tools for AI agents

Give your agent a website skill. [Sitelas](https://sitelas.com) builds and
runs real websites for small businesses; these packages let an agent create a
site, change it in plain words and read the requests visitors send.

| Framework | Package | Folder |
| --- | --- | --- |
| LangChain / LangGraph | `pip install langchain-sitelas` | [`langchain-sitelas/`](langchain-sitelas) |
| LlamaIndex | `pip install llama-index-tools-sitelas` | [`llama-index-tools-sitelas/`](llama-index-tools-sitelas) |
| Dify | Sitelas plugin in the Dify Marketplace | [`dify-plugin/`](dify-plugin) |
| CrewAI | `crewai_tools` (Sitelas tools) | [`crewai/`](crewai) |
| Gemini CLI | `gemini extensions install https://github.com/sitelas-hq/sitelas-gemini-extension` | [sitelas-gemini-extension](https://github.com/sitelas-hq/sitelas-gemini-extension) |
| Any MCP client | `https://sitelas.com/api/mcp` | — |
| Any A2A agent | Agent Card at `https://sitelas.com/.well-known/agent-card.json` | — |

## The tools

| Tool | What it does |
| --- | --- |
| list sites | The websites on your account |
| list templates | The template catalogue |
| create site | A new draft site from a template. Not published |
| ask assistant | Change a site in plain words: copy, pages, sections, images, theme, SEO |
| get request | The status and reply of an assistant request still running |
| list submissions | Contact, quote and booking requests visitors sent |

Nothing goes live without the owner: the assistant's changes wait for
approval at sitelas.com/assistant.

## API key

sitelas.com → Dashboard → Account → API keys. Read & write to create and
change sites; read only is enough to list sites and read submissions. Set it
as `SITELAS_API_KEY`.

## MCP instead

Agents that speak MCP can connect to `https://sitelas.com/api/mcp` directly
(OAuth, or the API key as a Bearer token) for the full tool set.

MIT licensed. Support: contact@sitelas.com
