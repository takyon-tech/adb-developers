"""HTTP client for AVA Workspace REST (`/v1` + `/api/auth`). Does not import avapy."""

from ava_client.client import AvaClient, AvaClientError
from ava_client.context_result import (
    ContextPackage,
    EvidenceSpan,
    ExplainResult,
    ResultInvalid,
    SnapshotToken,
    SourceRead,
)
from ava_client.plan import (
    ContextPlan,
    ContextPlanBuilder,
    PlanInvalid,
    PlanTemplate,
    from_json,
    ratio_to_bp,
    usd_to_microusd,
    validate,
    vector_to_text,
)

__all__ = [
    "AvaClient",
    "AvaClientError",
    "ContextPackage",
    "ContextPlan",
    "ContextPlanBuilder",
    "EvidenceSpan",
    "ExplainResult",
    "PlanInvalid",
    "PlanTemplate",
    "ResultInvalid",
    "SnapshotToken",
    "SourceRead",
    "from_json",
    "ratio_to_bp",
    "usd_to_microusd",
    "validate",
    "vector_to_text",
]
