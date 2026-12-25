#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scitex-capture CLI — AI's Camera (Click)."""

from __future__ import annotations

import json
import sys

import click


def _get_version() -> str:
    try:
        from importlib.metadata import version

        return version("scitex-capture")
    except Exception:
        return "0.0.0"


def _print_help_recursive(ctx: click.Context, _param, value):
    if not value or ctx.resilient_parsing:
        return
    cmd = ctx.command
    click.echo(cmd.get_help(ctx))
    if isinstance(cmd, click.Group):
        for name in sorted(cmd.commands):
            sub = cmd.commands[name]
            sub_ctx = click.Context(sub, info_name=name, parent=ctx)
            click.echo("\n---\n")
            click.echo(sub.get_help(sub_ctx))
    ctx.exit(0)


class _MessageGroup(click.Group):
    """Group whose first word is a subcommand if one has that name, else MESSAGE.

    Click would otherwise always read the first word as MESSAGE, so that
    ``scitex-capture mcp start`` looked for a command named ``start``.
    """

    def parse_args(self, ctx, args):
        takes_value = {
            name
            for param in self.params
            if isinstance(param, click.Option) and not param.is_flag
            for name in param.opts
        }

        def value_follows(arg):
            if arg.startswith("--"):
                return arg in takes_value
            # Short options may be joined: -qo PATH, but -oPATH holds its value
            first = next((c for c in arg[1:] if f"-{c}" in takes_value), None)
            return first is not None and arg.index(first) == len(arg) - 1

        i = 0
        while i < len(args) and args[i].startswith("-") and args[i] != "--":
            i += 2 if value_follows(args[i]) else 1
        if i < len(args) and args[i] in self.commands:
            args = [*args[:i], "", *args[i:]]  # an empty MESSAGE, then the command
        else:
            ctx.allow_interspersed_args = True  # options may follow MESSAGE
        return super().parse_args(ctx, args)


@click.group(
    cls=_MessageGroup,
    invoke_without_command=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
@click.argument("message", required=False)
@click.option("--all", "all_monitors", is_flag=True, help="Capture all monitors.")
@click.option("--app", default=None, help="App name to capture (e.g., chrome).")
@click.option("--url", default=None, help="URL to capture (e.g., 127.0.0.1:8000).")
@click.option("--monitor", type=int, default=0, help="Monitor ID (0-based).")
@click.option("--quality", type=int, default=85, help="JPEG quality (1-100).")
@click.option("-o", "--output", default=None, help="Output path.")
@click.option("-q", "--quiet", is_flag=True, help="Quiet mode.")
@click.version_option(_get_version(), "-V", "--version", prog_name="scitex-capture")
@click.option(
    "--help-recursive",
    is_flag=True,
    is_eager=True,
    expose_value=False,
    callback=_print_help_recursive,
    help="Show help for the root and every subcommand.",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    default=False,
    help="Emit machine-readable JSON output where supported.",
)
@click.pass_context
def main(
    ctx, message, all_monitors, app, url, monitor, quality, output, quiet, as_json
):
    """scitex-capture — AI's Camera: capture screenshots from anywhere.

    \b
    Default action: capture a screenshot.
    Files go to $SCITEX_DIR/capture/runtime/ (default ~/.scitex/capture/runtime/).

    \b
    Example:
        $ scitex-capture                            # capture current screen
        $ scitex-capture --all                      # all monitors
        $ scitex-capture --app chrome
        $ scitex-capture "release-shot"             # message → filename
        $ scitex-capture list-windows
        $ scitex-capture start-monitor --interval 2 --yes
        $ scitex-capture make-gif
    """
    ctx.ensure_object(dict)
    ctx.obj["as_json"] = as_json
    if ctx.invoked_subcommand is not None:
        return
    # Default: snap a screenshot.
    import scitex_capture as capture

    verbose = not quiet
    try:
        path = capture.snap(
            message=message or None,
            path=output,
            quality=quality,
            monitor_id=monitor,
            all=all_monitors,
            app=app,
            url=url,
            verbose=verbose,
        )
    except KeyboardInterrupt:
        click.echo("\n\u26a0\ufe0f  Interrupted", err=True)
        ctx.exit(130)
    except Exception as e:
        raise click.ClickException(str(e)) from e
    if not path:
        raise click.ClickException(
            "screenshot failed (the log line above says why)"
        )
    if quiet:
        return
    click.echo(json.dumps({"path": str(path)}) if as_json else f"\u2705 {path}")


def _display_info() -> dict:
    """Return display info, or stop with the reason when there is none."""
    import scitex_capture as capture

    info = capture.get_info()
    if "error" in info:
        raise click.ClickException(
            f"no display information: {info['error']}. "
            "This command reads the Windows desktop (Windows or WSL)."
        )
    return info


@main.command("list-windows")
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit JSON.")
def list_windows(as_json):
    """List visible application windows that can be captured.

    \b
    Example:
        $ scitex-capture list-windows
        $ scitex-capture list-windows --json
    """
    info = _display_info()
    windows = info.get("Windows", {}).get("Details", [])
    if as_json:
        click.echo(json.dumps({"windows": windows}, indent=2))
        return
    click.echo(f"\n\U0001f4f1 Visible Windows ({len(windows)}):")
    click.echo("=" * 60)
    for i, win in enumerate(windows, 1):
        click.echo(f"{i}. [{win['ProcessName']}] {win['Title']}")
        click.echo(f"   Handle: {win['Handle']} | PID: {win['ProcessId']}")


@main.command("show-info")
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit JSON.")
def show_info(as_json):
    """Show display information (monitors, windows, virtual desktops).

    \b
    Example:
        $ scitex-capture show-info
        $ scitex-capture show-info --json
    """
    info = _display_info()
    if as_json:
        click.echo(json.dumps(info, indent=2))
        return

    monitors = info.get("Monitors", {})
    windows = info.get("Windows", {})
    vd = info.get("VirtualDesktops", {})

    click.echo("\n\U0001f5a5\ufe0f  Display Information")
    click.echo("=" * 60)
    click.echo(f"\n\U0001f4fa Monitors: {monitors.get('Count')}")
    click.echo(f"   Primary: {monitors.get('PrimaryMonitor')}")
    for i, mon in enumerate(monitors.get("Details", [])):
        bounds = mon.get("Bounds", {})
        click.echo(f"\n   Monitor {i}:")
        click.echo(f"     Device: {mon.get('DeviceName')}")
        click.echo(f"     Resolution: {bounds.get('Width')}x{bounds.get('Height')}")
        click.echo(f"     Primary: {mon.get('IsPrimary')}")

    click.echo(f"\n\U0001fa9f Windows: {windows.get('VisibleCount')}")
    click.echo(f"   On current virtual desktop: {len(windows.get('Details', []))}")
    click.echo("\n\U0001f5a5\ufe0f  Virtual Desktops:")
    click.echo(f"   Supported: {vd.get('Supported')}")
    click.echo(f"   Note: {vd.get('Note')}")


@main.command("start-monitor")
@click.option(
    "--interval",
    type=float,
    default=1.0,
    help="Monitoring interval in seconds.",
)
@click.option("--monitor", type=int, default=0, help="Monitor ID (0-based).")
@click.option("--all", "all_monitors", is_flag=True, help="Capture all monitors.")
@click.option("-q", "--quiet", is_flag=True, help="Quiet mode.")
@click.option(
    "--yes",
    "-y",
    is_flag=True,
    default=False,
    help="Skip confirmation (mutating: starts a background loop).",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be started without acting.",
)
def start_monitor(interval, monitor, all_monitors, quiet, yes, dry_run):
    """Start periodic screenshot monitoring (foreground loop).

    \b
    Example:
        $ scitex-capture start-monitor --interval 2 --yes
    """
    import scitex_capture as capture

    if dry_run:
        click.echo(
            f"Dry-run: would start monitor (interval={interval}s, monitor={monitor}, "
            f"all_monitors={all_monitors})."
        )
        return
    if not yes:
        click.echo(
            "Refusing to start monitor without --yes/-y "
            f"(interval={interval}s, foreground).",
            err=True,
        )
        sys.exit(2)
    import time

    from ._monitor_control import RunningMonitor
    from ._paths import get_screenshots_dir

    click.echo(f"\U0001f4f8 Starting monitoring (interval: {interval}s)...")
    with RunningMonitor() as running:
        capture.start(
            interval=interval,
            verbose=not quiet,
            monitor_id=monitor,
            capture_all=all_monitors,
        )
        click.echo(
            "\u2705 Monitoring started. Press Ctrl+C to stop, or run "
            "`scitex-capture stop-monitor --yes` in another terminal."
        )
        click.echo(f"\U0001f4c1 Saving to: {get_screenshots_dir()}")
        try:
            while not running.stop_requested:
                time.sleep(0.2)
        except KeyboardInterrupt:
            pass
        finally:
            capture.stop()
    click.echo("\n\u2705 Monitoring stopped")


@main.command("stop-monitor")
@click.option(
    "--yes",
    "-y",
    is_flag=True,
    default=False,
    help="Skip confirmation (mutating: stops the running monitor).",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be stopped without acting.",
)
def stop_monitor(yes, dry_run):
    """Stop every running start-monitor, also those of other terminals.

    \b
    Example:
        $ scitex-capture stop-monitor --yes
    """
    from ._monitor_control import running_monitors, stop_running_monitors

    if dry_run:
        names = ", ".join(running_monitors()) or "nothing, no monitor is running"
        click.echo(f"Dry-run: would stop {names}.")
        return
    if not yes:
        click.echo("Refusing to stop monitor without --yes/-y.", err=True)
        sys.exit(2)
    stopped, silent = stop_running_monitors()
    for name in stopped:
        click.echo(f"\u2705 Monitoring stopped: {name}")
    if silent:
        raise click.ClickException(
            f"no answer from {', '.join(silent)} (the process has probably ended)"
        )
    if not stopped:
        click.echo("No monitor is running.")


@main.command("make-gif")
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit JSON.")
def make_gif(as_json):
    """Build a GIF from the most recent capture session.

    \b
    Example:
        $ scitex-capture make-gif
    """
    import scitex_capture as capture

    click.echo("\U0001f4f9 Creating GIF from latest session...", err=True)
    path = capture.gif()
    if path:
        if as_json:
            click.echo(json.dumps({"path": str(path)}))
        else:
            click.echo(f"\u2705 GIF created: {path}")
        return
    click.echo("\u274c No session found", err=True)
    sys.exit(1)


@main.group()
def mcp():
    """MCP (Model Context Protocol) server management."""


@mcp.command("start")
@click.option(
    "--yes",
    "-y",
    is_flag=True,
    default=False,
    help="Skip confirmation (mutating: starts a long-running server).",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would start without launching the server.",
)
def mcp_start(yes, dry_run):
    """Start the scitex-capture MCP server (stdio transport).

    \b
    Example:
        $ scitex-capture mcp start --yes

    \b
    Claude Code settings:
        {"mcpServers": {"scitex-capture": {
          "command": "scitex-capture", "args": ["mcp", "start", "--yes"]}}}
    """
    if dry_run:
        click.echo("Dry-run: would launch scitex_capture.mcp_server.main()")
        return
    if not yes:
        click.echo("Refusing to start MCP server without --yes/-y.", err=True)
        sys.exit(2)
    # Print nothing here: standard output carries the protocol.
    from .mcp_server import main as mcp_main

    mcp_main()


@mcp.command("list-tools")
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit JSON.")
def mcp_list_tools(as_json):
    """List MCP tools exposed by scitex-capture.

    \b
    Example:
        $ scitex-capture mcp list-tools
    """
    try:
        from ._mcp.tool_schemas import get_tool_schemas
    except ImportError as e:
        raise click.ClickException(str(e)) from e

    tools = [tool.name for tool in get_tool_schemas()]
    if as_json:
        click.echo(json.dumps({"tools": tools}, indent=2))
    else:
        for t in tools:
            click.echo(t)


@main.command("list-python-apis")
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit JSON.")
def list_python_apis(as_json):
    """List the public Python API surface of scitex_capture.

    \b
    Example:
        $ scitex-capture list-python-apis
        $ scitex-capture list-python-apis --json
    """
    import scitex_capture as capture

    apis = [
        f"scitex_capture.{name}"
        for name in capture.__all__
        if callable(getattr(capture, name))
    ]
    if as_json:
        click.echo(json.dumps({"apis": apis}, indent=2))
    else:
        for a in apis:
            click.echo(a)


# ----- audit-cli §1a / §4 wiring -------------------------------------------
# §1a: skills group (list / get / install) — required because the package
# ships _skills/scitex-capture/.
@click.group("skills")
def skills_group():
    """Browse / install the agent-facing skills bundled with scitex-capture."""


def _skills_root():
    from pathlib import Path

    import scitex_capture as _pkg

    return Path(_pkg.__file__).parent / "_skills" / "scitex-capture"


@skills_group.command("list")
@click.option("--json", "as_json", is_flag=True, default=False)
def _skills_list(as_json):
    """List bundled skill files.

    \b
    Example:
        $ scitex-capture skills list
        $ scitex-capture skills list --json
    """
    root = _skills_root()
    if not root.is_dir():
        if as_json:
            click.echo(json.dumps({"skills": []}))
        return
    skills = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.md"))
    if as_json:
        click.echo(json.dumps({"skills": skills}, indent=2))
    else:
        for s in skills:
            click.echo(s)


@skills_group.command("get")
@click.argument("name")
@click.option("--json", "as_json", is_flag=True, default=False)
def _skills_get(name, as_json):
    """Print one bundled skill (relative path under _skills/scitex-capture/).

    \b
    Example:
        $ scitex-capture skills get SKILL.md
        $ scitex-capture skills get SKILL.md --json
    """
    p = _skills_root() / name
    if not p.is_file():
        click.echo(f"error: no such skill: {name}", err=True)
        sys.exit(1)
    body = p.read_text()
    if as_json:
        click.echo(json.dumps({"name": name, "content": body}, indent=2))
    else:
        click.echo(body)


@skills_group.command("install")
@click.option(
    "--dest",
    default="~/.claude/skills/scitex-capture",
    show_default=True,
    help="Where to copy the skills tree.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Print the actions that would be taken without copying anything.",
)
@click.option("-y", "--yes", is_flag=True, default=False, help="Assume yes (no-op).")
def _skills_install(dest, dry_run, yes):
    """Copy the bundled skills tree to ``dest`` (default: ~/.claude/skills/...).

    \b
    Example:
        $ scitex-capture skills install
        $ scitex-capture skills install --dest ~/my-skills
        $ scitex-capture skills install --dry-run
    """
    import shutil
    from pathlib import Path

    src = _skills_root()
    if not src.is_dir():
        click.echo("error: no _skills/scitex-capture/ to install", err=True)
        sys.exit(1)
    target = Path(dest).expanduser()
    if dry_run:
        click.echo(f"[dry-run] would install → {target}")
        for f in src.rglob("*.md"):
            click.echo(f"[dry-run]   {f.relative_to(src)}")
        return
    _ = yes  # accepted for §2 conformance; install is non-interactive
    target.mkdir(parents=True, exist_ok=True)
    for f in src.rglob("*.md"):
        rel = f.relative_to(src)
        out = target / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, out)
    click.echo(f"installed → {target}")


main.add_command(skills_group)

# §1a: install-shell-completion + print-shell-completion
try:
    from scitex_dev._cli._completion import attach_shell_completion

    attach_shell_completion(main, prog_name="scitex-capture")
except ImportError:
    pass

# §4: prepend canonical "<cli> (vX.Y.Z) — <description>" to root --help.
try:
    from importlib.metadata import version as _v

    main.help = (
        f"scitex-capture (v{_v('scitex-capture')}) — " + (main.help or "").lstrip()
    )
except Exception:
    pass


def cli_entrypoint():
    """Console-script entry."""
    return main()


if __name__ == "__main__":
    sys.exit(cli_entrypoint() or 0)
