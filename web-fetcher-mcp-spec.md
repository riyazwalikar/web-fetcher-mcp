# Spec: Python MCP Server for Fetching Web Content by URL

## Objective

Create a **Python-based MCP server** that can be used with **Claude Desktop**, **Cursor**, **VS Code**, and other MCP-compatible agents.

The server must expose a simple MCP tool that fetches the web content of a provided URL using a configured User-Agent.

The server must run over **stdio transport**.

MCP local servers are commonly configured as local processes launched by MCP clients. Claude Desktop uses `claude_desktop_config.json` for local MCP server configuration. VS Code supports MCP configuration through `mcp.json`, including workspace and user-profile configurations.

---

## Fixed Requirements

### Runtime

Use:

```text
Python
```

### MCP Transport

Use:

```text
stdio
```

No HTTP, SSE, or Streamable HTTP transport is required.

### Core Tool

Expose one MCP tool:

```text
fetch_url
```

### Tool Purpose

Fetch the content of a supplied HTTP or HTTPS URL and return it to the MCP client.

### Required User-Agent

The HTTP request must use this User-Agent, supplied via configuration:

```text
Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0
```

---

## MCP Tool Definition

### Tool Name

```text
fetch_url
```

### Tool Description

Fetches the web content of a provided URL using the configured User-Agent.

### Input Schema

```json
{
  "type": "object",
  "properties": {
    "url": {
      "type": "string",
      "description": "The HTTP or HTTPS URL to fetch."
    }
  },
  "required": ["url"]
}
```

### Example Input

```json
{
  "url": "https://example.com"
}
```

---

## Output Format

The tool should return structured JSON-like content to the MCP client.

### Successful Text Response Example

```json
{
  "url": "https://example.com",
  "final_url": "https://example.com",
  "status": 200,
  "content_type": "text/html; charset=UTF-8",
  "content": "<!doctype html>..."
}
```

### Successful JSON Response Example

```json
{
  "url": "https://api.example.com/data",
  "final_url": "https://api.example.com/data",
  "status": 200,
  "content_type": "application/json",
  "content": "{\"hello\":\"world\"}"
}
```

### PDF Response Handling

The server must support PDF responses.

**[QUESTION]** For PDF files, should the server:

1. Return the raw PDF as base64?
2. Extract and return text from the PDF?
3. Save the PDF to a temporary file and return the path?
4. Return PDF metadata only?
5. Support both base64 and extracted text?

Do not implement PDF handling until this is clarified.

---

## Configuration

The User-Agent must be configurable.

### Required Environment Variable

```bash
USER_AGENT="Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
```

**[QUESTION]** Should configuration be environment-variable-only, or should it also support a config file?

Suggested simple approach:

```text
Environment variables only
```

But do not assume unless confirmed.

### Startup Behavior

If `USER_AGENT` is missing:

```json
{
  "error": "USER_AGENT environment variable is required"
}
```

The server should fail fast at startup.

---

## URL Validation

Only these schemes are allowed:

```text
http
https
```

Reject all other schemes, including:

```text
file
ftp
gopher
dict
ldap
data
javascript
mailto
```

### Invalid URL Error Example

```json
{
  "error": "Invalid URL. Only http and https URLs are allowed."
}
```

---

## Redirect Handling

Redirects must be followed automatically.

**[QUESTION]** What maximum redirect count should be used?

A redirect limit is still needed to avoid infinite redirect loops.

Possible values:

```text
5
10
20
```

Do not implement an unlimited redirect chain.

The response must include both the original URL and the final URL.

Example:

```json
{
  "url": "http://example.com",
  "final_url": "https://example.com",
  "status": 200,
  "content_type": "text/html",
  "content": "..."
}
```

---

## Supported Content Types

The server must return:

1. All text-like content.
2. PDF files.

### Text-like Content Types

Return the response body as text for:

```text
text/*
application/json
application/xml
application/xhtml+xml
application/javascript
application/rss+xml
application/atom+xml
application/yaml
application/x-yaml
```

### PDF Content Type

Support:

```text
application/pdf
```

**[QUESTION]** Confirm desired PDF return behavior:

```text
base64, extracted text, temporary file path, metadata only, or multiple modes
```

---

## Unsupported Content Types

For unsupported binary content, return metadata but not the body.

Example:

```json
{
  "url": "https://example.com/image.png",
  "final_url": "https://example.com/image.png",
  "status": 200,
  "content_type": "image/png",
  "error": "Unsupported binary content type. Body not returned."
}
```

---

## HTTP Method

Only support:

```text
GET
```

Do not support:

```text
POST
PUT
PATCH
DELETE
OPTIONS
custom methods
```

---

## HTTP Headers

The server must always send:

```http
User-Agent: <configured USER_AGENT>
```

**[QUESTION]** Should the request also include browser-like headers?

Possible additional headers:

```http
Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8
Accept-Language: en-US,en;q=0.5
Connection: close
```

Do not add these unless confirmed.

---

## Timeout

**[QUESTION]** What request timeout should be used?

Possible config:

```bash
FETCH_TIMEOUT_SECONDS=30
```

Do not hardcode timeout without confirmation.

---

## Response Size Limit

**[QUESTION]** What maximum response size should be allowed?

This is especially important for PDFs.

Possible config:

```bash
MAX_RESPONSE_BYTES=5242880
```

Equivalent to:

```text
5 MB
```

Do not implement unlimited response reads.

---

## Error Handling

The server must return clear structured errors for:

```text
invalid URL
unsupported URL scheme
DNS failure
connection timeout
TLS certificate error
too many redirects
response too large
unsupported content type
non-2xx HTTP status
PDF handling failure
```

### Non-2xx Responses

**[QUESTION]** Should non-2xx responses still return the body if the body is text-like?

Example:

```json
{
  "url": "https://example.com/not-found",
  "final_url": "https://example.com/not-found",
  "status": 404,
  "content_type": "text/html",
  "content": "<html>Not found</html>"
}
```

---

## Security Requirements

The server fetches arbitrary URLs, so it can be used as an SSRF-capable component.

**[QUESTION]** Should private/internal IP ranges be blocked?

Private/internal ranges include:

```text
127.0.0.0/8
10.0.0.0/8
172.16.0.0/12
192.168.0.0/16
169.254.0.0/16
::1
fc00::/7
fe80::/10
```

Possible config:

```bash
BLOCK_PRIVATE_IPS=true
```

or:

```bash
BLOCK_PRIVATE_IPS=false
```

Do not assume either behavior.

---

## Logging

The server should log operational errors to stderr.

Do not log full response bodies.

**[QUESTION]** Should successful fetches be logged?

Possible behavior:

```text
Only log startup errors and fetch errors.
```

---

## Recommended Python Project Structure

```text
web-fetcher-mcp/
  pyproject.toml
  README.md
  src/
    web_fetcher_mcp/
      __init__.py
      server.py
      config.py
      fetcher.py
      validation.py
      pdf_handler.py
  tests/
    test_validation.py
    test_fetcher.py
    test_pdf_handler.py
```

---

## Suggested Python Dependencies

**[QUESTION]** Confirm whether external dependencies are acceptable.

Suggested dependencies:

```text
mcp
httpx
pydantic
```

Optional PDF dependencies depending on PDF behavior:

```text
pypdf
```

or:

```text
pdfplumber
```

Do not add PDF parsing dependencies until PDF behavior is clarified.

---

## Suggested Build / Run Commands

Using `uv`:

```bash
uv sync
uv run web-fetcher-mcp
```

Using standard Python:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
python -m web_fetcher_mcp.server
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
python -m web_fetcher_mcp.server
```

**[QUESTION]** Should the project prefer `uv`, `pip`, or support both?

---

## Claude Desktop Configuration

Claude Desktop local MCP config is stored in `claude_desktop_config.json`. Restart Claude Desktop after editing the config.

### macOS Config Path

```text
~/Library/Application Support/Claude/claude_desktop_config.json
```

### Windows Config Path

```text
%APPDATA%\Claude\claude_desktop_config.json
```

### Linux Config Path

Claude Desktop Linux support may vary by distribution/package.

Use if available:

```text
~/.config/Claude/claude_desktop_config.json
```

**[QUESTION]** Should Linux Claude Desktop instructions be included as best-effort/community-style instructions, or omitted if not officially supported in your target environment?

### Claude Desktop Config Example

```json
{
  "mcpServers": {
    "web-fetcher": {
      "command": "/absolute/path/to/web-fetcher-mcp/.venv/bin/python",
      "args": [
        "-m",
        "web_fetcher_mcp.server"
      ],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

### Windows Claude Desktop Config Example

```json
{
  "mcpServers": {
    "web-fetcher": {
      "command": "C:\\absolute\\path\\to\\web-fetcher-mcp\\.venv\\Scripts\\python.exe",
      "args": [
        "-m",
        "web_fetcher_mcp.server"
      ],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

---

## Cursor Configuration

Cursor supports MCP server configuration through MCP settings and MCP JSON configuration.

### Cursor Project Config Path

```text
.cursor/mcp.json
```

### Cursor Global Config Path

```text
~/.cursor/mcp.json
```

### Cursor Config Example

```json
{
  "mcpServers": {
    "web-fetcher": {
      "command": "/absolute/path/to/web-fetcher-mcp/.venv/bin/python",
      "args": [
        "-m",
        "web_fetcher_mcp.server"
      ],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

### Windows Cursor Config Example

```json
{
  "mcpServers": {
    "web-fetcher": {
      "command": "C:\\absolute\\path\\to\\web-fetcher-mcp\\.venv\\Scripts\\python.exe",
      "args": [
        "-m",
        "web_fetcher_mcp.server"
      ],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

---

## VS Code Configuration

VS Code supports MCP configuration through `mcp.json`. It supports workspace-level `.vscode/mcp.json` and user-profile MCP configuration via the **MCP: Open User Configuration** command. VS Code's MCP schema uses a top-level `servers` object rather than Claude Desktop's `mcpServers` object.

### VS Code Workspace Config Path

```text
.vscode/mcp.json
```

### VS Code User Config

Use Command Palette:

```text
MCP: Open User Configuration
```

### VS Code Config Example

```json
{
  "servers": {
    "web-fetcher": {
      "type": "stdio",
      "command": "/absolute/path/to/web-fetcher-mcp/.venv/bin/python",
      "args": [
        "-m",
        "web_fetcher_mcp.server"
      ],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

### Windows VS Code Config Example

```json
{
  "servers": {
    "web-fetcher": {
      "type": "stdio",
      "command": "C:\\absolute\\path\\to\\web-fetcher-mcp\\.venv\\Scripts\\python.exe",
      "args": [
        "-m",
        "web_fetcher_mcp.server"
      ],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

---

## Tests

Claude Code should create automated tests for:

```text
valid HTTP URL
valid HTTPS URL
invalid URL
unsupported URL scheme
User-Agent header is sent
redirects are followed
redirect loop / too many redirects
timeout handling
text/html response
application/json response
application/pdf response
unsupported binary response
response size limit
non-2xx HTTP response behavior
missing USER_AGENT config
```

---

## README Requirements

The README must include:

```text
project overview
requirements
installation instructions
virtual environment setup
configuration options
Claude Desktop setup for macOS, Windows, Linux
Cursor setup
VS Code setup
example tool invocation
supported content types
PDF behavior
security considerations
troubleshooting
```

---

## Acceptance Criteria

The implementation is complete when:

1. The server is implemented in Python.
2. The server runs over stdio.
3. The server exposes a `fetch_url` MCP tool.
4. The tool accepts a URL.
5. The tool only accepts HTTP and HTTPS URLs.
6. The tool fetches the URL using the configured User-Agent.
7. Redirects are followed automatically.
8. Text-like responses are returned as text.
9. PDF responses are supported according to the clarified PDF behavior.
10. Unsupported binary responses are not returned as body content.
11. Claude Desktop can load the MCP server.
12. Cursor can load the MCP server.
13. VS Code can load the MCP server.
14. Invalid input and network failures return structured errors.
15. Tests are included.
16. README includes setup instructions for macOS, Windows, Linux, Claude Desktop, Cursor, and VS Code.

---

## Remaining Questions Before Claude Code Starts

Please answer these to avoid implementation assumptions:

1. For PDFs, should the server return base64, extracted text, a temporary file path, metadata only, or multiple modes?
2. Should config be environment-variable-only, or should a config file also be supported?
3. What maximum redirect count should be used?
4. Should browser-like headers be sent in addition to User-Agent?
5. What request timeout should be used?
6. What maximum response size should be used, especially for PDFs?
7. Should non-2xx responses return the response body?
8. Should private/internal IP ranges be blocked?
9. Should successful fetches be logged?
10. Should the project use `uv`, `pip`, or support both?
11. Are external Python dependencies acceptable?
12. Should Linux Claude Desktop instructions be included as best-effort instructions?
