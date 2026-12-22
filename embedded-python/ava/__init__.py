"""AVA in-process façade (Result / DB-API / scan / catalog).

This package does **not** import the C++ `avapy` extension until
`install()` / `connect()` / `sql()`. Safe to import `_params` from Flask.

    import avapy            # MUST be first in engine scripts
    import ava              # patches avapy.connect when avapy is already loaded
    con = avapy.connect()
    df = con.sql("SELECT ticker FROM prices WHERE dt = ?", ["2024-01-02"]).to_pandas()
"""
import sys

from ava._params import bind_params  # noqa: F401  # no avapy

__all__ = [
    "Connection",
    "Result",
    "asql",
    "asql_checked",
    "bind_params",
    "connect",
    "install",
    "sql",
]


def install():
    """Import avapy (if needed) and replace connect/Connection/Result."""
    import avapy as _avapy

    from ava.connection import Connection, connect as _connect, sql as _sql
    from ava.result import Result

    _avapy.connect = _connect
    _avapy.Connection = Connection
    _avapy.Result = Result
    _avapy.sql = _sql
    globals()["Connection"] = Connection
    globals()["Result"] = Result
    globals()["connect"] = _connect
    globals()["sql"] = _sql
    globals()["asql"] = getattr(_avapy, "asql", None)
    globals()["asql_checked"] = getattr(_avapy, "asql_checked", None)
    return _avapy


def connect(*args, **kwargs):
    install()
    from ava.connection import connect as _connect

    return _connect(*args, **kwargs)


def sql(query, params=None):
    install()
    from ava.connection import sql as _sql

    return _sql(query, params)


if "avapy" in sys.modules:
    install()


def __getattr__(name):
    if name == "context":
        import importlib
        return importlib.import_module("ava.context")
    if name in ("Connection", "Result", "asql", "asql_checked"):
        install()
        return globals()[name]
    raise AttributeError("module %r has no attribute %r" % (__name__, name))
