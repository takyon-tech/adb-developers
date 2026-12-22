"""Build a small context plan locally. No credentials, models or engine required."""
from ava_client import ContextPlanBuilder, validate


def sales_plan(tenant, subject):
    template = (ContextPlanBuilder("sales_context")
                .source("orders", "sales", role="facts")
                .select("sales_rows", "orders", ["region", "revenue"], limit=3, output="facts")
                .require("bounded")
                .response("context_only")
                .template())
    return template.bind({"tenant": tenant, "subject": subject})


if __name__ == "__main__":
    plan = sales_plan("sample", "analyst")
    errors = validate(plan.to_dict())
    if errors:
        raise ValueError(errors)
    print(plan.canonical_json())
