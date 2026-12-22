"""Exercise the installed SDK with real urllib request handling and a synthetic HTTPS transport."""
import io
import json
from email.message import Message
from pathlib import Path
import re
import secrets
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler
from urllib.response import addinfourl

from ava_client import AvaClient, AvaClientError, PlanInvalid, from_json, validate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))
from offline_plan import sales_plan
from workspace import context, pages
from sqlite_export import report

URL = "https://workspace.example"
SPEC = json.loads((ROOT / "openapi" / "adb-v1.json").read_text(encoding="utf-8"))
KEY = secrets.token_hex(16)
CSRF = secrets.token_hex(8)


class Preview(unittest.TestCase):
    def setUp(self):
        self.calls = set()
        self.fail = None
        self.mode = "cookie"
        # No access to network, proxy settings, or saved credentials.
        stub = patch.object(HTTPSHandler, "https_open", lambda _, req: self.respond(req))
        stub.start()
        self.addCleanup(stub.stop)
        proxy = patch("urllib.request.getproxies", return_value={})
        proxy.start()
        self.addCleanup(proxy.stop)

    def respond(self, req):
        url = urlsplit(req.full_url)
        self.assertEqual(url.hostname, "workspace.example")
        method = req.get_method().lower()
        found = [ops[method] for path, ops in SPEC["paths"].items()
                 if method in ops and re.fullmatch(re.sub(r"\{\w+\}", "[^/]+", path), url.path)]
        self.assertEqual(len(found), 1, url.path)
        op = found[0]["operationId"]
        self.calls.add(op)
        payload = json.loads(req.data) if req.data else {}
        headers = Message()
        status = 200
        if op == "login":
            self.assertEqual(payload["username"], "reader")
            headers.add_header("Set-Cookie", "csrf_access_token=" + CSRF + "; Secure; Path=/")
            headers.add_header("Set-Cookie", "access_token_cookie=" + KEY + "; Secure; HttpOnly; Path=/")
        elif self.mode == "cookie":
            self.assertIn("access_token_cookie=" + KEY, req.get_header("Cookie", ""))
            if method == "post":
                self.assertEqual(req.get_header("X-csrf-token"), CSRF)
        else:
            self.assertEqual(req.get_header("Authorization"), "Bearer " + KEY)
            self.assertIsNone(req.get_header("X-csrf-token"))
            self.assertIsNone(req.get_header("X-ava-sql-mode"))
        if op in {"execute", "page", "cancel"}:
            self.assertIn("/sessions/assigned%20user/queries", url.path)
        if op == "execute":
            self.assertEqual(payload["params"], ["AMER"])
        if op == "page":
            self.assertEqual(url.query, "offset=1&limit=3")
        if op in {"validateContext", "explainContext", "runContext"}:
            self.assertEqual(validate(payload["plan"]), [])
        summary = {"manifest_id": "m1", "plan_hash": "a"*64, "context_hash": "b"*64,
                   "snapshot": {"epoch": 1, "reads": [], "token_version": 1},
                   "registered": self.fail != "registration"}
        inspect = {"valid": True, "sql": None, "executable": False, "ok": True}
        result = {
            "login": {"user": {"username": "reader"}}, "logout": {"ok": True},
            "bindSession": {"session_id": "assigned user"},
            "execute": {"query_id": "q1", "rows": [["2026-01", 4]], "page": {"next_offset": 1}},
            "page": {"query_id": "q1", "rows": [["2026-02", 5]], "page": {"next_offset": None}},
            "cancel": {"cancelled": True},
            "tables": {"tables": [{"name": "sales"}]}, "describe": {"name": "sales", "columns": []},
            "validateContext": inspect, "explainContext": inspect,
            "runContext": summary, "manifest": {"manifest_id": "m1"},
        }[op]
        if self.fail == "missing" and op == "bindSession":
            result = {}
        if self.fail == "denied":
            status, result = 403, {"error": {"code": "forbidden"}}
        if self.fail == "redirect":
            status = 302
            headers.add_header("Location", "https://other.example/")
        if not self.fail:
            self.check_contract(found[0], payload, result)
        response = addinfourl(io.BytesIO(json.dumps(result).encode()), headers, req.full_url, status)
        response.msg = "Synthetic response"
        return response

    def check_contract(self, operation, request, response):
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            return
        def check(schema, value):
            Draft202012Validator(dict(schema, components=SPEC["components"])).validate(value)
        if "requestBody" in operation:
            check(operation["requestBody"]["content"]["application/json"]["schema"], request)
        check(operation["responses"]["200"]["content"]["application/json"]["schema"], response)

    def test_all_operations(self):
        with AvaClient(URL, "reader", KEY) as client:
            self.assertEqual(client.tables()["tables"][0]["name"], "sales")
            self.assertIn("columns", client.describe("sales"))
            self.assertEqual(report(pages(client)), (2, 9))
            self.assertTrue(client.cancel("q1")["cancelled"])
            self.assertEqual(context(client, "sample", "reader").manifest_id, "m1")
        self.assertIsNone(client.session_id)
        self.assertEqual(len(self.calls), 12)

    def test_key_binding(self):
        self.mode = "key"
        with AvaClient(URL, api_key=KEY) as client:
            self.assertEqual(len(list(pages(client))), 2)
            with self.assertRaises(AvaClientError):
                client.tables()
        self.assertNotIn("logout", self.calls)
        self.assertNotIn("tables", self.calls)

    def test_bind_errors_stop_before_query(self):
        self.mode = "key"
        for failure, code in (("denied", 403), ("missing", 502), ("redirect", 302)):
            self.fail = failure
            with self.assertRaises(AvaClientError) as caught:
                AvaClient(URL, api_key=KEY)
            self.assertEqual(caught.exception.status, code)
        self.assertEqual(self.calls, {"bindSession"})

    def test_unregistered_evidence(self):
        self.mode = "key"
        self.fail = "registration"
        with AvaClient(URL, api_key=KEY) as client:
            with self.assertRaises(AvaClientError):
                context(client, "sample", "reader")
        self.assertNotIn("manifest", self.calls)

    def test_invalid_plan_and_url(self):
        with self.assertRaises(PlanInvalid):
            from_json("{}")
        with self.assertRaises(ValueError):
            AvaClient("http://workspace.example", api_key=KEY)

    def test_tools_and_plan_schema(self):
        tools = json.loads((ROOT / "mcp" / "tools.json").read_text(encoding="utf-8"))["tools"]
        self.assertEqual(len(tools), 11)
        self.assertTrue(all(t["input"]["type"] == "object" for t in tools.values()))
        import ava_client
        schema = "context_plan_v1.json"
        self.assertEqual((Path(ava_client.__file__).parent / "schemas" / schema).read_bytes(),
                         (ROOT / "schemas" / schema).read_bytes())
        self.assertEqual(validate(sales_plan("sample", "analyst").to_dict()), [])
