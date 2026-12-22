# Use the workspace route catalog

Start with the [typed SQL and context API](api.md) for application development. The [complete workspace index](workspace.md) also covers UI, administrative, monitoring and deployment-specific operations. The [ACE index](ace.md) filters that list to context operations.

## Find a route offline

Install `./python` or the release wheel. The catalog is included in both.

```python
from ava_client.operations import operations, render

print(len(operations()))             # 221
print(len(operations("context")))    # 36
print(render("get_v1_connections_cid_objects",
             path={"cid": 42}, query={"prefix": "public."}))
```

Each operation has a method, relative path template, group and scope. Look up IDs in the tables or search [the JSON registry](../python/schemas/operations.json). The [OpenAPI route reference](../openapi/workspace-v1.json) uses `x-contract` to distinguish the reviewed preview from route descriptions. `x-observed-fields` lists query or JSON field names seen in direct handler reads. These hints omit fields handled by other code and carry no type or required-field guarantees. Use the [12-operation contract](../openapi/adb-v1.json) for typed clients.

## Call a JSON route

```python
import os
from ava_client import AvaClient

with AvaClient(os.environ["ADB_BASE_URL"], username=os.environ["ADB_USERNAME"],
               password=os.environ["ADB_PASSWORD"]) as db:
    for item in db.operation("get_v1_connections_kinds")["kinds"]:
        print(item["id"], item["status"])
```

Use explicit values for every path parameter. Pass raw values once. The SDK encodes path segments and query strings and refuses path traversal. For a JSON write, review the operation and supply `payload={...}` and `allow_write=True`. The SDK does not automatically retry writes. See [the connector walkthrough](../connectors/README.md).

Use the named client methods for authentication, session binding, queries, and context execution. `operation` handles JSON objects and JSON responses on the existing client. For file uploads, binary results, event streams, redirects or OAuth callbacks, use a compatible deployment-specific client. A GET can initiate work. Check the route before calling it. Route discovery grants no permissions.

A 401 can indicate a missing or expired identity. A 403 can indicate inadequate permissions or CSRF validation. For 404 or 405 verify the route, workspace version and enabled services before changing client code. Never log authorization headers, cookies, raw error payloads or private rows.
