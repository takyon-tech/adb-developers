"""Optional SQLAlchemy dialect: create_engine('ava://').

    from sqlalchemy.dialects import registry
    registry.register("ava", "ava.dialect", "AvaDialect")
    engine = create_engine("ava://")
"""
from __future__ import annotations

try:
    from sqlalchemy.engine import default as _sa_default

    _Base = _sa_default.DefaultDialect
except ImportError:
    _Base = object


class AvaDialect(_Base):
    name = "ava"
    driver = "dbapi"
    paramstyle = "qmark"
    supports_alter = False
    supports_unicode_statements = True
    supports_unicode_binds = True
    supports_statement_cache = True
    supports_native_boolean = True
    default_paramstyle = "qmark"

    @classmethod
    def dbapi(cls):
        from ava import dbapi

        return dbapi

    @classmethod
    def import_dbapi(cls):
        return cls.dbapi()

    def create_connect_args(self, url):
        kwargs = {}
        password = getattr(url, "password", None)
        if password:
            kwargs["principal_token"] = password
        return [], kwargs

    def get_schema_names(self, connection, **kw):
        return ["public"]

    def has_table(self, connection, table_name, schema=None, **kw):
        cur = connection.connection.cursor()
        try:
            cur.execute("SELECT 1 FROM %s LIMIT 1" % table_name)
            return True
        except Exception:
            return False

    def do_commit(self, dbapi_connection):
        dbapi_connection.commit()

    def do_rollback(self, dbapi_connection):
        dbapi_connection.rollback()


def register():
    try:
        from sqlalchemy.dialects import registry

        registry.register("ava", "ava.dialect", "AvaDialect")
        registry.register("ava.dbapi", "ava.dialect", "AvaDialect")
    except ImportError:
        return False
    return True
