# Compatibility and testing

| Component | Preview scope |
| --- | --- |
| Python distribution `ava-client` 1.2.1rc2 | Standard-library runtime. Python 3.9 or newer. Local tests used Python 3.9. |
| Workspace REST v1 | [221 routes](workspace.md) including 36 ACE operations. Twelve operations have reviewed schemas. Tests use synthetic HTTP responses. Verify the target workspace and identity before deployment. |
| Context plans | Plan v1 local validation. Execution requires a compatible ACE-enabled workspace. |
| JavaScript client | Server-side Fetch API with TypeScript declarations. Local tests used Node 18.20.8. Use a supported Node release in production. |
| Embedded examples | Tested separately with Core Free and V1 on Linux and Python 3.9. Native prerequisites are listed in the example guide. |
| Connectors | Configuration and availability vary by deployment. Live third-party services were not part of this preview test. |

See [driver validation](../drivers/README.md) for build-specific results, limitations and prerequisites. [Connector coverage](connectors.md) includes one alias and one planned source.

## Reproduce the offline checks

In an isolated environment from the root of this repository, run the following commands. The optional `jsonschema` package enables request and response checks in the unit tests.

```sh
python -m pip install ./python jsonschema
python -m unittest discover -s test -v
python examples/offline_plan.py > sales-plan.json
python tools/adb.py check sales-plan.json
python examples/sqlite_export.py
python mcp/example.py
node --test test/client.test.mjs
```

The HTTP tests use a local transport substitute and exercise cookies, CSRF, key authentication, paging, cancellation, failed binds and context registration. Run the live tutorial separately with your workspace. SDK versions, REST versions and engine releases have independent compatibility requirements.
