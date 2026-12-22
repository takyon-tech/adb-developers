"""Inspect and validate ADB plans locally or inspect them on an authorized workspace."""
import argparse
import json
import os
import sys
from pathlib import Path
from ava_client import AvaClient, AvaClientError, PlanInvalid, from_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "validate", "explain", "manifest"])
    parser.add_argument("input", help="Path to a JSON plan or a manifest ID for manifest")
    args = parser.parse_args()
    if args.action != "manifest":
        plan = from_json(Path(args.input).read_text(encoding="utf-8"))
        if args.action == "check":
            return {"name": plan.to_dict()["name"], "plan_hash": plan.plan_hash()}
    with AvaClient(os.environ["ADB_BASE_URL"], api_key=os.environ["ADB_API_KEY"]) as client:
        if args.action == "manifest":
            return client.manifest(args.input)
        response = (client.validate_context if args.action == "validate" else client.explain_context)(plan)
        if response.get("valid", response.get("ok")) is not True or response.get("ok") is False:
            sys.exit("Workspace did not accept the plan.")
        return response


if __name__ == "__main__":
    try:
        print(json.dumps(main(), indent=2))
    except AvaClientError as exc:
        sys.exit("Workspace request failed (HTTP %d)." % exc.status)
    except (PlanInvalid, OSError, ValueError, KeyError) as exc:
        sys.exit("Check input and environment (%s)." % type(exc).__name__)
