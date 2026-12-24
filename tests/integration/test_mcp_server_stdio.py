"""The installed MCP server, driven over stdio by a client in a real process."""

import asyncio
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp")

SERVER_ARGS = ["mcp", "start", "--yes"]
EXPECTED_TOOLS = {
    "capture_screenshot",
    "start_monitoring",
    "stop_monitoring",
    "get_monitoring_status",
    "analyze_screenshot",
    "list_recent_screenshots",
    "clear_cache",
    "create_gif",
    "list_sessions",
    "get_info",
    "list_windows",
    "capture_window",
}


@pytest.fixture
def server_command():
    beside_python = Path(sys.executable).with_name("scitex-capture")
    command = (
        str(beside_python) if beside_python.exists() else shutil.which("scitex-capture")
    )
    if command is None:
        pytest.skip("the scitex-capture command is not installed")
    return command


@pytest.fixture
def server_env(tmp_path):
    # Only what the child needs: pytest prints fixture values when a test fails
    names = ("PATH", "PYTHONPATH", "COVERAGE_PROCESS_START", "COVERAGE_FILE")
    kept = {k: os.environ[k] for k in names if k in os.environ}
    return {**kept, "HOME": str(tmp_path), "SCITEX_DIR": str(tmp_path)}


def _with_client(command, env, use_session):
    """Start the server, run ``await use_session(session)``, return its result."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def _run():
        params = StdioServerParameters(command=command, args=SERVER_ARGS, env=env)
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await use_session(session)

    return asyncio.run(asyncio.wait_for(_run(), timeout=60))


def _raw_stdout_lines(command, env, tool_name):
    """Call one tool by hand and return every line on the server's stdout."""
    messages = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "0"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": {}},
        },
    ]
    proc = subprocess.Popen(
        [command, *SERVER_ARGS],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        env=env,
    )
    lines = []
    try:
        for message in messages:
            proc.stdin.write(json.dumps(message) + "\n")
        proc.stdin.flush()
        for line in proc.stdout:
            lines.append(line)
            if '"id":2' in line.replace(" ", ""):
                break
        proc.stdin.close()
        lines.extend(proc.stdout)
        proc.wait(timeout=30)
    finally:
        proc.kill()
    return lines


def test_client_lists_every_tool(server_command, server_env):
    # Arrange
    async def list_tools(session):
        return {tool.name for tool in (await session.list_tools()).tools}

    # Act
    names = _with_client(server_command, server_env, list_tools)
    # Assert
    assert names == EXPECTED_TOOLS


@pytest.mark.skipif(
    sys.platform != "linux" or "microsoft" in os.uname().release.lower(),
    reason="only Linux without Windows can lack a screen",
)
def test_screenshot_without_a_screen_returns_the_reason(server_command, server_env):
    # Arrange
    async def snap(session):
        result = await session.call_tool("capture_screenshot", {})
        return json.loads(result.content[0].text)

    # Act
    answer = _with_client(server_command, server_env, snap)
    # Assert
    assert "no X display" in answer["error"]


def test_client_reads_a_screenshot_resource(server_command, server_env, tmp_path):
    # Arrange
    folder = tmp_path / "capture" / "runtime" / "screenshots"
    folder.mkdir(parents=True)
    (folder / "20261225-Release-Shot-stdout.jpg").write_bytes(b"\xff\xd8picture")

    async def read_first(session):
        listed = (await session.list_resources()).resources
        return (await session.read_resource(listed[0].uri)).contents[0].blob

    # Act
    blob = _with_client(server_command, server_env, read_first)
    # Assert
    assert blob == "/9hwaWN0dXJl"


@pytest.mark.parametrize("tool_name", ["capture_screenshot", "create_gif", "get_info"])
def test_stdout_carries_only_protocol_messages(server_command, server_env, tool_name):
    # Arrange
    # Act
    lines = _raw_stdout_lines(server_command, server_env, tool_name)
    # Assert
    assert [json.loads(line)["id"] for line in lines] == [1, 2]
