"""Inspect adapter declarations offline or read a configured Observatory connection."""
import argparse
import json
import os
from pathlib import Path


def registry():
    rows = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))
    return {item["id"]: item for item in rows}


def inspect_source(client, kind, cid=None, prefix="", obj=None):
    kinds = client.operation("get_v1_connections_kinds")["kinds"]
    matches = [k for k in kinds if k["id"] == kind]
    if not matches:
        return {"id": kind, "status": "absent"}
    row = matches[0]
    status = {k: row.get(k) for k in ("id", "status", "capabilities", "change_mode")}
    if cid is None or row.get("status") != "live":
        return status
    configured = client.operation("get_v1_connections")["connections"]
    if not any(str(c.get("id")) == str(cid) and c.get("kind") == kind for c in configured):
        raise ValueError("Connection ID and source type do not match a visible connection")
    path = {"cid": cid}
    if obj is not None:
        if "preview" not in row.get("capabilities", []):
            raise ValueError("This adapter does not declare preview")
        return client.operation("get_v1_connections_cid_preview", path=path, query={"object_id": obj})
    if "list_objects" not in row.get("capabilities", []):
        raise ValueError("This adapter does not declare object discovery")
    return client.operation("get_v1_connections_cid_objects", path=path, query={"prefix": prefix})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    data = registry()
    parser.add_argument("kind", nargs="?", choices=sorted(data))
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--connection", type=int, metavar="ID")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--prefix", default="")
    action.add_argument("--preview", metavar="OBJECT")
    args = parser.parse_args()
    if (args.preview or args.prefix) and args.connection is None:
        parser.error("Choose a configured connection")
    if args.connection is not None and not args.live:
        parser.error("Connection access requires --live")
    if not args.live:
        return data[args.kind] if args.kind else sorted(data)
    if not args.kind:
        parser.error("Choose a connector ID")
    from ava_client import AvaClient
    with AvaClient(os.environ["ADB_BASE_URL"], username=os.environ["ADB_USERNAME"],
                   password=os.environ["ADB_PASSWORD"]) as client:
        return inspect_source(client, args.kind, args.connection, args.prefix, args.preview)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
