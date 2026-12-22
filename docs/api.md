# Workspace API

Use the [OpenAPI 3.1 document](../openapi/adb-v1.json) against the root of an ADB Observatory workspace. The preview covers twelve operations. See [all 221 routes](workspace.md) and [the route client](operations.md) for extended coverage. Native REST service URLs use a separate protocol.

| Operation | HTTP | Python |
| --- | --- | --- |
| Sign in | `POST /api/auth/login` | `login` |
| Sign out | `POST /api/auth/logout` | `close` |
| Bind a session | `POST /v1/sessions` | Constructor or login |
| Execute | `POST /v1/sessions/{session_id}/queries` | `execute` |
| Page | `GET /v1/sessions/{session_id}/queries/{query_id}` | `page` |
| Cancel | `POST /v1/sessions/{session_id}/queries/{query_id}/cancel` | `cancel` |
| List tables | `GET /v1/catalog/tables` | `tables` |
| Inspect columns | `GET /v1/catalog/tables/{name}` | `describe` |
| Validate a plan | `POST /v1/context/validate` | `validate_context` |
| Explain a plan | `POST /v1/context/explain` | `explain_context` |
| Run a plan | `POST /v1/context/run` | `run_context` |
| Read evidence | `GET /v1/context/manifests/{manifest_id}` | `manifest` |

## Authentication and session state

For a service, send a workspace key as a Bearer credential. For an interactive client, submit username and password to login, retain the response cookies and copy the `csrf_access_token` cookie into `X-CSRF-TOKEN` on subsequent POST requests. The Python SDK manages cookies and CSRF. Catalog discovery and logout require cookie authentication. A service can query tables that its owner has permission to read. Closing a key-based client clears local state. Key revocation is managed by the workspace.

Send an empty object to create a session or supply a permitted `warehouse_id` in a direct REST request. Always use the returned `session_id`. If the warehouse is starting or unavailable, resolve that state before submitting SQL.

## Queries and result pages

Supply values through `params`. Keep SQL identifiers and statement structure under application control. For the next page pass `page.next_offset` as the offset on the original query ID. Stop at a null offset. Limits are subject to workspace policy. [The example](../examples/workspace.py) checks that each offset advances. Use `cancel(query_id)` for an owned, still-running query. Completion can race cancellation.

## Handling errors

Catch `AvaClientError` and inspect `status` and `payload`. Authentication failures require a new session or a corrected key. A denied operation requires a permission review. A missing query may have finished or expired. Check the returned state before resubmitting a request after a timeout. Avoid blindly retrying SQL or context runs. A context run whose evidence could not be registered can return HTTP 200 with `registered=false`. The client raises an exception so callers can reconcile that run.
