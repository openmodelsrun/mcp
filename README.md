# OpenModels MCP Server Registry

The [OpenModels MCP catalog](https://openmodels.run/mcp) uses this community-maintained registry of Model Context Protocol servers. Each YAML file describes a server’s tools, supported transports, and connection settings.

## Stats

| Metric | Count |
|--------|-------|
| Servers | 252 |
| Tool entries in the catalog | 1,862 |
| Categories | 11 |
| Transport types | 3 (stdio, sse, http-streaming) |

Counts verified on January 2, 2027. [Live statistics](https://api.openmodels.run/api/v1/mcp/stats) · [Browse the catalog](https://openmodels.run/mcp)

## What is this?

This registry catalogs MCP servers that extend AI agents with tools, resources, and prompts. Each server entry includes:

- **Description** — what the server does and what capabilities it exposes
- **Tools** — available tool definitions with input schemas
- **Resources & Prompts** — exposed resources and prompt templates
- **Install config** — how to install and run the server
- **Metadata** — category, tags, transport protocols, author, license

## Directory Structure

```
mcp/
├── servers/                 # One YAML file per MCP server
│   ├── _template.yaml      # Template for contributors
│   ├── altworthy.yaml
│   ├── apimaster-mcp.yaml
│   ├── arxiv.yaml
│   ├── aws-docs.yaml
│   ├── blockvectra.yaml
│   ├── brave-search.yaml
│   ├── byteclear.yaml
│   ├── cloudflare.yaml
│   ├── context7.yaml
│   ├── docsy.yaml
│   ├── docker.yaml
│   ├── elasticsearch.yaml
│   ├── exa.yaml
│   ├── expo.yaml
│   ├── fetch.yaml
│   ├── figma.yaml
│   ├── firecrawl.yaml
│   ├── filesystem.yaml
│   ├── git.yaml
│   ├── github.yaml
│   ├── grafana.yaml
│   ├── huggingface.yaml
│   ├── improvado-mcp.yaml
│   ├── jira.yaml
│   ├── jupyter.yaml
│   ├── kubernetes.yaml
│   ├── linear.yaml
│   ├── maeve-social.yaml
│   ├── memory.yaml
│   ├── mint-free-3d-models.yaml
│   ├── mongodb.yaml
│   ├── neon.yaml
│   ├── notion.yaml
│   ├── perplexity.yaml
│   ├── playwright.yaml
│   ├── postgres.yaml
│   ├── puppeteer.yaml
│   ├── qdrant.yaml
│   ├── redis.yaml
│   ├── sentry.yaml
│   ├── sequential-thinking.yaml
│   ├── slack.yaml
│   ├── sqlite.yaml
│   ├── stripe.yaml
│   ├── supabase.yaml
│   ├── tavily.yaml
│   ├── time.yaml
│   ├── vercel.yaml
│   ├── vscode.yaml
│   ├── xcode.yaml
│   ├── aws.yaml
│   ├── terraform.yaml
│   ├── datadog.yaml
│   ├── posthog.yaml
│   ├── resend.yaml
│   ├── twilio.yaml
│   ├── clickhouse.yaml
│   └── chromadb.yaml
├── categories/
│   └── categories.yaml     # Category definitions
├── schemas/
│   └── server.schema.json  # JSON Schema (Draft 7) for validation
├── validate.py             # Validation script
├── requirements.txt        # Python dependencies (PyYAML, jsonschema)
├── CONTRIBUTING.md          # Contribution guide
├── CHANGELOG.md             # Version history
├── LICENSE                  # MIT
├── README.md                # This file
└── VERSION                  # Registry version
```

## Quick Start

### Browse servers

Visit [openmodels.run/mcp](https://openmodels.run/mcp) to search, filter, and compare MCP servers with a web UI.

Or explore the YAML files directly in the [`servers/`](servers/) directory.

### Install a server

Open a server's page and choose your client to see the connection instructions. For example, [Docsy](https://openmodels.run/mcp/docsy) and [Improvado](https://openmodels.run/mcp/improvado-mcp) use Streamable HTTP and OAuth. For Improvado, use your workspace's sign-in domain and keep the endpoint path.

Try [Mint Free 3D Models](https://openmodels.run/mcp/mint-free-3d-models) over Streamable HTTP without an account or API key. Search for `pine tree` with `search_free_3d_models`, then pass a result’s `slug` to `show_free_3d_model` to open it in the 3D viewer. Mint receives the search terms and model name. [Privacy Policy](https://docs.mint.gg/privacy#mint-in-ai-assistants)

[Altworthy](https://openmodels.run/mcp/altworthy) offers 10 public lookups over Streamable HTTP. You can compare apps and check who owns them without an account or API key. Three more tools require OAuth to submit a product, check its status, or suggest a correction.

[APIMaster MCP](https://openmodels.run/mcp/apimaster-mcp) runs locally over stdio. Its five read-only tools list models and retrieve existing results, task status, and receipts. The OpenModels configuration sets `APIMASTER_ENABLE_GENERATION` to `"0"` to keep paid generation disabled.

[ByteClear](https://openmodels.run/mcp/byteclear) connects to the public catalog at `https://byteclear.dev/mcp` by default. To inspect agent activity, start ByteClear Ledger on Windows x64 and use `http://127.0.0.1:8765/mcp` in an MCP client on the same machine.

### Add a new server

1. Fork this repository
2. Copy `servers/_template.yaml` to `servers/{your-server-id}.yaml`
3. Fill in your server details (see [CONTRIBUTING.md](CONTRIBUTING.md))
4. Validate locally: `python validate.py`
5. Submit a pull request

## Server Format

This abridged [GitHub entry](servers/github.yaml) shows how the [server schema](schemas/server.schema.json) represents remote and local connections.

```yaml
id: github
name: GitHub MCP Server
description: >
  Provides access to the GitHub API through the Model Context Protocol...
author:
  name: GitHub
  github: github
repository: https://github.com/github/github-mcp-server
transport:
  - stdio
  - http-streaming
category: Development
tags:
  - github
  - git
  - version-control
tools:
  - name: get_me
    description: Get details of the authenticated GitHub user.
    input_schema:
      type: object
      properties: {}
install:
  url: https://api.githubcopilot.com/mcp/
  command: docker
  args: ["run", "-i", "--rm", "-e", "GITHUB_PERSONAL_ACCESS_TOKEN", "ghcr.io/github/github-mcp-server:v2.4.2", "stdio"]
env_vars:
  - name: GITHUB_PERSONAL_ACCESS_TOKEN
    description: GitHub personal access token for API authentication
    required: true
license: MIT
version: "2.4.2"
created_at: "2024-11-25T00:00:00.000Z"
updated_at: "2026-12-26T10:56:19.000Z"
```

## Selected servers

See the [`servers/`](servers/) directory for the complete registry.

| Server | Category | Author | Transport |
|--------|----------|--------|-----------|
| [Altworthy](servers/altworthy.yaml) | Research | Robert Keus | http-streaming |
| [APIMaster MCP (local read-only mode)](servers/apimaster-mcp.yaml) | AI | APIMaster | stdio |
| [ArXiv](servers/arxiv.yaml) | Research | Joe Blazick | stdio, http-streaming |
| [AWS Docs](servers/aws-docs.yaml) | Cloud | AWS | stdio |
| [BlockVectra](servers/blockvectra.yaml) | Development | BlockVectra | http-streaming |
| [Brave Search](servers/brave-search.yaml) | Research | Brave | stdio, http-streaming |
| [ByteClear](servers/byteclear.yaml) | Security | ByteClear Labs | http-streaming |
| [Cloudflare](servers/cloudflare.yaml) | Cloud | Cloudflare | stdio |
| [Context7](servers/context7.yaml) | Development | Upstash | stdio, http-streaming |
| [Docsy](servers/docsy.yaml) | Development | getremcp | http-streaming |
| [Docker MCP Gateway](servers/docker.yaml) | DevOps | Docker | stdio |
| [Elasticsearch](servers/elasticsearch.yaml) | Database | Elastic | stdio |
| [Exa](servers/exa.yaml) | Research | Exa | stdio |
| [Expo](servers/expo.yaml) | Development | Expo | http-streaming |
| [Fetch](servers/fetch.yaml) | Development | Anthropic | stdio |
| [Figma](servers/figma.yaml) | Development | Figma | stdio, http-streaming |
| [Firecrawl](servers/firecrawl.yaml) | Research | Mendable | stdio |
| [Filesystem](servers/filesystem.yaml) | Filesystem | Anthropic | stdio |
| [Git](servers/git.yaml) | Development | Anthropic | stdio |
| [GitHub](servers/github.yaml) | Development | GitHub | stdio, http-streaming |
| [Grafana](servers/grafana.yaml) | DevOps | Grafana Labs | stdio, sse |
| [Hugging Face](servers/huggingface.yaml) | AI | Hugging Face | http-streaming, stdio |
| [Improvado MCP](servers/improvado-mcp.yaml) | Productivity | Improvado | http-streaming |
| [Jira (Atlassian)](servers/jira.yaml) | Productivity | Atlassian | http-streaming, stdio |
| [Jupyter](servers/jupyter.yaml) | Development | Datalayer | stdio |
| [Kubernetes](servers/kubernetes.yaml) | DevOps | Marc Nuri | stdio, http-streaming |
| [Linear](servers/linear.yaml) | Productivity | Linear | http-streaming |
| [Maeve Social MCP](servers/maeve-social.yaml) | Productivity | Maeve Social | http-streaming |
| [Memory](servers/memory.yaml) | AI | Anthropic | stdio |
| [Mint Free 3D Models](servers/mint-free-3d-models.yaml) | Development | Mint | http-streaming |
| [MongoDB](servers/mongodb.yaml) | Database | MongoDB | stdio, http-streaming |
| [Neon](servers/neon.yaml) | Database | Neon | http-streaming, stdio |
| [Notion](servers/notion.yaml) | Productivity | Notion | stdio |
| [Perplexity](servers/perplexity.yaml) | Research | Perplexity AI | stdio, http-streaming |
| [Playwright](servers/playwright.yaml) | Browser Automation | Microsoft | stdio |
| [PostgreSQL](servers/postgres.yaml) | Database | Anthropic | stdio |
| [Puppeteer](servers/puppeteer.yaml) | Browser Automation | Anthropic | stdio |
| [Qdrant](servers/qdrant.yaml) | Database | Qdrant | stdio, sse, http-streaming |
| [Redis](servers/redis.yaml) | Database | Anthropic | stdio |
| [Sentry](servers/sentry.yaml) | DevOps | Sentry | stdio |
| [Sequential Thinking](servers/sequential-thinking.yaml) | AI | Anthropic | stdio |
| [Slack](servers/slack.yaml) | Communication | Zencoder | stdio |
| [SQLite](servers/sqlite.yaml) | Database | Anthropic | stdio |
| [Stripe](servers/stripe.yaml) | Development | Stripe | http-streaming |
| [Supabase](servers/supabase.yaml) | Database | Supabase | stdio |
| [Tavily](servers/tavily.yaml) | Research | Tavily | stdio |
| [Time](servers/time.yaml) | Productivity | Anthropic | stdio |
| [Vercel](servers/vercel.yaml) | DevOps | Vercel | http-streaming |
| [VSCode](servers/vscode.yaml) | Development | acomagu | stdio |
| [Xcode](servers/xcode.yaml) | Development | Apple | stdio |
| [AWS](servers/aws.yaml) | Cloud | AWS Labs | stdio |
| [ChromaDB](servers/chromadb.yaml) | Database | Chroma | stdio |
| [ClickHouse](servers/clickhouse.yaml) | Database | ClickHouse | stdio |
| [Datadog](servers/datadog.yaml) | DevOps | Datadog | http-streaming |
| [PostHog](servers/posthog.yaml) | Productivity | PostHog | http-streaming |
| [Resend](servers/resend.yaml) | Communication | Resend | stdio |
| [Terraform](servers/terraform.yaml) | Cloud | HashiCorp | stdio |
| [Twilio](servers/twilio.yaml) | Communication | Twilio | stdio |

## Categories

| Category | Description |
|----------|-------------|
| Development | Code generation, testing, debugging, and software development tools |
| Productivity | Task management, note-taking, workflow automation |
| Database | Database querying, schema management, and data manipulation |
| DevOps | CI/CD, infrastructure management, monitoring |
| AI | Machine learning, model management, and AI utilities |
| Research | Web search, knowledge retrieval, and information gathering |
| Browser Automation | Web scraping, browser control, and automated testing |
| Communication | Messaging, email, notifications, and collaboration |
| Filesystem | File operations, directory management, and local storage |
| Cloud | Cloud provider APIs, serverless functions, and cloud storage |
| Security | Authentication, encryption, and vulnerability scanning |

## Validation

Run the validator from the repository root before opening a pull request.

```bash
pip install -r requirements.txt
python validate.py
```

The validator checks the following items.
- YAML syntax
- Schema conformance (required fields, types, enums, patterns)
- No duplicate IDs across all server definitions
- Filename matches the `id` field

## Weekly freshness report

[Catalog freshness](https://github.com/openmodelsrun/mcp/actions/workflows/freshness.yml) runs Mondays at 05:17 UTC. Select **Run workflow** for a manual run, or run `python freshness.py` after installing the validation requirements. The report uses the same server files as the validator.

- The job compares installed package pins and catalog versions with npm, PyPI and selected GitHub releases. For mapped hosted services it checks MCP Registry identifiers against their exact endpoint. A different version is a review signal. A package, a hosted deployment and its SDK can have separate release histories.
- The public endpoints in `PUBLIC` receive only `initialize`, `notifications/initialized` and paginated `tools/list` requests. Tool names and input constraints are compared independently of descriptive wording. For other servers, maintainers review tools manually when the upstream release or configuration changes. Never supply service credentials to this job.
- Open the job summary for warnings. Download `mcp-freshness` for per-card results in `freshness.json`, including added and removed tools and changed schemas. Artifacts are kept for 30 days. The report only flags changes for editorial review. A run fails when no versions or tool lists can be compared, or more than 20% of all sources are unavailable.

### Reading a card

The version normally identifies the installable release. For public remote servers it can identify the live service. A hosted service may have no public version. A local proxy has its own release cycle. Tools reflect the documented profile, for example read-only MongoDB and Supabase, or the guest Hugging Face session. Credentials, feature flags and enabled tool groups can change the list. For documentation-only examples, check the connected server for parameter constraints.

## Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for the full guide.

**Quick steps:**

1. Fork this repository
2. Copy `servers/_template.yaml` and fill in your server details
3. Run validation: `python validate.py`
4. Submit a pull request

## Integration with OpenModels

- Browse, filter, and compare servers in the [MCP catalog](https://openmodels.run/mcp).
- Query the [server list in the public API](https://api.openmodels.run/api/v1/mcp/servers).
- Check each server’s setup for Claude Code, Claude Desktop, Cursor, Windsurf, Gemini CLI, Kiro, and VS Code. The available options depend on the transport and client.

## License

MIT
