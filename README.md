# web-fetcher-mcp

MCP server for fetching web content by URL. Exposes a `fetch_url` tool over stdio transport.

## Overview

- **Runtime:** Python 3.10+
- **Transport:** stdio
- **Tool:** `fetch_url` — fetches HTTP/HTTPS URLs, returns content or saves to disk
- **MCP Clients:** Claude Desktop, Cursor, VS Code

## Motivation

Many sites — for example [`medium.com`](https://medium.com/robots.txt) — use `robots.txt` to block AI agents and crawlers. When using tools like Claude Desktop, the default user agent gets blocked, preventing you from reading perfectly public content like technical blog posts or documentation.

This MCP server lets you fetch pages with a configurable User-Agent, so you can read any publicly accessible web content through your MCP client without hitting anti-bot restrictions.

## Requirements

- Python 3.10 or later
- `uv` (recommended) or `pip`

## Installation

### Using uv (recommended)

```bash
git clone https://github.com/riyazwalikar/web-fetcher-mcp.git web-fetcher-mcp
cd web-fetcher-mcp
uv sync
```

### Using pip + venv

**macOS / Linux:**

```bash
git clone https://github.com/riyazwalikar/web-fetcher-mcp.git web-fetcher-mcp
cd web-fetcher-mcp
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

**Windows (PowerShell):**

```powershell
git clone https://github.com/riyazwalikar/web-fetcher-mcp.git web-fetcher-mcp
cd web-fetcher-mcp
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -e .
```

> **Note:** On Windows, the venv directory is named `venv` (no leading dot) to avoid issues with hidden folders. Use `.\venv\Scripts\Activate.ps1` in PowerShell to activate it. For Command Prompt, use `venv\Scripts\activate.bat`.
>
> If you get a script execution error in PowerShell, run this first:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

## Configuration

All configuration via environment variables:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `USER_AGENT` | **Yes** | — | User-Agent header for HTTP requests |
| `FETCH_TIMEOUT_SECONDS` | No | `30` | Request timeout in seconds |
| `MAX_RESPONSE_BYTES` | No | `5242880` | Maximum response size (5 MB) |
| `BLOCK_PRIVATE_IPS` | No | `false` | Block private/internal IP ranges |

## Supported Content Types

### Returned as text
- `text/*` (all text types)
- `application/json`
- `application/xml`, `application/xhtml+xml`
- `application/javascript`
- `application/rss+xml`, `application/atom+xml`
- `application/yaml`, `application/x-yaml`

### Saved to disk
- `application/pdf` — requires `download_path` parameter

### Rejected (metadata only)
- All other binary content types (images, videos, archives, etc.)

## Tool: `fetch_url`

### Input

```json
{
  "url": "https://example.com",
  "download_path": "/optional/path/for/pdf/output.pdf"
}
```

- `url` (required): The HTTP or HTTPS URL to fetch
- `download_path` (optional): File path for saving PDF content. Required when fetching PDFs.

### Output (text content)

```json
{
  "url": "https://example.com",
  "final_url": "https://example.com",
  "status": 200,
  "content_type": "text/html; charset=UTF-8",
  "content": "<!doctype html>..."
}
```

### Output (PDF saved)

```json
{
  "url": "https://example.com/doc.pdf",
  "final_url": "https://example.com/doc.pdf",
  "status": 200,
  "content_type": "application/pdf",
  "saved_path": "/Users/.../doc.pdf",
  "size_bytes": 123456
}
```

### Output (unsupported binary)

```json
{
  "url": "https://example.com/image.png",
  "final_url": "https://example.com/image.png",
  "status": 200,
  "content_type": "image/png",
  "error": "Unsupported binary content type. Body not returned."
}
```

### Output (error)

```json
{
  "url": "https://invalid.example.com",
  "error": "Connection failed: ..."
}
```

## Redirect Handling

Redirects are followed automatically. Maximum 10 redirects. Both `url` (original) and `final_url` are returned.

## PDF Behavior

When fetching a PDF (`application/pdf`), you must provide a `download_path`. The server saves the PDF to that path and returns the saved path and file size in bytes.

## Security

- **Private IP blocking:** Disabled by default. Set `BLOCK_PRIVATE_IPS=true` to block requests to private/internal IP ranges (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `::1`, `fc00::/7`, `fe80::/10`).
- Only `http` and `https` schemes are allowed.
- Response size is capped (default 5 MB).
- SSRF warning: This server fetches arbitrary URLs. If exposed, it could be used for SSRF. Enable `BLOCK_PRIVATE_IPS=true` in untrusted environments.

## Claude Desktop Setup

### macOS

Edit `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "web-fetcher": {
      "command": "/absolute/path/to/web-fetcher-mcp/.venv/bin/python",
      "args": ["-m", "web_fetcher_mcp.server"],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

### Windows

Edit `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "web-fetcher": {
      "command": "C:\\absolute\\path\\to\\web-fetcher-mcp\\venv\\Scripts\\python.exe",
      "args": ["-m", "web_fetcher_mcp.server"],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

### Linux (best-effort)

Edit `~/.config/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "web-fetcher": {
      "command": "/absolute/path/to/web-fetcher-mcp/.venv/bin/python",
      "args": ["-m", "web_fetcher_mcp.server"],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

Restart Claude Desktop after editing the config.

## Cursor Setup

### Project-level

Edit `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "web-fetcher": {
      "command": "/absolute/path/to/web-fetcher-mcp/.venv/bin/python",
      "args": ["-m", "web_fetcher_mcp.server"],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

### Global

Edit `~/.cursor/mcp.json` with the same structure.

## VS Code Setup

### Workspace-level

Edit `.vscode/mcp.json`:

```json
{
  "servers": {
    "web-fetcher": {
      "type": "stdio",
      "command": "/absolute/path/to/web-fetcher-mcp/.venv/bin/python",
      "args": ["-m", "web_fetcher_mcp.server"],
      "env": {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.7; rv:151.0) Gecko/20100101 Firefox/151.0"
      }
    }
  }
}
```

### User-level

Use Command Palette → **MCP: Open User Configuration**, then add the server under `"servers"`.

## Running Tests

```bash
uv run pytest tests/
```

Or with pip:

**macOS / Linux:**
```bash
source .venv/bin/activate
pytest tests/
```

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
pytest tests/
```

## Troubleshooting

**Server fails to start:**
- Ensure `USER_AGENT` environment variable is set
- Check Python version is 3.10+

**Tool not appearing in Claude Desktop:**
- Verify command path in config is absolute
- Restart Claude Desktop after config changes
- Check Claude Desktop logs for MCP connection errors

**PDF fetch fails:**
- Ensure `download_path` parameter is provided
- Verify the parent directory exists or is writable

**Connection errors:**
- Check network connectivity
- Increase `FETCH_TIMEOUT_SECONDS` for slow sites
- Verify the URL is reachable from your network

## Credits

Created by [Riyaz Walikar](https://github.com/riyazwalikar).

## License

MIT. See [LICENSE](LICENSE).
