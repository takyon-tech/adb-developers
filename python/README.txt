ADB Observatory client for Python

Install the source directory with python -m pip install .
Use the ava_client import name. Python 3.9 or newer is required.
No native engine or third-party runtime dependency is needed.

    import os
    from ava_client import AvaClient

    with AvaClient(os.environ["ADB_BASE_URL"], api_key=os.environ["ADB_API_KEY"]) as client:
        result = client.execute("SELECT region, revenue FROM sales", limit=10)
        print(result["rows"])

Use an HTTPS URL and a workspace key with read access to the table.
For catalog access use a separate username and password session.
The workspace supplies the session ID and enforces the caller's permissions.
Context endpoints require a compatible workspace with context features enabled.
See the developer repository for the complete contract and offline tutorial.

Use from ava_client.operations import operations, render to discover routes offline.
The wheel includes 221 entries. Use operations("context") to list the 36 ACE routes.
AvaClient.operation accepts JSON requests for cataloged workspace routes.
See docs/operations.md in the public developer repository for limitations.
