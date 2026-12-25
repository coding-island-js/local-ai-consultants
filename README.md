# AI Agent Cost Checker and AI Payback Finder (MCP servers)

Two free, read-only MCP servers for Claude, Grok Build, Cursor and other MCP clients. No login, no API key.

| Server | URL | Tools |
|---|---|---|
| AI Agent Cost Checker | `https://aiconsultants.withmagic.ai/mcp` | `estimate_ai_cost`, `find_ai_consultants`, `list_cities`, `ai_consultant_facts` |
| AI Payback Finder | `https://aiconsultants.withmagic.ai/payback/mcp` | `find_ai_payback` |

What they answer: what AI work usually costs (AI phone agents, chatbots, workflow automation, custom AI agents, assessments, training), whether a quote is in the usual range, how long an AI fix takes to pay for itself, and which checked AI consultants work in a US city. Every answer links the page its numbers come from. Prices are a rough guide from posted prices, not what clients paid.

Add to an MCP client with `.mcp.json` in this repo, or point the client at either URL (Streamable HTTP).

Pages: [AI Agent Cost Checker](https://aiconsultants.withmagic.ai/ai-agent-cost-checker/) · [AI Payback Finder](https://aiconsultants.withmagic.ai/ai-payback-finder/) · [AI consultants directory](https://aiconsultants.withmagic.ai/)

Server code: `src/mcp.js` (Cloudflare Worker handler). License: MIT. Built by Raj Lakhani.
