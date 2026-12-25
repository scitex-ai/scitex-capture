# scitex-capture

<p align="center">
  <a href="https://scitex.ai">
    <img src="docs/scitex-logo-blue-cropped.png" alt="SciTeX" width="400">
  </a>
</p>

<p align="center"><b>Screenshots for people and AI agents: single shots, timed sessions, animated GIFs. Made for reading the Windows desktop from WSL.</b></p>

<p align="center">
  <a href="https://scitex-capture.readthedocs.io/">Full Documentation</a> · <code>uv pip install "scitex-capture[all]"</code>
</p>

<!-- scitex-badges:start -->
<p align="center">
  <a href="https://pypi.org/project/scitex-capture/"><img src="https://img.shields.io/pypi/v/scitex-capture?label=pypi" alt="pypi"></a>
  <a href="https://pypi.org/project/scitex-capture/"><img src="https://img.shields.io/pypi/pyversions/scitex-capture?label=python" alt="python"></a>
  <a href="https://scitex-capture.readthedocs.io/"><img src="https://img.shields.io/readthedocs/scitex-capture?label=docs" alt="docs"></a>
</p>
<p align="center">
  <a href="https://github.com/scitex-ai/scitex-capture/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/scitex-ai/scitex-capture/ci.yml?branch=develop&label=tests" alt="tests"></a>
  <a href="https://codecov.io/gh/scitex-ai/scitex-capture"><img src="https://img.shields.io/codecov/c/github/scitex-ai/scitex-capture/develop?label=cov" alt="cov"></a>
</p>
<!-- scitex-badges:end -->

---

## Problem and Solution

| # | Problem | Solution |
|---|---------|----------|
| 1 | **WSL**: Linux tools see no Windows desktop; they capture only Linux windows | **PowerShell**: `snap()` reads the Windows monitors and windows from WSL |
| 2 | **Agents** cannot see what is on the screen | **MCP server** with 12 tools for screenshots, monitoring and GIFs |

## Demo

```python
import scitex_capture as cap

path = cap.snap("debug message")  # one screenshot, returns its path

cap.start(interval=2)             # one every 2 s, in the background
# ... do work ...
cap.stop()
cap.gif()                         # the session as an animated GIF
```

## Installation

```bash
uv pip install "scitex-capture[all]"
```

<details>
<summary>Smaller installations</summary>

```bash
pip install scitex-capture                 # screenshots, sessions, GIFs
pip install "scitex-capture[mcp]"          # + MCP server (Python 3.10 or later)
pip install "scitex-capture[playwright]"   # + web pages (then: playwright install chromium)
```

</details>

## Architecture

```mermaid
flowchart LR
    P["Python, CLI, MCP"] --> S["snap / start"]
    S -->|WSL| W["PowerShell on Windows"]
    S -->|otherwise| M["mss"]
    S -->|url| B["Playwright"]
    W & M & B --> F["runtime/screenshots/*.jpg"]
    F --> G["gif()"] --> A["runtime/gifs/*.gif"]
```

<p align="center"><sub><b>Figure 1.</b> Every picture lands under <code>$SCITEX_DIR/capture/runtime/</code> (default <code>~/.scitex/capture/runtime/</code>).</sub></p>

| | Windows desktop from WSL | Linux with a display | No display |
|---|---|---|---|
| Whole screen, one or all monitors | yes | yes | no (says why) |
| Single window, `--app`, `list-windows`, `show-info` | yes | no | no |
| Web page, `--url` | yes | yes | yes |

<p align="center"><sub><b>Table 1.</b> What works where.</sub></p>

## 3 Interfaces

<details open>
<summary><strong>Python API</strong></summary>

<br>

```python
import scitex_capture as cap

cap.snap("debug message")
cap.snap(all=True)                       # all monitors
cap.snap(url="http://localhost:8000")    # a web page, no screen needed
cap.get_info()                           # monitors and windows (Windows, WSL)

with cap.session(interval=2):            # start and stop around a block
    ...

cap.create_gif_from_files(paths, "output.gif")
cap.create_gif_from_pattern("frames_*.jpg")
cap.create_gif_from_session("20250823_104523")
```

Progress and errors go to standard error through `scitex-logging`; `snap()` returns the path, or `None` if it failed.

</details>

<details>
<summary><strong>CLI</strong></summary>

<br>

```bash
scitex-capture "debug message"                    # snap with a message
scitex-capture --all                              # all monitors
scitex-capture --app chrome                       # one window
scitex-capture --url localhost:8000               # a web page
scitex-capture show-info                          # monitors, windows, desktops
scitex-capture list-windows
scitex-capture start-monitor --interval 2 --yes   # until Ctrl+C or stop-monitor
scitex-capture stop-monitor --yes                 # from another terminal
scitex-capture make-gif                           # GIF of the latest session
```

</details>

<details>
<summary><strong>MCP server</strong></summary>

<br>

```json
{
  "mcpServers": {
    "scitex-capture": {
      "command": "scitex-capture",
      "args": ["mcp", "start", "--yes"]
    }
  }
}
```

`scitex-capture mcp list-tools` prints the 12 tools.

</details>

## SciTeX Ecosystem

```mermaid
flowchart LR
    L["scitex-logging"] -->|messages| C["<b>scitex-capture</b>"]
    C -->|scitex.capture| U["scitex"]
```

<p align="center"><sub><b>Figure 2.</b> The package works alone; <code>scitex</code> re-exports it as <code>scitex.capture</code>.</sub></p>

## Part of SciTeX

`scitex-capture` is part of [**SciTeX**](https://scitex.ai). Install via
the umbrella with `pip install "scitex[capture]"` to use it as
`scitex.capture`.

>Four Freedoms for Research
>
>0. The freedom to **run** your research anywhere — your machine, your terms.
>1. The freedom to **study** how every step works — from raw data to final manuscript.
>2. The freedom to **redistribute** your workflows, not just your papers.
>3. The freedom to **modify** any module and share improvements with the community.
>
>AGPL-3.0 — because we believe research infrastructure deserves the same freedoms as the software it runs on.

## License

AGPL-3.0-only (see [LICENSE](./LICENSE)).

---

<p align="center">
  <a href="https://scitex.ai" target="_blank"><img src="docs/scitex-icon-navy-inverted.png" alt="SciTeX" width="40"/></a>
</p>
