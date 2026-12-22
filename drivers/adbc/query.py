"""Test the driver, including transfer of a real Arrow result to Python."""
import avapy
from avapy import asql
import os
from pathlib import Path


def query():
    import adbc_driver_manager as adm
    import pyarrow as pa

    driver = (Path(os.environ["ORHOME"]) / "lib/libadbc_driver_ava.so").resolve(strict=True)
    with adm.AdbcDatabase(driver=str(driver)) as db, adm.AdbcConnection(db) as connection:
        with adm.AdbcStatement(connection) as statement:
            statement.set_sql_query("SELECT 7 AS n")
            stream, _ = statement.execute_query()
            try:
                with pa.RecordBatchReader._import_from_c(stream.address) as reader:
                    rows = reader.read_all().column(0).to_pylist()
            except pa.ArrowException as exc:
                raise SystemExit("Query submitted but no readable Arrow stream. Check the engine's Arrow export support and driver version.") from exc
            if rows != [7]:
                raise RuntimeError("Unexpected ADBC result")
            print("Arrow returned 7")


if __name__ == "__main__":
    asql("/fw on")
    asql("/v off")
    asql("/pl 8")
    query()
