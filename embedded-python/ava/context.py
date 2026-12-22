"""In-process context calls. Imports avapy only when a function runs."""

from __future__ import annotations

import json
from typing import Any, Dict, Union

from ava_client.context_result import ContextPackage, ExplainResult
from ava_client.plan import ContextPlan, PlanInvalid, PlanTemplate

_SEQ = 0


def scratch_prefix() -> str:
    """Names the explain table so a grant of ``<tenant>_out_*`` can drop it."""
    import avapy

    who = avapy.principal()
    return "%s_out_ctx_" % who["tenant"]


def _engine_error(exc: BaseException) -> None:
    text = str(exc)
    mark = "context plan invalid: "
    at = text.find(mark)
    if at < 0:
        raise exc
    line = text[at:].splitlines()[0]
    body = line[len(mark):]
    code, sep, rest = body.partition(" at ")
    if not sep:
        raise exc
    path, sep2, detail = rest.partition(": ")
    if not sep2:
        detail = ""
    raise PlanInvalid([(code.strip(), path.strip(), detail)])


def _call(fn, *args):
    try:
        return fn(*args)
    except PlanInvalid:
        raise
    except Exception as exc:
        _engine_error(exc)
        raise


def _principal_dict() -> Dict[str, str]:
    import avapy

    who = avapy.principal()
    return {"tenant": who["tenant"], "subject": who["subject"]}


def _as_plan(plan: Union[ContextPlan, PlanTemplate, Dict[str, Any]]) -> ContextPlan:
    if isinstance(plan, PlanTemplate):
        return plan.bind(_principal_dict())
    if isinstance(plan, ContextPlan):
        return plan
    if isinstance(plan, dict):
        doc = dict(plan)
        if "principal" not in doc:
            doc["principal"] = _principal_dict()
        return ContextPlan(doc)
    raise TypeError("plan must be a ContextPlan, a PlanTemplate, or a dict")


def validate(plan: Union[ContextPlan, PlanTemplate, Dict[str, Any]]) -> Dict[str, Any]:
    """Return plan_hash, shape_hash and valid from CONTEXT VALIDATE."""
    import avapy

    bound = _as_plan(plan)
    text = _call(avapy.context_validate, bound.canonical_json())
    return json.loads(text)


def _temp_name() -> str:
    global _SEQ
    _SEQ += 1
    return "%s%d" % (scratch_prefix(), _SEQ)


def _cell(table, name: str, row: int):
    import avapy

    col = table.column(name)
    if name == "step":
        return int(list(avapy.ColToInt(col))[row])
    if name in ("rows_total", "rows_authorized", "candidates", "freshness_limit_ms"):
        return int(list(avapy.ColToLong(col))[row])
    return list(avapy.ColToString(col))[row]


def _read_table(name: str):
    import avapy

    table = avapy.GetTable(name)
    names = list(table.colnames())
    n = int(table.count())
    rows = []
    for i in range(n):
        rows.append({col: _cell(table, col, i) for col in names})
    return rows


def _drop(name: str) -> None:
    import avapy

    try:
        avapy.asql_checked("DROP TABLE " + name)
    except Exception:
        pass


def _hashes_from_detail(detail: str):
    plan_hash = ""
    shape_hash = ""
    for part in str(detail).split():
        if part.startswith("plan_hash="):
            plan_hash = part[len("plan_hash="):]
        elif part.startswith("shape_hash="):
            shape_hash = part[len("shape_hash="):]
    return plan_hash, shape_hash


def explain(plan: Union[ContextPlan, PlanTemplate, Dict[str, Any]]) -> ExplainResult:
    """EXPLAIN CONTEXT into a temporary table, then drop that table."""
    import avapy

    bound = _as_plan(plan)
    name = _temp_name()
    try:
        _call(avapy.context_explain, bound.canonical_json(), name)
        rows = _read_table(name)
    finally:
        _drop(name)
    plan_hash = bound.plan_hash()
    shape_hash = bound.shape_hash()
    policy_revision = ""
    for row in rows:
        if row.get("node") == "plan":
            got_plan, got_shape = _hashes_from_detail(row.get("detail", ""))
            if got_plan:
                plan_hash = got_plan
            if got_shape:
                shape_hash = got_shape
        if row.get("node") == "principal":
            gate = str(row.get("policy_gate") or "")
            prefix = "policy_revision="
            if gate.startswith(prefix):
                policy_revision = gate[len(prefix):].split()[0]
    return ExplainResult(plan_hash, shape_hash, policy_revision, rows)


def run(plan: Union[ContextPlan, PlanTemplate, Dict[str, Any]], into: str) -> ContextPackage:
    """CONTEXT RUN. The caller owns the tables named in the summary."""
    import avapy

    bound = _as_plan(plan)
    text = _call(avapy.context_run, bound.canonical_json(), into)
    return ContextPackage.from_summary(json.loads(text))


def manifest(manifest_id: str) -> Dict[str, Any]:
    """CONTEXT MANIFEST. Returns the stored document."""
    import avapy

    text = _call(avapy.context_manifest, manifest_id)
    return json.loads(text)
