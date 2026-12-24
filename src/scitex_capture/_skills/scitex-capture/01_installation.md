---
description: |
  [TOPIC] Installation
  [DETAILS] pip install scitex-capture. Uses `mss` for screen grabs on Linux and macOS; on WSL, PowerShell reads the Windows monitors.
tags: [scitex-capture-installation]
---

# Installation

## Standard

```bash
pip install scitex-capture
```

Pulls `mss` (screen grab), `Pillow` (JPEG encoding), `click` (CLI) and
`scitex-logging`. Extras: `[mcp]`, `[playwright]` (web pages), `[all]`.

## Verify

```bash
scitex-capture --version
scitex-capture show-info                    # monitors, windows (Windows, WSL)
python -c "import scitex_capture; print(scitex_capture.__version__)"
python -c "from scitex_capture import snap; snap('test', path='/tmp/test.jpg')"
```

## Editable install (development)

```bash
git clone https://github.com/scitex-ai/scitex-capture
cd scitex-capture
pip install -e .
```

## Platform notes

- **WSL/Windows**: works out of the box through `powershell.exe`.
- **macOS**: grant Screen Recording permission to your terminal.
- **Linux/X11**: works via `mss`; on Wayland, behavior depends on compositor.
- **No display**: screen capture stops with the reason; `--url` works.
