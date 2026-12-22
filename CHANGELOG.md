# Release notes

## 1.2.1-rc.2

- Added workspace and ACE route references, offline Python discovery, JSON operations and configuration schemas for 66 connector entries.
- Published ABI 2 headers, the native Python reference, the embedded wrapper, JDBC sources and Java, C#, R, ODBC and ADBC examples.
- Added server-aware MCP discovery and test coverage. See the [driver checks](drivers/README.md) before choosing an interface.

## 1.2.1-rc.1

- The Python client binds queries to the session returned by the workspace. Initial binding errors propagate to the caller.
- Authenticated requests require HTTPS except on loopback test URLs. The client refuses redirects and leaves SQL permissions to the server.
- Cookie login supports catalog inspection. Service clients use workspace keys for queries and context calls.
- A failed evidence registration is reported even when the HTTP request completed.
- Added a twelve-operation OpenAPI preview, context schemas, an agent tool catalog, a server-side JavaScript client, TypeScript declarations, offline examples and integration guides.
- Updated all seven local examples to use checked SQL and verify their results.
