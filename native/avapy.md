# Native Python reference

[Install the wrapper](../embedded-python/README.md) · [Check a local runtime](README.md) · [JSON signatures](avapy.json)

89 public callables observed in both CPython 3.9 builds before loading `ava`. Signatures reflect the first line of extension help. For overloads use `help(avapy.name)` with the actual callable. A callable may require an enabled feature.

| Name | Kind | Signature |
|---|---|---|
| `ASQL` | function | `ASQL(arg0: str) -> None` |
| `AVAException` | type | — |
| `ActivityKinds` | function | `ActivityKinds() -> list` |
| `ActivityStream` | function | `ActivityStream(after: int = 0, limit: int = 4000) -> dict` |
| `AddColumn` | function | `AddColumn(arg0: list, arg1: avapy.dtype, arg2: str, arg3: str) -> None` |
| `AddNPColumn` | function | `AddNPColumn(*args, **kwargs)` |
| `AddTable` | function | `AddTable(arg0: avapy.Table) -> bool` |
| `AddVectorColumn` | function | `AddVectorColumn(rows: List[List[float]], column: str, table: str) -> None` |
| `ArrowAvailable` | function | `ArrowAvailable() -> bool` |
| `AskReply` | type | — |
| `AskResult` | type | — |
| `CancelQuery` | function | `CancelQuery(query_id: str) -> bool` |
| `ColToBool` | function | `ColToBool(col: avapy.Column, offset: int = 0, n: int = -1) -> List[bool]` |
| `ColToChar` | function | `ColToChar(col: avapy.Column, offset: int = 0, n: int = -1) -> List[str]` |
| `ColToDate` | function | `ColToDate(col: avapy.Column, offset: int = 0, n: int = -1) -> List[int]` |
| `ColToDateTime` | function | `ColToDateTime(col: avapy.Column, offset: int = 0, n: int = -1) -> List[datetime.datetime]` |
| `ColToDateTimeIso` | function | `ColToDateTimeIso(col: avapy.Column, offset: int = 0, n: int = -1) -> List[Optional[str]]` |
| `ColToDouble` | function | `ColToDouble(col: avapy.Column, offset: int = 0, n: int = -1) -> List[float]` |
| `ColToFloat` | function | `ColToFloat(col: avapy.Column, offset: int = 0, n: int = -1) -> List[float]` |
| `ColToInt` | function | `ColToInt(col: avapy.Column, offset: int = 0, n: int = -1) -> List[int]` |
| `ColToLong` | function | `ColToLong(col: avapy.Column, offset: int = 0, n: int = -1) -> List[int]` |
| `ColToNumpy` | function | `ColToNumpy(col: avapy.Column, deep_copy: bool = True) -> array` |
| `ColToShort` | function | `ColToShort(col: avapy.Column, offset: int = 0, n: int = -1) -> List[int]` |
| `ColToString` | function | `ColToString(col: avapy.Column, offset: int = 0, n: int = -1) -> List[str]` |
| `ColToTime` | function | `ColToTime(col: avapy.Column, offset: int = 0, n: int = -1) -> List[datetime.timedelta]` |
| `ColToUInt` | function | `ColToUInt(col: avapy.Column, offset: int = 0, n: int = -1) -> List[int]` |
| `ColToULong` | function | `ColToULong(col: avapy.Column, offset: int = 0, n: int = -1) -> List[int]` |
| `ColToUShort` | function | `ColToUShort(col: avapy.Column, offset: int = 0, n: int = -1) -> List[int]` |
| `ColToVarchar` | function | `ColToVarchar(col: avapy.Column, offset: int = 0, n: int = -1) -> List[str]` |
| `ColToVector` | function | `ColToVector(col: avapy.Column, offset: int = 0, n: int = -1) -> List[List[float]]` |
| `Column` | type | — |
| `ColumnToArray` | function | `ColumnToArray(arg0: str, arg1: str) -> object` |
| `Connection` | type | — |
| `CreateTable` | function | `CreateTable(arg0: str) -> None` |
| `DataFrameToTable` | function | `DataFrameToTable(arg0: object, arg1: str) -> bool` |
| `Date` | type | — |
| `GetTable` | function | `GetTable(arg0: str) -> avapy.Table` |
| `GovernorState` | function | `GovernorState() -> object` |
| `HasTable` | function | `HasTable(arg0: str) -> bool` |
| `LastQueryId` | function | `LastQueryId() -> str` |
| `LastSnapshot` | function | `LastSnapshot() -> str` |
| `ListTables` | function | `ListTables() -> List[str]` |
| `LoadTable` | function | `LoadTable(arg0: str, arg1: str) -> None` |
| `MemoryState` | function | `MemoryState() -> object` |
| `QueryLog` | function | `QueryLog(after: int = 0, limit: int = 500) -> dict` |
| `Result` | type | — |
| `RunningQueries` | function | `RunningQueries() -> List[Tuple[str, str]]` |
| `Session` | type | — |
| `Sessions` | function | `Sessions() -> list` |
| `Show` | function | `Show(arg0: avapy.Table) -> None` |
| `SpendState` | function | `SpendState() -> object` |
| `StatementActivity` | function | `StatementActivity(query_id: str, after: int = 0) -> dict` |
| `Table` | type | — |
| `TableStructure` | function | `TableStructure(arg0: avapy.Table) -> None` |
| `TableToArrow` | function | `TableToArrow(arg0: str) -> object` |
| `TableToArrowC` | function | `TableToArrowC(arg0: str) -> tuple` |
| `TableToDataFrame` | function | `TableToDataFrame(arg0: str) -> object` |
| `Time` | type | — |
| `Unique` | function | `Unique(arg0: avapy.Column) -> avapy.Column` |
| `VectorToQueryLiteral` | function | `VectorToQueryLiteral(col: avapy.Column, row: int = 0) -> str` |
| `WindowState` | function | `WindowState(name: str) -> object` |
| `Windows` | function | `Windows() -> object` |
| `ask` | function | `ask(question: str, tables: object = None, execute: bool = False, max_rows: int = 10000, follow: object = None, writer: object = None) -> avapy.AskReply` |
| `ask_status` | function | `ask_status() -> str` |
| `asql` | function | `asql(arg0: str) -> None` |
| `asql_checked` | function | `asql_checked(arg0: str) -> None` |
| `connect` | function | `connect() -> avapy.Connection` |
| `context_explain` | function | `context_explain(plan_json: str, into_table: str = '') -> str` |
| `context_manifest` | function | `context_manifest(manifest_id: str) -> str` |
| `context_replay` | function | `context_replay(manifest_id: str) -> str` |
| `context_run` | function | `context_run(plan_json: str, into: str) -> str` |
| `context_validate` | function | `context_validate(plan_json: str) -> str` |
| `core_usage` | function | `core_usage() -> dict` |
| `dtype` | type | — |
| `execute_ctas` | function | `execute_ctas(sql: str, user: str = 'python_user') -> dict` |
| `execute_fetch` | function | `execute_fetch(sql: str, user: str = 'python_user', limit: int = 1000, offset: int = 0) -> dict` |
| `license_status` | function | `license_status() -> dict` |
| `load_endpoint_catalog` | function | `load_endpoint_catalog() -> None` |
| `mode` | function | `mode(action: str = 'status') -> str` |
| `open_session` | function | `open_session(label: str = 'avapy', principal_token: Optional[str] = None, tenant: Optional[str] = None, subject: Optional[str] = None, roles: Optional[List[str]] = None) -> avapy.Session` |
| `principal` | function | `principal() -> dict` |
| `reset_ask` | function | `reset_ask() -> None` |
| `run_draft` | function | `run_draft(arg0: object) -> avapy.AskResult` |
| `set_principal` | function | `set_principal(token: Optional[str] = None, tenant: Optional[str] = None, subject: Optional[str] = None, roles: Optional[List[str]] = None) -> None` |
| `stream_hello` | function | `stream_hello(name: str, source_id: str, partition: int = 0) -> dict` |
| `stream_id_of` | function | `stream_id_of(name: str) -> int` |
| `stream_push` | function | `stream_push(stream_id: int, batch_seq: int, widths: List[int], columns: List[str]) -> str` |
| `stream_push_v2` | function | `stream_push_v2(stream_id: int, meta: dict, widths: List[int], columns: List[str]) -> dict` |
| `version` | function | `version() -> None` |
