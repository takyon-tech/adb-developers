"""PEP 249 DB-API 2.0 over the process catalog.

    import avapy
    import ava.dbapi as dbapi
    con = dbapi.connect()
    cur = con.cursor()
    cur.execute("SELECT * FROM t WHERE id = ?", [1])
    rows = cur.fetchall()
"""
from __future__ import annotations

from datetime import date, datetime, time
from typing import Optional, Sequence

import avapy as _avapy

from ava._params import Params
from ava.connection import Connection as AvaConnection
from ava.result import Result

apilevel = "2.0"
threadsafety = 1
paramstyle = "qmark"


class DBAPITypeObject:
    def __init__(self, *values):
        self.values = values

    def __eq__(self, other):
        return other in self.values

    def __ne__(self, other):
        return not self.__eq__(other)


STRING = DBAPITypeObject("STRING", "VARCHAR", "CHAR")
BINARY = DBAPITypeObject("BINARY")
NUMBER = DBAPITypeObject("NUMBER", "INT", "LONG", "SHORT", "DOUBLE", "FLOAT")
DATETIME = DBAPITypeObject("DATETIME", "DATE", "TIME")
ROWID = DBAPITypeObject("ROWID")


def Date(year, month, day):
    return date(year, month, day)


def Time(hour, minute, second):
    return time(hour, minute, second)


def Timestamp(year, month, day, hour, minute, second):
    return datetime(year, month, day, hour, minute, second)


def DateFromTicks(ticks):
    return datetime.fromtimestamp(ticks).date()


def TimeFromTicks(ticks):
    return datetime.fromtimestamp(ticks).time()


def TimestampFromTicks(ticks):
    return datetime.fromtimestamp(ticks)


def Binary(data):
    return bytes(data)


class Error(Exception):
    pass


class Warning(Exception):
    pass


class InterfaceError(Error):
    pass


class DatabaseError(Error):
    pass


class InternalError(DatabaseError):
    pass


class OperationalError(DatabaseError):
    pass


class ProgrammingError(DatabaseError):
    pass


class IntegrityError(DatabaseError):
    pass


class DataError(DatabaseError):
    pass


class NotSupportedError(DatabaseError):
    pass


class Cursor:
    arraysize = 1

    def __init__(self, connection: "DBAPIConnection"):
        self.connection = connection
        self._result: Optional[Result] = None
        self.description = None
        self.rowcount = -1
        self.lastrowid = None
        self._closed = False

    def _check(self) -> None:
        if self._closed or self.connection._closed:
            raise InterfaceError("cursor is closed")

    def execute(self, operation: str, parameters: Params = None):
        self._check()
        try:
            from ava._rewrite import is_row_query, strip_sql
            from ava._params import bind_params

            text = bind_params(strip_sql(operation), parameters)
            if is_row_query(text):
                self._result = self.connection._ava.sql(operation, parameters)
                schema = self._result.schema
                self.description = tuple(
                    (c["name"], c.get("type_id"), None, None, None, None, True) for c in schema
                )
                self.rowcount = int(self._result.nrows)
                self.lastrowid = None
            else:
                self.connection._ava.execute(operation, parameters)
                self._result = None
                self.description = None
                self.rowcount = -1
                self.lastrowid = None
        except _avapy.AVAException as exc:
            raise ProgrammingError(str(exc)) from exc
        return self

    def executemany(self, operation: str, seq_of_parameters: Sequence[Params]):
        self._check()
        n = 0
        for parameters in seq_of_parameters:
            self.execute(operation, parameters)
            n += 1
        self.rowcount = n
        return self

    def fetchone(self):
        self._check()
        if self._result is None:
            raise InterfaceError("no result set")
        return self._result.fetchone()

    def fetchmany(self, size: Optional[int] = None):
        self._check()
        if self._result is None:
            raise InterfaceError("no result set")
        if size is None:
            size = self.arraysize
        return self._result.fetchmany(size)

    def fetchall(self):
        self._check()
        if self._result is None:
            raise InterfaceError("no result set")
        return self._result.fetchall()

    def callproc(self, procname, parameters=None):
        raise NotSupportedError("callproc is not supported")

    def nextset(self):
        return None

    def setinputsizes(self, sizes):
        return None

    def setoutputsize(self, size, column=None):
        return None

    def close(self) -> None:
        if self._result is not None:
            try:
                self._result.drop()
            except Exception:
                pass
            self._result = None
        self._closed = True

    def __iter__(self):
        return self

    def __next__(self):
        row = self.fetchone()
        if row is None:
            raise StopIteration
        return row

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


class DBAPIConnection:
    def __init__(self, principal_token=None):
        self._ava = AvaConnection(principal_token)
        self._closed = False

    def cursor(self) -> Cursor:
        if self._closed:
            raise InterfaceError("connection is closed")
        return Cursor(self)

    def commit(self) -> None:
        return None

    def rollback(self) -> None:
        return None

    def close(self) -> None:
        if not self._closed:
            self._ava.close()
            self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


def connect(*_args, **kwargs) -> DBAPIConnection:
    """Process catalog. principal_token opens one session for this connection."""
    return DBAPIConnection(kwargs.get("principal_token"))
