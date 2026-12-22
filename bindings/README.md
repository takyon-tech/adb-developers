# Language interfaces

For a new project, use the [Java JDBC sample](java/Query.java), [C# example](csharp/Program.cs) or [R bridge](r/query.c). The [build guide](../drivers/README.md) explains prerequisites and test results. The C# and R examples call the published C API directly.

## Applications with an existing native SDK

The following examples document the separate Java, .NET and R interfaces for teams with those SDKs installed. Each requires its corresponding native bridge and a compatible ADB runtime. These snippets describe the existing package APIs. The commercial packages are outside this release and their installation has not been verified.

### Java JNI

The package `com.avainformatics.ava` uses `libava_java.so` on Linux. Ensure the application classpath contains the native SDK classes. Use `listTables()` and `hasTable(name)` for discovery and `executeQuery` for results. Both the connection and result implement `AutoCloseable`.

```java
import com.avainformatics.ava.AVAConnection;

class NativeQuery {
    public static void main(String[] args) throws Exception {
        try (var db = new AVAConnection();
             var rows = db.executeQuery("SELECT 7 AS n")) {
            System.out.println(rows.getRowCount());
        }
    }
}
```

This API uses different classes and a different native library from `java.sql` and `libavajdbc.so`.

### AVA.NET

Reference the installed `AVA.NET` assembly and make its `ava_csharp` bridge available to the application. Use `ListTables()`, `HasTable(name)` and `ExecuteQuery(sql)`. Dispose both handles.

```csharp
using AVA.NET;
using var db = new AVAConnection();
using var rows = db.ExecuteQuery("SELECT 7 AS n");
Console.WriteLine(rows.RowCount);
```

### AVAR

Use `ava_tables` for discovery, `ava_describe` to inspect a table and `ava_query` for a SQL result. The installed package supplies the Rcpp bridge.

```r
library(AVAR)
read_sample <- function() {
    db <- ava_connect()
    on.exit(ava_disconnect(db))
    ava_query("SELECT 7 AS n", conn = db)
}
print(read_sample())
```
