"""Jupyter magics: %load_ext ava.magics then %sql / %%sql.

`import avapy` is performed when the extension loads.

JupySQL can also use the DB-API: `%sql ava://` after `ava.dialect.register()`
and a SQLAlchemy extra. This module is the in-process avapy path.
"""
from __future__ import annotations


def load_ipython_extension(ip):
    from IPython.core.magic import Magics, line_cell_magic, magics_class
    from IPython.core.magic_arguments import argument, magic_arguments, parse_argstring

    import avapy  # noqa: F401  # must be first engine import
    from ava.connection import connect

    @magics_class
    class AvaMagics(Magics):
        def __init__(self, shell=None, **kwargs):
            super().__init__(shell, **kwargs)
            self._con = connect()

        @magic_arguments()
        @argument("-p", "--pandas", action="store_true", help="return pandas DataFrame")
        @argument("-a", "--arrow", action="store_true", help="return pyarrow Table")
        @argument("sql", nargs="*", help="SQL for line magic")
        @line_cell_magic
        def sql(self, line, cell=None):
            args = parse_argstring(self.sql, line)
            stmt = cell if cell is not None else " ".join(args.sql)
            if not stmt or not stmt.strip():
                return None
            result = self._con.sql(stmt)
            if args.arrow:
                out = result.to_arrow()
            elif args.pandas or cell is not None:
                out = result.to_pandas()
            else:
                out = result.fetchall()
            return out

    ip.register_magics(AvaMagics)
