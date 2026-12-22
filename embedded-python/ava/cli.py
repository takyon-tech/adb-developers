"""ava CLI: sql / tables / load / save. Uses avapy on the engine host."""
from __future__ import annotations

import argparse
import os
import sys


def _boot():
    import avapy  # MUST be first
    from avapy import asql

    asql("/fw on")
    asql("/v off")
    asql("/pl 8")
    return avapy


def cmd_sql(avapy, args):
    from ava.connection import connect

    con = connect()
    sql = args.sql
    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            sql = f.read()
    if not sql:
        raise SystemExit("sql required")
    from ava._rewrite import is_row_query, strip_sql

    text = strip_sql(sql)
    if is_row_query(text):
        r = con.sql(text)
        rows = r.fetchall()
        names = [c["name"] for c in r.schema]
        if names:
            print("\t".join(names))
        for row in rows:
            print("\t".join("" if v is None else str(v) for v in row))
        r.drop()
    else:
        con.execute(text)


def cmd_tables(avapy, _args):
    for name in avapy.ListTables():
        print(name)


def cmd_load(avapy, args):
    from ava.connection import connect

    con = connect()
    con.load(args.path, args.as_name, format=args.format)


def cmd_save(avapy, args):
    from ava.connection import connect

    con = connect()
    con.copy_to(args.table, args.to, format=args.format or "parquet")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    p = argparse.ArgumentParser(prog="ava", description="AVA engine CLI")
    sub = p.add_subparsers(dest="cmd", required=True)
    ps = sub.add_parser("sql")
    ps.add_argument("sql", nargs="?", default="")
    ps.add_argument("-f", "--file")
    sub.add_parser("tables")
    pl = sub.add_parser("load")
    pl.add_argument("path")
    pl.add_argument("--as", dest="as_name", required=True)
    pl.add_argument("--format", default=None)
    psav = sub.add_parser("save")
    psav.add_argument("table")
    psav.add_argument("--to", required=True)
    psav.add_argument("--format", default="parquet")
    args = p.parse_args(argv)
    avapy = _boot()
    if args.cmd == "sql":
        cmd_sql(avapy, args)
    elif args.cmd == "tables":
        cmd_tables(avapy, args)
    elif args.cmd == "load":
        cmd_load(avapy, args)
    elif args.cmd == "save":
        cmd_save(avapy, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
