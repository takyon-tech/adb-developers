# Drivers and language examples

Use the [native setup](../native/README.md) first. Run these examples from the repository root on Linux with a compatible runtime, native dependencies and a test identity. A local JDBC URL, ODBC driver or shared library opens an embedded session on the host. To reach an Observatory URL, use the [remote SDK](../docs/api.md).

| Interface | Included | Validation |
|---|---|---|
| JDBC | [Java driver and JNI bridge source](jdbc/src/main), [build script](jdbc/build.sh) | 48 checks passed on each of Core Free and V1 with JDK 17 |
| Java | [DriverManager query](../bindings/java/Query.java) | Read 7 on both builds |
| C# | [.NET 8 project](../bindings/csharp/Program.cs) using P/Invoke and `libava` | Compiled with Roslyn and checked one result row on both builds |
| R | [R script](../bindings/r/query.R) and [.Call bridge](../bindings/r/query.c) | Compiled and checked one result row on both builds |
| ODBC | [Direct driver test](odbc/query.c) for `libavaodbc.so` | Read 7 on V1. Driver manager and BI compatibility remain unverified |
| ADBC | [Arrow stream check](adbc/query.py) for `libadbc_driver_ava.so` | V1 accepted the query but returned no readable Arrow stream |

## JDBC and Java

Set `JAVA_HOME` to a JDK 17 installation. The build creates `ava-jdbc.jar` with its JDBC service descriptor and `libavajdbc.so` for the current host. It needs the published headers and the runtime's `libava.so`. On Linux use a C++17 compiler.

```sh
sh drivers/jdbc/build.sh
java -Djava.library.path="$PWD/drivers/jdbc/build" \
  -cp drivers/jdbc/build/ava-jdbc.jar bindings/java/Query.java
```

The [published JAR](https://github.com/takyon-tech/adb-developers/releases/download/v1.2.1-rc.2/ava-jdbc-1.2.1rc2.jar) contains the Java classes and service descriptor. It needs a matching JNI library. If you already have `libavajdbc.so`, substitute the downloaded JAR on the classpath and point `java.library.path` at the directory containing your bridge.

Use `DriverManager.getConnection("jdbc:ava:local")`. For parameterized statements see [the JDBC tests](jdbc/src/test/java/AvaJdbcTest.java). Run `sh drivers/jdbc/build.sh --test` **only in an isolated disposable session**. The suite drops and creates tables with fixed names.

## C# and R

Use the .NET 8 SDK for the C# example. The R example requires R development headers and a C compiler. The binding calls a one-statement query and returns its row count. Use fixed SQL or a parameterized client for user input.

```sh
dotnet run --project bindings/csharp
cd bindings/r
PKG_CPPFLAGS="-I../../native/include" PKG_LIBS="-L$ORHOME/lib -lava" R CMD SHLIB query.c
Rscript query.R
```

These examples use the public ABI and JDBC. The separately distributed AVA Java JNI package, AVA.NET and AVAR have their own native bridges and terms. The examples do not require those packages.

## ODBC

Install unixODBC development headers and the matching ADB ODBC driver. Link the diagnostic **directly** to the driver. It tests a single integer with `SQLExecDirect` and `SQL_C_CHAR`. This checks the driver in isolation, without DSN discovery.

```sh
cc -c drivers/odbc/query.c -o odbc-query.o
c++ odbc-query.o -L"$ORHOME/lib" -lavaodbc -lava -o odbc-query
./odbc-query
```

**Do not use parameter binding with this driver version.** `SQLBindParameter` can return success without applying the values. Do not substitute untrusted input into SQL. Use JDBC or a parameterized SDK instead. Capability discovery through `SQLGetInfo` and `SQLGetFunctions` is incomplete. Check typed conversions, nulls, metadata and refresh independently before adopting a BI client.

## ADBC

Use a matching engine with Arrow export, the ADB ADBC driver, CPython 3.9 and the runtime's `avapy` extension in a separate test environment.

```sh
python3.9 -m pip install 'adbc-driver-manager==1.8.0' 'pyarrow==16.1.0' 'numpy<2'
python3.9 drivers/adbc/query.py
```

A pass requires the actual Arrow value 7. A successful database connection or statement alone is insufficient. This diagnostic exits unsuccessfully on the tested V1 build. Use [the embedded wrapper](../embedded-python/README.md) or JDBC for row access while validating Arrow support.

Some native applications printed a logger shutdown warning after completing their checks. Runtime libraries, driver binaries, server credentials and commercial packages are supplied separately.

## Interface inventory

For existing applications using Java JNI, AVA.NET or AVAR, see [the separate native SDK interfaces](../bindings/README.md).

The V1 ODBC driver exported the following 18 entry points. Symbol presence alone does not establish conformance.

| Purpose | Symbols |
|---|---|
| Handles and environment | `SQLAllocHandle`, `SQLFreeHandle`, `SQLSetEnvAttr` |
| Session | `SQLConnect`, `SQLDriverConnect`, `SQLDisconnect` |
| Execution | `SQLExecDirect`, `SQLPrepare`, `SQLExecute`, `SQLBindParameter` (incomplete) |
| Results | `SQLNumResultCols`, `SQLDescribeCol`, `SQLFetch`, `SQLGetData`, `SQLRowCount` |
| Catalog and diagnostics | `SQLTables`, `SQLColumns`, `SQLGetDiagRec` |

The V1 ADBC library exposes `AdbcDriverInit`. Use the manager to load the library and check Arrow data transfer before relying on a result.
