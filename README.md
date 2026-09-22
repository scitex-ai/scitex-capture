# scitex-capture

<p align="center">
  <a href="https://scitex.ai">
    <img src="docs/scitex-logo-blue-cropped.png" alt="SciTeX" width="400">
  </a>
</p>

<p align="center"><b>Session-based screen capture — single screenshots, multi-frame sessions → animated GIFs, grid overlays, monitor + cursor info. Optimised for WSL→Windows host and for AI agents that need a "what does my screen look like right now" tool.</b></p>

<p align="center">
  <a href="https://scitex-capture.readthedocs.io/">Full Documentation</a> · <code>uv pip install scitex-capture[all]</code>
</p>

<!-- scitex-badges:start -->
<p align="center">
  <a href="https://pypi.org/project/scitex-capture/"><img src="https://img.shields.io/pypi/v/scitex-capture?label=pypi" alt="pypi"></a>
  <a href="https://pypi.org/project/scitex-capture/"><img src="https://img.shields.io/pypi/pyversions/scitex-capture?label=python" alt="python"></a>
  <a href="https://scitex-capture.readthedocs.io/en/latest/"><img src="https://img.shields.io/readthedocs/scitex-capture?label=docs" alt="docs"></a>
</p>
<p align="center">
  <a href="https://github.com/ywatanabe1989/scitex-capture/actions/workflows/pytest-matrix-on-ubuntu-py3-11-3-12-3-13.yml"><img src="https://img.shields.io/github/actions/workflow/status/ywatanabe1989/scitex-capture/pytest-matrix-on-ubuntu-py3-11-3-12-3-13.yml?branch=develop&label=tests" alt="tests"></a>
  <a href="https://github.com/ywatanabe1989/scitex-capture/actions/workflows/import-smoke-on-ubuntu-py3-12.yml"><img src="https://img.shields.io/github/actions/workflow/status/ywatanabe1989/scitex-capture/import-smoke-on-ubuntu-py3-12.yml?branch=develop&label=install-check" alt="install-check"></a>
  <a href="https://codecov.io/gh/ywatanabe1989/scitex-capture/branch/develop/graph/badge.svg"><img src="https://img.shields.io/codecov/c/github/ywatanabe1989/scitex-capture/develop?label=cov" alt="cov"></a>
</p>
<!-- scitex-badges:end -->

---

## Demo

```mermaid
%%{init: {'flowchart': {'nodeSpacing': 20, 'rankSpacing': 40, 'curve': 'linear'}, 'themeVariables': {'fontSize': '12px'}}}%%
flowchart LR
    U[user or agent] -->|cap.start| C[scitex_capture]
    C -->|grab frame| M[mss plus Pillow]
    M -->|PNG bytes| C
    C -->|write frame| F[filesystem]
    F -->|cap.gif| G[session.gif]
```

<p align="center"><sub><b>Figure 1.</b> Session capture flow from start to animated GIF.</sub></p>

## Installation

```bash
uv pip install "scitex-capture[all]"
```

<details>
<summary><b>Per-module extras</b></summary>

<br>

| Extra | Pulls in |
|---|---|
| `mcp` | mcp server support |
| `playwright` | browser capture |
| `all` | mcp plus playwright (recommended) |
| `dev` | pytest, numpy, playwright, mcp, scitex-dev |
| `docs` | Sphinx plus theme and myst-parser |

```bash
uv pip install "scitex-capture[mcp]"        # MCP server only
uv pip install "scitex-capture[playwright]" # browser capture only
uv pip install -e ".[dev]"                   # editable install
```

</details>

## Architecture

### 1. Capture backends

`capture` drives mss, Pillow, and PowerShell bridges for native, WSL, and browser screenshots.

### 2. Sessions and outputs

`session` and `utils` manage continuous loops while `gif` and `grid` build animated and overlay outputs.

```mermaid
%%{init: {'flowchart': {'nodeSpacing': 20, 'rankSpacing': 40, 'curve': 'linear'}, 'themeVariables': {'fontSize': '12px'}}}%%
flowchart LR
    CAP[capture module] --> SESS[session and utils]
    SESS --> GIF[gif module]
    SESS --> GRID[grid module]
    GIF --> OUT[frames and GIFs]
    GRID --> OUT
```

<p align="center"><sub><b>Figure 2.</b> Module collaboration from backends to session outputs.</sub></p>

## 2 Interfaces

<details open>
<summary><strong>Python API</strong></summary>

<br>

```python
import scitex_capture as cap

# One-shot screenshot
path = cap.snap("debug message")
path = cap.snap(capture_all=True)

# Inspect monitors / windows
info = cap.get_info()

# Continuous session capture
cap.start(interval=2)
# ... do work ...
cap.stop()

# GIF from latest session
gif_path = cap.gif()

# Or from a specific session directory
cap.create_gif_from_files(paths, "output.gif")
cap.create_gif_from_pattern("frames_*.jpg")
cap.create_gif_from_session("20250823_104523")
```

</details>

<details>
<summary><strong>CLI</strong></summary>

<br>

```bash
scitex-capture --help
scitex-capture "debug message"              # snap with a message
scitex-capture --all                         # all monitors
scitex-capture --app chrome                  # capture a specific app
scitex-capture show-info                     # monitors, windows, desktops
scitex-capture start-monitor --interval 2    # continuous capture loop
scitex-capture stop-monitor                  # stop the loop
scitex-capture make-gif                      # GIF from latest session
scitex-capture list-windows                  # visible OS windows
scitex-capture mcp start                     # MCP server (for AI agents)
```

</details>

## Status

Standalone fork of `scitex.capture`. Core deps: Pillow + mss + click (with
playwright + mcp as opt-ins). The umbrella package's `scitex.capture`
import path is preserved via a `sys.modules`-alias bridge. All 252 tests pass
with zero mocks.

## Part of SciTeX

`scitex-capture` is part of [**SciTeX**](https://scitex.ai). Install via
the umbrella with `pip install scitex[capture]` to use as
`scitex.capture` (Python) or `scitex capture ...` (CLI).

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
