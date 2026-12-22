"""Build tools/list entries and one tools/call payload locally. Does not contact a server."""
import json
from pathlib import Path


def tools():
    catalog = json.loads(Path(__file__).with_name("tools.json").read_text(encoding="utf-8"))
    return [{"name": name, "description": tool["description"], "inputSchema": tool["input"]}
            for name, tool in catalog["tools"].items()]


if __name__ == "__main__":
    available = {tool["name"]: tool for tool in tools()}
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "ava_describe", "arguments": {"table": "sales"}}}
    required = available[request["params"]["name"]]["inputSchema"]["required"]
    if not set(required).issubset(request["params"]["arguments"]):
        raise ValueError("Missing tool arguments")
    print(json.dumps(request))
