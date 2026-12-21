"""Run a real stdio request and validate the returned job without opening video."""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "manim_teacher.server"],
        cwd=str(Path(__file__).resolve().parents[1]),
    )
    async with stdio_client(params) as (rx, tx), ClientSession(rx, tx) as client:
        await client.initialize()
        tools = await client.list_tools()
        print([t.name for t in tools.tools])
        prefs = await client.call_tool("get_preferences", {})
        assert not prefs.isError
        print(prefs.content[0].text)
        if json.loads(prefs.content[0].text)["voice"] == "ask":
            choice = await client.call_tool("build_video", {"project": "ip"})
            assert json.loads(choice.content[0].text)["state"] == "needs_input"
        res = await client.call_tool("build_video", {"project": "ip", "voice": True, "show_progress": False})
        print(
            ascii(res.content[0].text)
            if res.isError
            else json.dumps(json.loads(res.content[0].text), indent=2)
        )
        assert not res.isError
        data = json.loads(res.content[0].text)
        assert data["state"] == "succeeded" and data["voice_used"]
        assert data["mode"] == "gpt-sovits" and data["tone"] and data["speaker"]
        assert data["sync_level"] == "estimated"
        status = await client.call_tool("get_status", {"job_id": data["job_id"]})
        assert json.loads(status.content[0].text) == data
        assert all(Path(f).is_file() for f in data["artifacts"].values())


asyncio.run(main())
