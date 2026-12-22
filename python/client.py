"""Workspace REST client. Cookie JWT + CSRF. No avapy import."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar
from typing import Any, Dict, Mapping, Optional, Sequence, Union


class AvaClientError(Exception):
    def __init__(self, status: int, payload: Any, message: str = ""):
        self.status = status
        self.payload = payload
        super().__init__(message or ("HTTP %s: %s" % (status, payload)))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not forward a workspace credential to a redirected request."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class AvaClient:
    def __init__(
        self,
        base_url: str,
        username: Optional[str] = None,
        password: Optional[str] = None,
        timeout: int = 120,
        api_key: Optional[str] = None,
    ):
        url = urllib.parse.urlsplit(base_url)
        if (not url.hostname or url.username is not None or url.query or url.fragment
                or (url.scheme != "https" and not (
                    url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}))):
            raise ValueError("Use an HTTPS workspace URL or a loopback HTTP test server")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session_id: Optional[str] = None
        self.api_key = api_key
        self.sql_mode = None
        self._cj = CookieJar()
        self._opener = urllib.request.build_opener(_NoRedirect(), urllib.request.HTTPCookieProcessor(self._cj))
        if api_key:
            self._bind()
        elif username and password:
            self.login(username, password)

    def _bind(self) -> None:
        binding = self._json("POST", "/v1/sessions", {})
        sid = binding.get("session_id") if isinstance(binding, dict) else None
        if not isinstance(sid, str) or not sid.strip() or sid in {".", ".."}:
            raise AvaClientError(502, None, "Workspace returned no usable session ID")
        self.session_id = sid

    def login(self, username: str, password: str) -> Dict[str, Any]:
        if self.api_key:
            raise ValueError("Use a separate client for cookie authentication")
        self.session_id = None
        self._cj.clear()
        try:
            body = self._json("POST", "/api/auth/login", {"username": username, "password": password}, csrf=False)
            self._bind()
            return body
        except Exception:
            self._cj.clear()
            raise

    def close(self) -> None:
        try:
            if self.session_id and not self.api_key:
                self._json("POST", "/api/auth/logout", {})
        except AvaClientError:
            pass
        finally:
            self._cj.clear()
            self.session_id = None
            self.api_key = None

    def execute(
        self,
        sql: str,
        params: Union[Sequence[Any], Mapping[str, Any], None] = None,
        limit: int = 1000,
        offset: int = 0,
    ) -> Dict[str, Any]:
        if not self.session_id:
            raise AvaClientError(401, None, "not logged in")
        payload = {"sql": sql, "limit": int(limit), "offset": int(offset)}
        if params is not None:
            payload["params"] = list(params) if isinstance(params, tuple) else params
        path = "/v1/sessions/%s/queries" % urllib.parse.quote(self.session_id, safe="")
        return self._json("POST", path, payload)

    def cancel(self, query_id: str) -> Dict[str, Any]:
        if not self.session_id:
            raise AvaClientError(401, None, "not logged in")
        path = "/v1/sessions/%s/queries/%s/cancel" % (
            urllib.parse.quote(self.session_id, safe=""),
            urllib.parse.quote(query_id, safe=""),
        )
        return self._json("POST", path, {})

    def page(self, query_id: str, offset: int = 0, limit: int = 1000) -> Dict[str, Any]:
        if not self.session_id:
            raise AvaClientError(401, None, "not logged in")
        q = urllib.parse.urlencode({"offset": int(offset), "limit": int(limit)})
        path = "/v1/sessions/%s/queries/%s?%s" % (
            urllib.parse.quote(self.session_id, safe=""),
            urllib.parse.quote(query_id, safe=""),
            q,
        )
        return self._json("GET", path)

    def _plan_body(self, plan: Any) -> Dict[str, Any]:
        if hasattr(plan, "to_dict"):
            body = plan.to_dict()
        else:
            body = plan
        return {"plan": body}

    def validate_context(self, plan: Any) -> Dict[str, Any]:
        """Check the plan against the workspace without running it."""
        return self._json("POST", "/v1/context/validate", self._plan_body(plan))

    def explain_context(self, plan: Any) -> Dict[str, Any]:
        """Inspect the workspace's interpretation of the plan."""
        return self._json("POST", "/v1/context/explain", self._plan_body(plan))

    def run_context(self, plan: Any, into: Optional[str] = None):
        """POST /v1/context/run and parse the summary into a ContextPackage."""
        from ava_client.context_result import ContextPackage

        payload = self._plan_body(plan)
        if into is not None:
            payload["into"] = into
        reply = self._json("POST", "/v1/context/run", payload)
        if isinstance(reply, dict) and "manifest_id" not in reply and isinstance(reply.get("summary"), dict):
            reply = reply["summary"]
        if isinstance(reply, dict) and reply.get("registered") is False:
            raise AvaClientError(200, reply, "Context ran but evidence registration failed. Check the run before retrying.")
        return ContextPackage.from_summary(reply)

    def manifest(self, manifest_id: str) -> Dict[str, Any]:
        """Fetch the evidence record for an authorized context run."""
        path = "/v1/context/manifests/%s" % urllib.parse.quote(manifest_id, safe="")
        return self._json("GET", path)

    def tables(self) -> Dict[str, Any]:
        if self.api_key:
            raise AvaClientError(403, None, "Catalog discovery requires cookie login")
        return self._json("GET", "/v1/catalog/tables")

    def describe(self, name: str) -> Dict[str, Any]:
        if self.api_key:
            raise AvaClientError(403, None, "Catalog discovery requires cookie login")
        path = "/v1/catalog/tables/%s" % urllib.parse.quote(name, safe="")
        return self._json("GET", path)

    def operation(self, operation_id: str, *, path=None, query=None, payload=None, allow_write=False):
        """Call a cataloged JSON operation. Use the named methods for login and session lifecycle."""
        from ava_client.operations import render
        method, url = render(operation_id, path=path, query=query)
        if method != "GET" and allow_write is not True:
            raise ValueError("Review the operation and supply allow_write=True for non-GET requests")
        if payload is not None and (method == "GET" or not isinstance(payload, dict)):
            raise ValueError("Expected a JSON object for a non-GET operation")
        if url.split("?", 1)[0].startswith("/api/auth/"):
            raise ValueError("Manage authentication separately with login() and close()")
        return self._json(method, url, payload)

    def _csrf(self) -> Optional[str]:
        for cookie in self._cj:
            if cookie.name == "csrf_access_token":
                return cookie.value
        return None

    def _json(self, method: str, path: str, payload: Optional[dict] = None, csrf: bool = True) -> Dict[str, Any]:
        url = self.base_url + path
        data = None
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        if self.sql_mode:
            headers["X-AVA-SQL-MODE"] = self.sql_mode
        if method in ("POST", "PUT", "PATCH", "DELETE"):
            data = json.dumps(payload or {}).encode("utf-8")
            headers["Content-Type"] = "application/json"
            token = self._csrf() if csrf and not self.api_key else None
            if token:
                headers["X-CSRF-TOKEN"] = token
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with self._opener.open(req, timeout=self.timeout) as resp:
                raw = resp.read()
                if not raw:
                    return {}
                return json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw = exc.read() if exc.fp else b""
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                body = raw.decode("utf-8", "replace") if raw else {}
            raise AvaClientError(exc.code, body) from exc

    def __enter__(self) -> "AvaClient":
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False
