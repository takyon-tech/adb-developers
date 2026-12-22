"""information_schema_* catalog tables materialised from ListTables/GetTable."""
from __future__ import annotations

from typing import List

import avapy as _avapy

from ava._encode import TYPE_NAMES


_TABLES = "information_schema_tables"
_COLUMNS = "information_schema_columns"


def refresh_information_schema() -> None:
    names: List[str] = []
    nrows: List[int] = []
    col_table: List[str] = []
    col_name: List[str] = []
    col_type: List[str] = []
    col_type_id: List[int] = []
    for name in list(_avapy.ListTables()):
        if name in (_TABLES, _COLUMNS) or name.startswith("information_schema_"):
            continue
        names.append(name)
        tbl = _avapy.GetTable(name)
        nrows.append(int(tbl.count()))
        for cname in list(tbl.colnames()):
            col = tbl.column(cname)
            tid = int(col.type())
            col_table.append(name)
            col_name.append(cname)
            col_type_id.append(tid)
            col_type.append(TYPE_NAMES.get(tid, "UNKNOWN"))
    _replace(_TABLES, {"table_name": names, "nrows": nrows})
    _replace(
        _COLUMNS,
        {
            "table_name": col_table,
            "column_name": col_name,
            "data_type": col_type,
            "type_id": col_type_id,
        },
    )


def _replace(name: str, cols: dict) -> None:
    if _avapy.HasTable(name):
        _avapy.asql_checked("DROP TABLE " + name)
    _avapy.CreateTable(name)
    n = 0
    for values in cols.values():
        n = max(n, len(values))
        break
    if n == 0:
        return
    for colname, values in cols.items():
        seq = list(values)
        if seq and all(isinstance(v, int) and not isinstance(v, bool) for v in seq):
            dtype = _avapy.dtype.LONG
        elif seq and all(isinstance(v, float) for v in seq):
            dtype = _avapy.dtype.DOUBLE
        else:
            dtype = _avapy.dtype.VARCHAR
            seq = ["" if v is None else str(v) for v in seq]
        _avapy.AddColumn(seq, dtype, colname, name)
