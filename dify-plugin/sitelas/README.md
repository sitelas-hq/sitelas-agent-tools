# Sitelas

Give your Dify agent a website skill. Sitelas builds and runs real websites
for small businesses; with this plugin an agent can:

| Tool | What it does |
| --- | --- |
| List sites | The websites on your Sitelas account (id, address, published or not) |
| List templates | The template catalogue, to pick a starting design |
| Create site | A new draft site from a template. Not published |
| Ask the assistant | Change a site in plain words: copy, pages, sections, images, theme, SEO |
| Check a request | The status and reply of a request still running |
| List form submissions | Contact, quote and booking requests visitors sent |

Nothing goes live without you: the assistant's changes wait for your
approval at sitelas.com/assistant, and you get an email with a Publish link.

## Setup

1. Sign up at [sitelas.com](https://sitelas.com).
2. Dashboard → Account → API keys → create a key. Choose **read & write** to
   create and change sites; read only is enough to list sites and read form
   submissions.
3. In Dify, install the Sitelas plugin and paste the key.

## Costs

Reading is free. The assistant runs on your Sitelas AI credits (new accounts
start with free credits). Creating sites follows your Sitelas plan's site
allowance; accounts younger than 3 days create sites at sitelas.com, or from
Claude or ChatGPT.

## Example

An agent with the tools, asked "make a site for Rosa's Bakery in Austin":

1. List templates → picks a food template
2. Create site → gets a preview URL
3. Ask the assistant → "Rewrite it for Rosa's Bakery, a family bakery in
   Austin: opening hours Tue–Sun 7–3, a contact form, warm tone"
4. You approve the change at sitelas.com/assistant and publish

Source: https://github.com/sitelas-hq/sitelas-agent-tools
Support: contact@sitelas.com
