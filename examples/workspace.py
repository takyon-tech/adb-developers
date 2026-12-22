"""Use the sales fixture on an authorized ADB workspace. Enable a context run explicitly."""
import argparse
import os

from ava_client import AvaClient
from offline_plan import sales_plan


def connect():
    url = os.environ["ADB_BASE_URL"]
    if os.environ.get("ADB_API_KEY"):
        return AvaClient(url, api_key=os.environ["ADB_API_KEY"])
    return AvaClient(url, username=os.environ["ADB_USERNAME"], password=os.environ["ADB_PASSWORD"])


def pages(client, region="AMER"):
    result = client.execute(
        "SELECT month, revenue FROM sales WHERE region = ? ORDER BY month",
        params=[region], limit=3)
    query_id = result["query_id"]
    previous = 0
    while True:
        yield from result["rows"]
        offset = result.get("page", {}).get("next_offset")
        if offset is None:
            return
        if type(offset) is not int or offset <= previous:
            raise ValueError("Expected a forward page offset")
        previous = offset
        result = client.page(query_id, offset=offset, limit=3)


def context(client, tenant, subject):
    plan = sales_plan(tenant, subject)
    validation = client.validate_context(plan)
    if validation.get("valid", validation.get("ok")) is not True or validation.get("ok") is False:
        raise RuntimeError("Workspace did not validate the plan")
    explanation = client.explain_context(plan)
    if explanation.get("ok") is not True or explanation.get("executable") is not False:
        raise RuntimeError("Check plan permissions and workspace capabilities")
    package = client.run_context(plan)
    evidence = client.manifest(package.manifest_id)
    if evidence.get("status") == "manifest_deleted":
        raise RuntimeError("The evidence has expired")
    if evidence.get("manifest_id") != package.manifest_id:
        raise RuntimeError("The evidence ID did not match this run")
    return package


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", action="store_true", help="Run the plan and register evidence")
    args = parser.parse_args()
    with connect() as client:
        if not client.api_key:
            print("Sales columns", client.describe("sales")["columns"])
        rows = list(pages(client))
        print("AMER months", len(rows), "total", sum(row[1] for row in rows))
        if args.context:
            result = context(client, os.environ["ADB_TENANT"], os.environ["ADB_SUBJECT"])
            print("Manifest", result.manifest_id, "outputs", result.tables)
