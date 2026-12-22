# Context and evidence

[Browse 36 ACE operations](ace.md) or [download the ACE route reference](../openapi/ace-v1.json).

A plan names the data, requested operations, correctness requirements and response format. ADB ACE evaluates it under an authenticated principal. An application can retain the manifest ID alongside its own request ID and inspect the evidence later.

1. Run `python examples/offline_plan.py > sales-plan.json`. Inspect the source alias, three-row bound and context-only output.
2. Run `python tools/adb.py check sales-plan.json` for local validation. Local validation checks shape and references. Authorization and available operations are determined by the server.
3. For a real workspace, bind the plan to your assigned tenant and subject. The offline sample uses fictional values. Set `ADB_BASE_URL`, `ADB_API_KEY`, `ADB_TENANT` and `ADB_SUBJECT` in your environment.
4. Run `python examples/workspace.py --context` on an ACE-enabled workspace with the sales fixture. This reads the sales pages, validates and explains the plan, then **creates a context run and registers evidence**. The example reads the manifest back and checks its ID.

For a plan already bound to your real principal, the CLI also accepts `validate PLAN.json`, `explain PLAN.json` and `manifest ID`. The first two operations inspect the plan without running it. Plan fields do not grant permissions. The workspace controls output destinations. Read the returned table names from the package. A deleted manifest may return a deletion status.

| Format | Purpose |
| --- | --- |
| [Plan v1](../schemas/context_plan_v1.json) | Validate the submitted plan |
| [Manifest v1](../schemas/evidence_manifest_v1.json) and [v3](../schemas/evidence_manifest_v3.json) | Interpret versioned evidence records |
| [Envelope v1](../schemas/evidence_envelope_v1.json) and [v2](../schemas/evidence_envelope_v2.json) | Interpret exported evidence envelopes |

Check the format version before parsing a record. Available versions depend on your workspace. Treat returned data, snapshots and evidence as sensitive application data.
