# Agent tool inputs

[tools.json](tools.json) describes eleven inputs. Run `python mcp/example.py` to build a local JSON-RPC request for the sales table. It sends nothing. Use the schemas with a compatible MCP deployment. No server or credential is bundled.

| Tool | Purpose |
| --- | --- |
| `ava_list_tables` | Discover tables visible to the session |
| `ava_describe` | Inspect one table |
| `ava_query` | Read a bounded SQL result |
| `ava_load` | Load an authorized file with an explicit write grant |
| `ava_search` | Retrieve matching records using the configured search path |
| `ava_explain` | Inspect a context plan |
| `ava_context` | Run a context-only plan |
| `ava_context_task` | Request or inspect a context task |
| `ava_context_compile` | Compile a context request |
| `ava_context_expand` | Expand context with a permitted call |
| `ava_context_tools` | Inspect the expansion tools |

Treat the tool list as a schema catalog. Ask the connected server which operations are actually enabled. Handle refusals before using returned data.

## Check a connected server

Use [discover.py](discover.py) with an initialized Python MCP client session. From the mcp directory, import `discover` and `describe` inside your client application. These helpers compare all advertised pages with the 11 registered names and make one explicit table-description call. Transport, server selection and authentication stay in the host application.

```python
from discover import discover, describe

async def inspect_sales(session):
    report = await discover(session)
    if "ava_describe" in report["available"]:
        return await describe(session, "sales")
    return report
```
