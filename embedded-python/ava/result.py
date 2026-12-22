"""Row-returning query result over a catalog table name."""
from __future__ import annotations

import contextlib
import io
from typing import Any, Dict, List, Optional, Sequence, Tuple

import avapy as _avapy

from ava._encode import encode_column, schema_of

Row = Tuple[Any, ...]


class Result:
    def __init__(
        self,
        table: str,
        nrows: Optional[int] = None,
        sql: Optional[str] = None,
        user: str = "python_user",
    ):
        self.table = table
        self._sql = sql
        self.user = user
        self._cursor = 0
        if nrows is None and table and _avapy.HasTable(table):
            self.nrows = int(_avapy.GetTable(table).count())
        else:
            self.nrows = int(nrows or 0)

    @property
    def sql(self) -> Optional[str]:
        return self._sql

    @property
    def schema(self) -> List[Dict[str, Any]]:
        if not self.table or not _avapy.HasTable(self.table):
            return []
        return schema_of(_avapy.GetTable(self.table))

    def _tbl(self):
        if not self.table or not _avapy.HasTable(self.table):
            raise ValueError("result table is gone")
        return _avapy.GetTable(self.table)

    def _rows(self, offset: int, n: int) -> List[Row]:
        tbl = self._tbl()
        names = list(tbl.colnames())
        if not names:
            return []
        cols = [encode_column(tbl, name, offset, n) for name in names]
        count = len(cols[0]) if cols else 0
        return [tuple(cols[j][i] for j in range(len(cols))) for i in range(count)]

    def fetchall(self) -> List[Row]:
        rows = self._rows(self._cursor, -1)
        self._cursor = self.nrows
        return rows

    def fetchmany(self, n: int = 1) -> List[Row]:
        if n is None or int(n) < 0:
            return self.fetchall()
        n = int(n)
        rows = self._rows(self._cursor, n)
        self._cursor += len(rows)
        return rows

    def fetchone(self) -> Optional[Row]:
        rows = self.fetchmany(1)
        return rows[0] if rows else None

    def to_pandas(self):
        return _avapy.TableToDataFrame(self.table)

    def to_numpy(self):
        tbl = self._tbl()
        out = {}
        for name in list(tbl.colnames()):
            col = tbl.column(name)
            out[name] = _avapy.ColToNumpy(col, True)
        return out

    def to_arrow(self):
        try:
            import pyarrow as pa  # noqa: F401
        except ImportError as exc:
            raise ImportError("Result.to_arrow() requires pyarrow") from exc
        if hasattr(_avapy, "TableToArrow"):
            return _avapy.TableToArrow(self.table)
        tbl = self._tbl()
        data = {}
        for name in list(tbl.colnames()):
            data[name] = encode_column(tbl, name, 0, -1)
        return pa.table(data)

    def to_polars(self):
        try:
            import polars as pl
        except ImportError as exc:
            raise ImportError("Result.to_polars() requires polars") from exc
        try:
            return pl.from_arrow(self.to_arrow())
        except Exception:
            return pl.from_pandas(self.to_pandas())

    def __arrow_c_stream__(self, requested_schema=None):
        table = self.to_arrow()
        fn = getattr(table, "__arrow_c_stream__", None)
        if fn is None:
            raise TypeError("pyarrow.Table has no __arrow_c_stream__ (need pyarrow >= 14)")
        if requested_schema is None:
            return fn()
        return fn(requested_schema)

    def explain(self) -> Dict[str, Any]:
        if not self._sql:
            return {"table": self.table, "nrows": self.nrows}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            _avapy.asql_checked("EXPLAIN " + self._sql)
        return {"sql": self._sql, "plan_text": buf.getvalue(), "table": self.table, "nrows": self.nrows}

    def drop(self) -> None:
        if self.table and _avapy.HasTable(self.table):
            _avapy.asql_checked("DROP TABLE " + self.table)
        self.table = ""
        self.nrows = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            self.drop()
        except Exception:
            pass
        return False

    def __iter__(self):
        return iter(self.fetchall())

    def __len__(self):
        return int(self.nrows)
