"""Identifier and path quoting. No avapy import."""
from __future__ import annotations

import re
import uuid

_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def valid_ident(name: str) -> bool:
    return bool(name) and bool(_IDENT_RE.match(name))


def require_ident(name: str, what: str = "identifier") -> str:
    if not valid_ident(name):
        raise ValueError("%s rejected: %r" % (what, name))
    return name


def quote_sql_string(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def quote_path(path: str) -> str:
    return str(path).replace("'", "''")


def temp_name(kind: str = "r") -> str:
    if kind not in ("r", "s", "c", "f"):
        kind = "r"
    return "_ava_%s_%s" % (kind, uuid.uuid4().hex[:12])
