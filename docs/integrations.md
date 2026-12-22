# Third-party integrations

## Application clients

Use [Python](../python/README.txt) for scripts and scheduled jobs. The [JavaScript module](../javascript/client.mjs) and [TypeScript declarations](../javascript/client.d.mts) target server-side Node.js. Run `node javascript/query.mjs` with the same workspace environment used by Python. Keep API keys on the server.

```js
import { Workspace } from "./javascript/client.mjs";

const db = new Workspace(process.env.ADB_BASE_URL, process.env.ADB_API_KEY);
await db.bind();
const first = await db.execute("SELECT month FROM sales WHERE region = ?", ["AMER"], 3);
console.log(first.rows);
```

Use `page` and `cancel` with the returned query ID. The module also exposes `validate`, `explain`, `run` and `manifest`. Key authentication does not support interactive catalog calls.

## Reporting and data pipelines

- **SQLite** — [Copy query rows into a local report](../examples/sqlite_export.py) using bound insert parameters. Run with `--live` for the authenticated source. The SQLite database lives in memory.
- **pandas and NumPy** — [Convert an embedded result](../examples/embedded/07_pandas_numpy.py) after aggregating inside ADB. This example copies rows and works best for small results.
- **Airflow or Dagster** — use the Python client inside the task, supply credentials through the scheduler and checkpoint only completed pages. For restarted exports use a stable business key and deduplicate in the destination. No scheduler plugin is required for this pattern.
- **Agent frameworks** — inspect the [MCP input catalog](../mcp/README.md). Keep authorization in the workspace and send only the context the caller is entitled to receive.

## Data entering ADB

The [connector reference](connectors.md) groups Observatory source adapters. For any source, start with a read-only account and a small fixture. Confirm schema, pagination, nulls, timestamp zones and row counts before importing a production table. Record the checkpoint and define how to handle retry and partial failure. A bounded pull does not subscribe to future changes.

## BI and native drivers

| Interface | Direction | Preview boundary |
| --- | --- | --- |
| ODBC as a source | ADB reads a database through an installed source driver | Driver, DSN, network and read grants depend on deployment |
| ODBC or JDBC as a client | A BI tool queries ADB | Build the [JDBC driver](../drivers/README.md) from source. Do not rely on ODBC parameter binding in this preview. Verify metadata discovery and refresh with the intended client. |
| Arrow, Parquet and ADBC | Columnar exchange and driver-based access | Require compatible build features and client dependencies. Test typed batches and release handling before use. |
| Java, .NET, R, native C | Applications use their respective runtime bindings | Use the [public language examples](../drivers/README.md). This preview includes no native libraries or vendor certifications. |

For Power BI or Tableau evaluations, check driver discovery, column types, filters, cancellation and report refresh on the target OS. A successful SQL import from an external database tests a different direction.
