# Build with ADB

Use **ADB Observatory** over HTTPS or run SQL in your process with **ADB Core**. **ADB ACE** builds governed context for applications and agents. Start with the interface your application uses.

[Download v1.2.1-rc.2](https://github.com/takyon-tech/adb-developers/releases/tag/v1.2.1-rc.2) · [What was tested](docs/compatibility.md) · [Release notes](CHANGELOG.md)

| Interface | What you can use |
|---|---|
| C and C++ | [35 exported functions](native/functions.md), [headers, session and result examples](native/README.md) |
| Native Python | [89 avapy callables](native/avapy.md) and a [runtime check](native/check.py) |
| Python SDKs | [Embedded ava and ava_stream](embedded-python/README.md) for CPython 3.9 · [Remote ava-client](python/README.txt) for Python 3.9+ |
| REST | [221 operations](docs/workspace.md) · [Full route reference](openapi/workspace-v1.json) · [12 typed operations](openapi/adb-v1.json) · [How to call them](docs/operations.md) |
| ADB ACE | [36 context operations](docs/ace.md) included in REST · [Plan, run and inspect evidence](docs/context.md) |
| MCP | [11 tool schemas](mcp/tools.json) · [Discover tools on an existing session](mcp/README.md) |
| JDBC and Java | [JDBC JAR](https://github.com/takyon-tech/adb-developers/releases/download/v1.2.1-rc.2/ava-jdbc-1.2.1rc2.jar) · [Driver source and build](drivers/README.md#jdbc-and-java) · [Java query](bindings/java/Query.java) |
| C# and R | [.NET 8 example](bindings/csharp/Program.cs) · [R bridge](bindings/r/query.R) · [Build instructions](drivers/README.md#c-and-r) · [Existing SDKs](bindings/README.md) |
| ODBC and ADBC | [ODBC direct query](drivers/README.md#odbc) · [ADBC stream diagnostic](drivers/README.md#adbc) · [Known gaps](drivers/README.md) |
| Third-party connections | [66 entries in seven families](docs/connectors.md) · [Configuration schemas](connectors/catalog.json) · [List and preview data](connectors/README.md) |
| JavaScript and TypeScript | [Server-side client](javascript/client.mjs) · [Types](javascript/client.d.mts) · [Integrations](docs/integrations.md) |

The remote SDK needs an authorized workspace for live queries. Native examples require an installed ADB runtime. The download contains SDKs, headers, JDBC source, reference files and examples. Engine binaries, commercial vendor packages and workspace access are separate. Deployment-specific and internal routes can change. Connector registration does not guarantee live access.

## Start offline

From the repository root, use an isolated Python environment with pip and a Python 3.9 or newer interpreter.

```sh
python -m pip install ./python
python connectors/inspect_source.py github_api
python examples/offline_plan.py > sales-plan.json
python tools/adb.py check sales-plan.json
python examples/sqlite_export.py
```

The connector command prints a local description. The plan example chooses up to three rows from `sales` and requests the `region` and `revenue` columns. The check prints the plan name and a fingerprint. The SQLite example prints `(2, 10109220.0)` for two synthetic sales records. Both run without an ADB installation or account.

## Query a workspace

Use an HTTPS workspace with access to a table named `sales`. A [sample CSV](examples/embedded/data/sales.csv) is included. Ask the workspace owner to make the table available to your session. Supply `ADB_BASE_URL` and `ADB_API_KEY` through your environment.

```python
import os
from ava_client import AvaClient

with AvaClient(os.environ["ADB_BASE_URL"], api_key=os.environ["ADB_API_KEY"]) as db:
    page = db.execute(
        "SELECT month, revenue FROM sales WHERE region = ? ORDER BY month",
        params=["AMER"], limit=3,
    )
    print(page["rows"])
```

Run `python examples/workspace.py` to read every page. The sample has eight AMER records totaling 42,500,643. To use interactive catalog discovery, omit `ADB_API_KEY` and supply `ADB_USERNAME` and `ADB_PASSWORD` instead. Keep credentials out of scripts, browser code and issue reports.

## Choose an interface

| Goal | Start here |
| --- | --- |
| Learn query paging, cancellation and authentication | [Workspace API](docs/api.md) |
| Build, explain and run an ACE plan | [Context and evidence](docs/context.md) |
| Connect Node.js, TypeScript, SQLite or a data pipeline | [Third-party integrations](docs/integrations.md) |
| Inspect tool inputs for an agent | [MCP tools](mcp/README.md) |
| Run SQL, ML and vector operations locally | [Seven embedded examples](examples/embedded/README.md) |
| Check the public preview | [Tests and compatibility](docs/compatibility.md) |

The historical import names `ava_client`, `ava` and `avapy` remain in use. Use the embedded wrapper with your installed runtime or the remote client with Observatory.

[Support](SUPPORT.md) · [Security](SECURITY.md) · [License](LICENSE) · [Takyon Technologies](https://www.takyontech.com)
