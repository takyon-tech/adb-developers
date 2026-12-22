# Connect a data source

Use the [source directory](../docs/connectors.md) to find a connector ID. Each entry in [catalog.json](catalog.json) lists the configuration schema, capabilities, optional package, credential field names and known object IDs. Vendor drivers and account credentials belong on the server. The catalog contains no credential values.

## Inspect locally

From the repository root, run any of these examples. They read the catalog without opening a connection.

| Source | Command | What to check before a pull |
|---|---|---|
| SaaS and HTTPS | `python connectors/inspect_source.py github_api` | Authorize the account. Specify an owner and repository for commits or issue comments. Check pagination. |
| Relational | `python connectors/inspect_source.py postgres` | Use a read-only role. Confirm the schema and table. |
| Warehouse | `python connectors/inspect_source.py snowflake` | Check role, compute availability and query cost. |
| File services | `python connectors/inspect_source.py sftp` | Confirm the directory and file encoding. |
| Object storage | `python connectors/inspect_source.py s3` | Restrict the bucket and prefix and verify the staged format. |
| Data sharing | `python connectors/inspect_source.py delta_sharing` | List shares and pull the authorized Parquet object. This adapter has no inline preview. |
| Streaming | `python connectors/inspect_source.py kafka` | Inspect the topic and define offset checkpoints for each bounded read. |

## Inspect an existing connection

Install `./python`. Set `ADB_BASE_URL`, `ADB_USERNAME` and `ADB_PASSWORD` in the process environment. Use a test workspace with read access. Replace `42` with the ID of an existing PostgreSQL connection and `public.sales` with an object returned by discovery. The final command displays source data in your terminal.

```sh
python connectors/inspect_source.py postgres --live
python connectors/inspect_source.py postgres --live --connection 42
python connectors/inspect_source.py postgres --live --connection 42 --preview public.sales
```

The client signs in, checks `GET /v1/connections/kinds`, matches the ID to `GET /v1/connections` and lists objects or previews the chosen object. A disabled or missing adapter stops before reading source data. A truncated list requires narrower selection. Use the workspace to set up credentials, OAuth and any vendor-specific options.

## Import after review

Import changes the destination and can incur vendor costs. In a disposable workspace, check the source schema and target name first. For a database connection, use an authenticated `AvaClient` and supply the ID and qualified table from discovery.

```python
receipt = client.operation(
    "post_v1_connections_cid_import",
    path={"cid": 42},
    payload={"object_id": "public.sales", "ident": "sales_trial"},
    allow_write=True,
)
```

Inspect the returned status, then reconcile row counts and types before repeating the import. Object storage and sharing can stage files. OAuth, source network access, server packages, edition and workspace policy still apply. The 66 entries represent registrations, including the `opensharing` alias and planned Oracle support. No live vendor account is required for the offline tests.
