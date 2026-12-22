"""Column extract for Result.fetch*. Imports avapy inside functions."""
from __future__ import annotations

import math
from datetime import date
from typing import Any, List

LONG_NAN = 9223372036854775807
INT_NAN = 2147483647
SHORT_NAN = 32767
UINT_NAN = 4294967295
USHORT_NAN = 65535
ULONG_NAN = 18446744073709551615

DT_DOUBLE, DT_FLOAT, DT_INT, DT_UINT = 0, 1, 2, 3
DT_SHORT, DT_USHORT, DT_LONG, DT_ULONG = 4, 5, 6, 7
DT_CHAR, DT_VARCHAR, DT_DATE, DT_TIME = 8, 9, 10, 11
DT_BOOL, DT_DATETIME, DT_TOKEN, DT_VIRTUAL, DT_VECTYPE = 12, 13, 14, 15, 16

TYPE_NAMES = {
    DT_DOUBLE: "DOUBLE",
    DT_FLOAT: "FLOAT",
    DT_INT: "INT",
    DT_UINT: "UINT",
    DT_SHORT: "SHORT",
    DT_USHORT: "USHORT",
    DT_LONG: "LONG",
    DT_ULONG: "ULONG",
    DT_CHAR: "CHAR",
    DT_VARCHAR: "VARCHAR",
    DT_DATE: "DATE",
    DT_TIME: "TIME",
    DT_BOOL: "BOOL",
    DT_DATETIME: "DATETIME",
    DT_TOKEN: "TOKEN",
    DT_VIRTUAL: "VIRTUAL",
    DT_VECTYPE: "VECTYPE",
}

UNSUPPORTED = {DT_TOKEN, DT_VIRTUAL}


def _null_int(v, nan):
    if v == nan:
        return None
    return v


def _date_iso(v: int):
    if v == LONG_NAN - 305:
        return None
    try:
        return date.fromordinal(int(v)).isoformat()
    except (ValueError, OverflowError):
        return None


def encode_column(tbl, name: str, offset: int = 0, n: int = -1) -> List[Any]:
    import avapy as A

    col = tbl.column(name)
    dtype = int(col.type())
    if n < 0:
        total = int(tbl.count())
        start = 0 if offset < 0 else offset
        if start > total:
            start = total
        n_eff = total - start
    else:
        n_eff = n
    if dtype in UNSUPPORTED:
        return [None] * max(n_eff, 0)
    if dtype == DT_DOUBLE:
        raw = A.ColToDouble(col, offset, n)
        return [None if (isinstance(x, float) and math.isnan(x)) else x for x in raw]
    if dtype == DT_FLOAT:
        raw = A.ColToFloat(col, offset, n)
        return [None if (isinstance(x, float) and math.isnan(x)) else float(x) for x in raw]
    if dtype == DT_INT:
        return [_null_int(x, INT_NAN) for x in A.ColToInt(col, offset, n)]
    if dtype == DT_UINT:
        return [_null_int(x, UINT_NAN) for x in A.ColToUInt(col, offset, n)]
    if dtype == DT_SHORT:
        return [_null_int(x, SHORT_NAN) for x in A.ColToShort(col, offset, n)]
    if dtype == DT_USHORT:
        return [_null_int(x, USHORT_NAN) for x in A.ColToUShort(col, offset, n)]
    if dtype == DT_LONG:
        return [_null_int(x, LONG_NAN) for x in A.ColToLong(col, offset, n)]
    if dtype == DT_ULONG:
        return [_null_int(x, ULONG_NAN) for x in A.ColToULong(col, offset, n)]
    if dtype == DT_BOOL:
        return [bool(x) for x in A.ColToBool(col, offset, n)]
    if dtype in (DT_CHAR, DT_VARCHAR):
        return list(A.ColToString(col, offset, n))
    if dtype == DT_DATE:
        return [_date_iso(int(x)) for x in A.ColToDate(col, offset, n)]
    if dtype == DT_TIME:
        raw = A.ColToTime(col, offset, n)
        out = []
        for t in raw:
            ms = int(t.total_seconds() * 1000) if hasattr(t, "total_seconds") else int(t)
            if ms >= 86400000:
                out.append(None)
            else:
                hh, rem = divmod(ms, 3600000)
                mm, rem = divmod(rem, 60000)
                ss, milli = divmod(rem, 1000)
                out.append("%02d:%02d:%02d.%03d" % (hh, mm, ss, milli))
        return out
    if dtype == DT_DATETIME:
        iso = getattr(A, "ColToDateTimeIso", None)
        if iso is None:
            return [None] * max(n_eff, 0)
        return list(iso(col, offset, n))
    if dtype == DT_VECTYPE:
        fn = getattr(A, "ColToVector", None)
        if fn is None:
            return [None] * max(n_eff, 0)
        raw = fn(col, offset, n)
        out = []
        for vec in raw:
            if not vec:
                out.append(None)
            else:
                out.append([float(x) for x in vec])
        return out
    return [None] * max(n_eff, 0)


def schema_of(tbl):
    out = []
    for name in list(tbl.colnames()):
        col = tbl.column(name)
        tid = int(col.type())
        out.append({"name": name, "type_id": tid, "type": TYPE_NAMES.get(tid, "UNKNOWN")})
    return out
