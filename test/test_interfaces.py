import asyncio
from collections import Counter
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, AsyncMock

from ava_client import AvaClient
from ava_client.operations import operations, render

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "connectors"))
sys.path.insert(0, str(ROOT / "mcp"))
from inspect_source import inspect_source, registry
from discover import discover, describe


def read(name):
    return json.loads((ROOT / name).read_text())


class InterfaceTests(unittest.TestCase):
    def test_http_parity(self):
        full = read("openapi/workspace-v1.json")["paths"]
        preview = read("openapi/adb-v1.json")["paths"]
        ace = read("openapi/ace-v1.json")["paths"]
        self.assertEqual(ace, {k: v for k, v in full.items() if k.startswith("/v1/context/")})
        self.assertEqual(len(operations("context")), 36)
        self.assertEqual(len(operations()), 221)
        self.assertEqual(len(full), 172)
        self.assertEqual(len(operations()), sum(map(len, full.values())))
        for key, entry in operations().items():
            path, method = entry["path"], entry["method"].lower()
            op = full[path][method]
            self.assertEqual(key, op["operationId"])
            self.assertEqual(entry["scope"], op["x-contract"])
            self.assertEqual(entry["group"], op["tags"][0])
            args = dict.fromkeys(re.findall(r"{(\w+)}", path), "test")
            self.assertEqual(render(key, path=args), (method.upper(), path.format(**args)))
            self.assertEqual(method in preview.get(path, {}), entry["scope"] == "preview")

    def test_path_safety(self):
        route = "get_v1_connections_cid_objects"
        for value in ("", "..", "x/y", "x\\z", "a%2fb", "\r", None, False):
            with self.assertRaises(ValueError):
                render(route, path={"cid": value})
        for path in ({}, {"cid": 1, "id": 2}):
            with self.assertRaises(ValueError):
                render(route, path=path)
        with self.assertRaises(KeyError):
            render("https://other.example")
        self.assertEqual(render(route, path={"cid": 5}, query={"prefix": "a +&b"}),
                         ("GET", "/v1/connections/5/objects?prefix=a+%2B%26b"))

    def test_explicit_json_only(self):
        client = AvaClient("https://workspace.example")
        client._json = Mock(return_value={"ok": True})
        with self.assertRaises(ValueError):
            client.operation("post_v1_connections_cid_test", path={"cid": 1})
        with self.assertRaises(ValueError):
            client.operation("tables", payload={})
        with self.assertRaises(ValueError):
            client.operation("login", allow_write=True)
        client._json.assert_not_called()
        client.operation("post_v1_connections_cid_test", path={"cid": 1}, payload={}, allow_write=True)
        client._json.assert_called_once_with("POST", "/v1/connections/1/test", {})

    def test_connector_counts(self):
        entries = registry()
        self.assertEqual(len(entries), 66)
        self.assertEqual(Counter(d["family"] for d in entries.values()), dict(
            saas=47, rdbms=5, cloud_warehouse=4, files=4, object_storage=3, sharing=2, streaming=1))
        self.assertEqual(entries["opensharing"]["alias_of"], "delta_sharing")
        self.assertNotEqual(entries["oracle"]["declared_status"], "live")
        self.assertTrue(all(d["change_mode"] == "bounded_pull" for d in entries.values()))

    def test_source_permissions(self):
        client = Mock()
        client.operation.return_value = {"kinds": [{"id": "postgres", "status": "disabled"}]}
        self.assertEqual(inspect_source(client, "postgres", 1)["status"], "disabled")
        client.operation.assert_called_once_with("get_v1_connections_kinds")
        live = {"kinds": [{"id": "postgres", "status": "live", "capabilities": ["preview", "list_objects"]}]}
        configured = {"connections": [{"kind": "postgres", "id": 1}]}
        client.operation.side_effect = [live, configured]
        with self.assertRaises(ValueError):
            inspect_source(client, "postgres", 2)
        client.operation.side_effect = [live, configured, {"objects": ["sales"]}]
        self.assertEqual(inspect_source(client, "postgres", 1), {"objects": ["sales"]})
        client.operation.side_effect = [live, configured, {"rows": [[7]]}]
        self.assertEqual(inspect_source(client, "postgres", 1, obj="sales"), {"rows": [[7]]})
        client.operation.assert_called_with("get_v1_connections_cid_preview", path={"cid": 1}, query={"object_id": "sales"})

    def test_native_catalog(self):
        self.assertEqual(len(read("native/avapy.json")), 89)
        symbols = set()
        for header in (ROOT / "native/include").glob("*.h"):
            symbols.update(re.findall(r"\b(ava_\w+)\(", header.read_text()))
        self.assertEqual(len(symbols), 35)

    def test_tools(self):
        self.assertEqual(len(read("mcp/tools.json")["tools"]), 11)
        session = Mock()
        first = SimpleNamespace(nextCursor="p2", tools=[])
        second = SimpleNamespace(nextCursor=None, tools=[SimpleNamespace(name="ava_describe")])
        session.list_tools = AsyncMock(side_effect=[first, second, first, second])
        session.call_tool = AsyncMock(return_value=SimpleNamespace(isError=False, content=["columns"]))
        result = asyncio.run(discover(session))
        self.assertEqual(result["available"], ["ava_describe"])
        self.assertEqual(len(result["missing"]), 10)
        self.assertEqual(asyncio.run(describe(session, "sales")), ["columns"])
        session.list_tools = AsyncMock(return_value=first)
        with self.assertRaises(RuntimeError):
            asyncio.run(discover(session))
