"""Run with the matching CPython 3.9 extension and installed embedded wrapper."""
import avapy
from avapy import asql
import inspect
import json
from pathlib import Path

if __name__ == "__main__":
    asql("/fw on")
    asql("/v off")
    asql("/pl 8")
    expected = json.loads(Path(__file__).with_name("avapy.json").read_text())
    actual = {k for k, v in inspect.getmembers(avapy) if not k.startswith("_") and callable(v)}
    if expected.keys() - actual:
        raise RuntimeError("Missing native callables: " + ", ".join(sorted(expected.keys() - actual)))
    print(len(expected), "native callables present")
    import ava
    result = ava.sql("SELECT 7 AS n")
    try:
        if result.fetchall() != [(7,)]:
            raise RuntimeError("Unexpected embedded result")
        print("Embedded query returned 7")
    finally:
        result.drop()
