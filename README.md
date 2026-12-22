# Build with ADB

Query an ADB Observatory workspace from Python or JavaScript. Use ADB ACE to select the data an application needs for one request, inspect the plan and retrieve its evidence.

**Developer preview · v1.2.1-rc.1** · [API contract](openapi/adb-v1.json) · [Integrations](docs/integrations.md) · [Compatibility](docs/compatibility.md) · [Release notes](CHANGELOG.md)

## Start offline

From the repository root, use an isolated Python environment with pip and a Python 3.9 or newer interpreter.

```sh
python -m pip install ./python
python examples/offline_plan.py > sales-plan.json
python tools/adb.py check sales-plan.json
python examples/sqlite_export.py
```

The first example chooses up to three rows from `sales` and requests the `region` and `revenue` columns. The check prints the plan name and a fingerprint. The SQLite example prints `(2, 10109220.0)` for two synthetic sales records. Both run without an ADB installation or account.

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

The historical import names `ava_client`, `ava` and `avapy` remain in use. The remote client ships here. The local runtime and native drivers are distributed separately.

[Support](SUPPORT.md) · [Security](SECURITY.md) · [License](LICENSE) · [Takyon Technologies](https://www.takyontech.com)
