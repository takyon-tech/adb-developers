# Native access on Linux

Use a matching ADB installation with `libava.so`, its runtime dependencies and a configured session identity. Set `ORHOME` to the runtime root and activate its environment. Supply `AVA_PRINCIPAL_TOKEN` through your secret manager if required. Keep the runtime and headers on compatible versions. These examples use [C ABI 2](functions.md).

From the repository root, with a C and C++ compiler installed, run the following commands.

```sh
export LD_LIBRARY_PATH="$ORHOME/lib:$ORHOME/lib/rpath:$LD_LIBRARY_PATH"
cc -I native/include -c native/query.c -o query.o
c++ query.o -L"$ORHOME/lib" -lava -o query-c
./query-c
c++ -std=c++17 -I native/include native/query.cpp -L"$ORHOME/lib" -lava -o query-cpp
./query-cpp
```

Both programs issue `SELECT 7 AS n` and expect a single column with one row. The [C example](query.c) releases the result before closing the session. The [C++ example](query.cpp) uses scoped handles and fetches a page. Allocate one `ava_col_view` per column, check the type ID before interpreting data, and copy any values needed beyond the result lifetime. Use the matching free functions for arrays returned by catalog calls. Pass untrusted values through prepared statements with bound parameters.

## Inspect CPython

Use the [embedded Python setup](../embedded-python/README.md) with the runtime's CPython 3.9. Run `python3.9 native/check.py` to compare names with the [89-callable index](avapy.md) and verify an embedded query. Missing module errors indicate an extension path or ABI mismatch. Import errors can also reflect unresolved shared library dependencies or missing runtime entitlements.

The [driver guide](../drivers/README.md) covers JDBC, ODBC, ADBC and additional language examples.
