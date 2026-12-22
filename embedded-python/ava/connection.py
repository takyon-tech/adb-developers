"""Process-catalog Connection. Does not isolate; close() drops tracked temps only."""
from __future__ import annotations

from typing import Any, List, Optional

import avapy as _avapy

from ava._ident import require_ident, temp_name
from ava._params import Params, bind_params
from ava._rewrite import (
    csv_load_sql,
    find_read_scans,
    is_row_query,
    parse_copy_to,
    parquet_export_sql,
    parquet_import_sql,
    replace_read_scans,
    rewrite_information_schema,
    strip_sql,
    virtual_splay_sql,
)
from ava.catalog import refresh_information_schema
from ava.result import Result


class Connection:
    def __init__(self, principal_token=None):
        self._closed = False
        self._temps: List[str] = []
        self._session = None
        if principal_token:
            self._session = _avapy.open_session("ava", principal_token=principal_token)
            self._session.__enter__()

    def _check(self) -> None:
        if self._closed:
            raise RuntimeError("connection is closed")

    def _asql(self, text: str) -> None:
        if self._session is not None:
            self._session.asql_checked(text)
        else:
            _avapy.asql_checked(text)

    def _ctas(self, text: str):
        if self._session is not None:
            return self._session.execute_ctas(text)
        return _avapy.execute_ctas(text)

    def execute(self, sql: str, params: Params = None) -> None:
        self._check()
        text = bind_params(strip_sql(sql), params)
        copy = parse_copy_to(text)
        if copy is not None:
            table, path, fmt = copy
            self._asql(parquet_export_sql(table, path, fmt))
            return
        self._asql(text)

    def sql(self, sql: str, params: Params = None) -> Result:
        self._check()
        text = bind_params(strip_sql(sql), params)
        copy = parse_copy_to(text)
        if copy is not None:
            table, path, fmt = copy
            self._asql(parquet_export_sql(table, path, fmt))
            return Result(table="", nrows=0, sql=text)

        scans = find_read_scans(text)
        scan_names = []
        for _match, fmt, path in scans:
            name = temp_name("s")
            if fmt == "CSV":
                self._asql(csv_load_sql(path, name))
            else:
                self._asql(parquet_import_sql(path, name))
            scan_names.append(name)
            self._temps.append(name)
        if scan_names:
            text = replace_read_scans(text, scan_names)

        if "information_schema." in text.lower():
            refresh_information_schema()
            text = rewrite_information_schema(text)

        if not is_row_query(text):
            self._asql(text)
            return Result(table="", nrows=0, sql=text)

        d = self._ctas(text)
        table = d["table"]
        self._temps.append(table)
        return Result(table=table, nrows=int(d["nrows"]), sql=text)

    def mode(self, action: str = "status") -> str:
        """Inspect or select this session's SQL assistant model."""
        self._check()
        return (self._session or _avapy).mode(action)

    def ask(self, question: str, **options):
        """Prepare or explicitly execute a checked native read."""
        self._check()
        return (self._session or _avapy).ask(question, **options)

    def run_draft(self, draft):
        self._check()
        return (self._session or _avapy).run_draft(draft)

    def reset_ask(self):
        self._check()
        (self._session or _avapy).reset_ask()

    def tables(self) -> List[str]:
        self._check()
        return list(_avapy.ListTables())

    def describe(self, name: str) -> Result:
        self._check()
        require_ident(name, "table")
        if not _avapy.HasTable(name):
            raise ValueError("table not found: %s" % name)
        return self.sql(
            "SELECT '%s' AS table_name, COUNT(*) AS nrows FROM %s" % (name.replace("'", "''"), name)
        )

    def load(
        self,
        path: str,
        name: str,
        format: Optional[str] = None,
        virtual: bool = False,
        delimiter: str = ",",
        header: bool = True,
    ) -> None:
        self._check()
        require_ident(name, "table")
        fmt = (format or "").lower()
        if virtual:
            self._asql(virtual_splay_sql(path, name))
            return
        if fmt in ("csv", "flat"):
            self._asql(csv_load_sql(path, name, delimiter=delimiter, header=header))
            return
        if fmt in ("parquet", "pq"):
            self._asql(parquet_import_sql(path, name))
            return
        _avapy.LoadTable(path, name)

    def scan_csv(self, path: str, name: Optional[str] = None, delimiter: str = ",", header: bool = True) -> str:
        self._check()
        ident = name or temp_name("s")
        require_ident(ident, "scan table")
        self._asql(csv_load_sql(path, ident, delimiter=delimiter, header=header))
        self._temps.append(ident)
        return ident

    def scan_parquet(self, path: str, name: Optional[str] = None) -> str:
        self._check()
        ident = name or temp_name("s")
        require_ident(ident, "scan table")
        self._asql(parquet_import_sql(path, ident))
        self._temps.append(ident)
        return ident

    def copy_to(self, table: str, path: str, format: str = "parquet") -> None:
        self._check()
        self._asql(parquet_export_sql(table, path, format))

    def register(self, name: str, obj: Any) -> None:
        self._check()
        require_ident(name, "table")
        df = _as_pandas(obj)
        ok = _avapy.DataFrameToTable(df, name)
        if not ok:
            raise RuntimeError("failed to register table %s" % name)

    def refresh_catalog(self) -> None:
        self._check()
        refresh_information_schema()

    def interrupt(self) -> None:
        self._check()
        cancel = getattr(_avapy, "CancelQuery", None)
        running = getattr(_avapy, "RunningQueries", None)
        if cancel is None or running is None:
            raise RuntimeError("avapy.CancelQuery is not bound; rebuild avapy (F3)")
        n = 0
        for row in running() or []:
            qid = row[0] if isinstance(row, (list, tuple)) else row
            if qid and cancel(qid):
                n += 1
        if n == 0:
            last = getattr(_avapy, "LastQueryId", lambda: "")()
            if last:
                cancel(last)

    def close(self) -> None:
        for name in list(self._temps):
            try:
                if name and _avapy.HasTable(name):
                    self._asql("DROP TABLE " + name)
            except Exception:
                pass
        self._temps = []
        if self._session is not None:
            try:
                self._session.__exit__(None, None, None)
            except Exception:
                pass
            self._session.close()
            self._session = None
        self._closed = True

    def __enter__(self) -> "Connection":
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


def connect(principal_token=None) -> Connection:
    return Connection(principal_token)


def sql(query: str, params: Params = None) -> Result:
    return connect().sql(query, params)


def _as_pandas(obj: Any):
    mod = type(obj).__module__ or ""
    if mod.startswith("pandas") and hasattr(obj, "columns"):
        return obj
    to_pandas = getattr(obj, "to_pandas", None)
    if callable(to_pandas):
        return to_pandas()
    if isinstance(obj, dict):
        import pandas as pd

        return pd.DataFrame(obj)
    raise TypeError("register() expects a pandas/polars/Arrow table or a dict of columns")
