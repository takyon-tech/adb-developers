"""Bind qmark (?) and named (:name) parameters. No avapy import.

Keep in sync with gui/web/backend/app/services/sql_params.py.
"""
from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any, Mapping, Sequence, Union

Params = Union[Sequence[Any], Mapping[str, Any], None]


def sql_literal(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(int(value))
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return "NULL"
        return repr(float(value))
    if isinstance(value, datetime):
        return "'" + value.strftime("%Y-%m-%d %H:%M:%S") + "'"
    if isinstance(value, date):
        return "'" + value.isoformat() + "'"
    if isinstance(value, bytes):
        raise TypeError("bytes parameters are not supported")
    return "'" + str(value).replace("'", "''") + "'"


def _skip_string(sql: str, i: int) -> int:
    n = len(sql)
    q = sql[i]
    i += 1
    if q == "'":
        while i < n:
            if sql[i] == "'" and i + 1 < n and sql[i + 1] == "'":
                i += 2
                continue
            if sql[i] == "'":
                return i + 1
            i += 1
        return n
    if q == '"':
        while i < n:
            if sql[i] == '"':
                return i + 1
            i += 1
        return n
    return i


def _next_code(sql: str, i: int) -> int:
    n = len(sql)
    while i < n:
        if sql.startswith("--", i):
            nl = sql.find("\n", i)
            i = n if nl < 0 else nl + 1
            continue
        if sql.startswith("/*", i):
            end = sql.find("*/", i + 2)
            i = n if end < 0 else end + 2
            continue
        if sql[i] in ("'", '"'):
            i = _skip_string(sql, i)
            continue
        break
    return i


def bind_qmark(sql: str, params: Sequence[Any]) -> str:
    out = []
    i = 0
    n = len(sql)
    k = 0
    while i < n:
        if sql.startswith("--", i):
            nl = sql.find("\n", i)
            end = n if nl < 0 else nl + 1
            out.append(sql[i:end])
            i = end
            continue
        if sql.startswith("/*", i):
            end = sql.find("*/", i + 2)
            end = n if end < 0 else end + 2
            out.append(sql[i:end])
            i = end
            continue
        if sql[i] in ("'", '"'):
            j = _skip_string(sql, i)
            out.append(sql[i:j])
            i = j
            continue
        if sql[i] == "?":
            if k >= len(params):
                raise ValueError("not enough parameters for qmark placeholders")
            out.append(sql_literal(params[k]))
            k += 1
            i += 1
            continue
        out.append(sql[i])
        i += 1
    if k != len(params):
        raise ValueError("too many parameters for qmark placeholders (%d unused)" % (len(params) - k))
    return "".join(out)


def bind_named(sql: str, params: Mapping[str, Any]) -> str:
    keys = sorted(params.keys(), key=lambda s: (-len(s), s))
    for name in keys:
        if not name or not (name[0].isalpha() or name[0] == "_"):
            raise ValueError("invalid parameter name %r" % name)
    out = []
    i = 0
    n = len(sql)
    used = set()
    while i < n:
        if sql.startswith("--", i):
            nl = sql.find("\n", i)
            end = n if nl < 0 else nl + 1
            out.append(sql[i:end])
            i = end
            continue
        if sql.startswith("/*", i):
            end = sql.find("*/", i + 2)
            end = n if end < 0 else end + 2
            out.append(sql[i:end])
            i = end
            continue
        if sql[i] in ("'", '"'):
            j = _skip_string(sql, i)
            out.append(sql[i:j])
            i = j
            continue
        if sql[i] == ":" and i + 1 < n and (sql[i + 1].isalpha() or sql[i + 1] == "_"):
            j = i + 1
            while j < n and (sql[j].isalnum() or sql[j] == "_"):
                j += 1
            name = sql[i + 1 : j]
            if name not in params:
                raise ValueError("missing named parameter :%s" % name)
            out.append(sql_literal(params[name]))
            used.add(name)
            i = j
            continue
        out.append(sql[i])
        i += 1
    missing = [k for k in params if k not in used]
    if missing:
        raise ValueError("unused named parameters: %s" % ", ".join(sorted(missing)))
    return "".join(out)


def bind_params(sql: str, params: Params) -> str:
    if params is None:
        return sql
    if isinstance(params, Mapping):
        return bind_named(sql, params)
    if isinstance(params, (list, tuple)):
        return bind_qmark(sql, params)
    raise TypeError("params must be list, tuple, dict, or None")
