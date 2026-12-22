"""Discover ADB tools through an initialized Python MCP client session."""
import json
from pathlib import Path


async def discover(session):
    available = set()
    cursor = None
    seen = set()
    while True:
        page = await session.list_tools(cursor=cursor)
        available.update(t.name for t in page.tools)
        cursor = page.nextCursor
        if not cursor:
            break
        if cursor in seen:
            raise RuntimeError("Repeated tool discovery cursor")
        seen.add(cursor)
    expected = set(json.loads(Path(__file__).with_name("tools.json").read_text())["tools"])
    return {"available": sorted(expected & available), "missing": sorted(expected - available)}


async def describe(session, table):
    if "ava_describe" not in (await discover(session))["available"]:
        raise RuntimeError("Server does not advertise ava_describe")
    result = await session.call_tool("ava_describe", arguments={"table": table})
    if result.isError:
        raise RuntimeError("Server refused the description or the tool failed")
    return result.content
