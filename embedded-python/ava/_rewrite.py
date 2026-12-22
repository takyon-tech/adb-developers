"""SQL rewrites for READ_PARQUET / READ_CSV / information_schema. No avapy import."""
from __future__ import annotations

import re
from typing import List, Tuple

from ava._ident import quote_path, require_ident, temp_name

_HEAD_RE = re.compile(r"^[A-Za-z_]+")
_READ_FN = re.compile(
    r"\bREAD_(PARQUET|CSV)\s*\(\s*'((?:[^']|'')*)'\s*\)",
    re.IGNORECASE,
)
_INFO_SCHEMA = re.compile(
    r"\binformation_schema\.(tables|columns)\b",
    re.IGNORECASE,
)
_COPY_TO = re.compile(
    r"^\s*COPY\s+([A-Za-z_][A-Za-z0-9_]*)\s+TO\s+'((?:[^']|'')*)'"
    r"(?:\s*\(\s*FORMAT\s+([A-Za-z0-9_]+)\s*\))?\s*;?\s*$",
    re.IGNORECASE,
)


def strip_sql(sql: str) -> str:
    text = (sql or "").strip()
    if text.endswith(";"):
        text = text[:-1].rstrip()
    return text


def head_keyword(sql: str) -> str:
    i = 0
    s = sql or ""
    n = len(s)
    while i < n:
        if s[i].isspace():
            i += 1
            continue
        if s.startswith("--", i):
            nl = s.find("\n", i)
            i = n if nl < 0 else nl + 1
            continue
        if s.startswith("/*", i):
            end = s.find("*/", i + 2)
            i = n if end < 0 else end + 2
            continue
        break
    m = _HEAD_RE.match(s[i:])
    return m.group(0).upper() if m else ""


def is_row_query(sql: str) -> bool:
    return head_keyword(sql) in ("SELECT", "WITH")


def rewrite_information_schema(sql: str) -> str:
    def repl(m):
        kind = m.group(1).lower()
        return "information_schema_%s" % kind

    return _INFO_SCHEMA.sub(repl, sql)


def find_read_scans(sql: str) -> List[Tuple[str, str, str]]:
    """Return list of (full_match, format, path)."""
    out = []
    for m in _READ_FN.finditer(sql):
        path = m.group(2).replace("''", "'")
        out.append((m.group(0), m.group(1).upper(), path))
    return out


def replace_read_scans(sql: str, names: List[str]) -> str:
    i = 0

    def repl(_m):
        nonlocal i
        name = names[i]
        i += 1
        return name

    return _READ_FN.sub(repl, sql)


def parse_copy_to(sql: str):
    m = _COPY_TO.match(strip_sql(sql) + "")
    if not m:
        return None
    table = require_ident(m.group(1), "COPY table")
    path = m.group(2).replace("''", "'")
    fmt = (m.group(3) or "parquet").lower()
    return table, path, fmt


def csv_load_sql(path: str, name: str, delimiter: str = ",", header: bool = True) -> str:
    require_ident(name, "scan table")
    delim = delimiter.replace("'", "''")
    hdr = "true" if header else "false"
    return ".load '%s' AS %s parameter(format=flat, delimiter='%s', header=%s)" % (
        quote_path(path),
        name,
        delim,
        hdr,
    )


def parquet_import_sql(path: str, name: str) -> str:
    require_ident(name, "scan table")
    return ".import from file PATH='%s' FORMAT='parquet' AS %s" % (quote_path(path), name)


def parquet_export_sql(table: str, path: str, fmt: str = "parquet") -> str:
    require_ident(table, "export table")
    return ".export to file FROM %s PATH='%s' FORMAT='%s'" % (
        table,
        quote_path(path),
        fmt.replace("'", "''"),
    )


def virtual_splay_sql(path: str, name: str) -> str:
    require_ident(name, "load table")
    return (
        ".load '%s' AS %s parameter(format=binary, element=column, load_method=virtual)"
        % (quote_path(path), name)
    )


def alloc_scan_name(_path: str) -> str:
    return temp_name("s")
