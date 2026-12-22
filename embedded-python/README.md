# Embedded Python

This source distribution installs `ava` and `ava_stream` for CPython 3.9. Start in an environment where the ADB runtime's matching `avapy.so` and native libraries are available. The separate [remote SDK](../python/README.txt) runs without that extension. Install it alongside this package for context-plan helpers.

```sh
python3.9 -m pip install ./python ./embedded-python
python3.9 native/check.py
```

Run from the repository root. The diagnostic compares the runtime with [the extension reference](../native/avapy.md) before the wrapper installs its convenience functions, then checks that the result is 7.

```python
import avapy
from avapy import asql
import ava

if __name__ == "__main__":
    asql("/fw on")
    asql("/v off")
    asql("/pl 8")
    result = ava.sql("SELECT 7 AS n")
    try:
        print(result.fetchall())
    finally:
        result.drop()
```

See [connections](ava/connection.py), [result conversion](ava/result.py), [DB-API](ava/dbapi.py), [SQLAlchemy dialect](ava/dialect.py), [context helpers](ava/context.py) and [stream frames](ava_stream/frame.py). Arrow, pandas, notebook and SQLAlchemy features need their own dependencies. Use the [seven checked examples](../examples/embedded/README.md) for larger workloads.
