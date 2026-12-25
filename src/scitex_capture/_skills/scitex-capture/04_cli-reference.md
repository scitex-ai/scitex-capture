---
description: |
  [TOPIC] scitex-capture CLI Reference
  [DETAILS] Top-level subcommands of the `scitex-capture` CLI — show-info, list-windows, start-monitor / stop-monitor, make-gif, mcp, skills, list-python-apis.
tags: [scitex-capture-cli-reference]
---

# CLI Reference

`scitex-capture` is the entry point installed by `pip install scitex-capture`.

## Subcommands

| Command                                    | Purpose                                |
|--------------------------------------------|----------------------------------------|
| `scitex-capture [MESSAGE]`                 | Snap a screenshot (default action)     |
| `scitex-capture --all`                     | Capture all monitors                   |
| `scitex-capture --app <name>`              | Capture a specific app window          |
| `scitex-capture --url <url>`               | Capture a browser page                 |
| `scitex-capture show-info`                 | Show detected monitors, windows, etc.  |
| `scitex-capture list-windows`              | List visible OS windows                |
| `scitex-capture start-monitor`             | Capture until Ctrl+C or `stop-monitor` |
| `scitex-capture stop-monitor`              | Stop every running `start-monitor`     |
| `scitex-capture make-gif`                  | Assemble latest session frames into GIF|
| `scitex-capture mcp start --yes`           | Start MCP server (stdio) for AI agents |
| `scitex-capture mcp list-tools`            | List exposed MCP tools                 |
| `scitex-capture list-python-apis`          | Inventory the Python API surface       |
| `scitex-capture skills list`               | List bundled skill files               |
| `scitex-capture skills get <name>`         | Print one bundled skill                |
| `scitex-capture skills install`            | Copy to `~/.claude/skills/scitex-capture` |

Commands that print results accept `--json`. `start-monitor`, `stop-monitor`
and `mcp start` need `--yes`; with `--dry-run` they only say what they would do.
For a message with the name of a command write `scitex-capture -- mcp`.

## Examples

```bash
scitex-capture show-info --json
scitex-capture start-monitor --interval 10 --yes
scitex-capture make-gif
scitex-capture "debug message" --all        # snap with message, all monitors
scitex-capture mcp start --yes              # speak MCP/stdio for an AI agent
```
