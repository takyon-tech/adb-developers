"""Offline route discovery and path rendering for the Observatory HTTP reference."""
import json
from pathlib import Path
import re
from urllib.parse import quote, urlencode


def operations(group=None):
    """Return a fresh mapping by operation ID, optionally limited to one area."""
    path = Path(__file__).parent / "schemas" / "operations.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    return {key: row for key, row in catalog.items() if group is None or row["group"] == group}


def render(operation_id, *, path=None, query=None):
    """Format one registered route. Only a single segment is accepted for each path parameter."""
    spec = operations()[operation_id]
    template = spec["path"]
    path = {} if path is None else path
    if set(path) != set(re.findall(r"{(\w+)}", template)):
        raise ValueError("Supply exactly the path parameters shown in the catalog")
    values = {}
    for key, value in path.items():
        if type(value) not in (str, int) or str(value).strip() in ("", ".", ".."):
            raise ValueError("Expected a non-empty identifier")
        if re.search(r"[/\\%\x00-\x1f\x7f]", str(value)):
            raise ValueError("Expected a single, unencoded path segment")
        values[key] = quote(str(value), safe="")
    url = template.format(**values)
    if query:
        url += "?" + urlencode(query, doseq=True)
    return spec["method"], url
