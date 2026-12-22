"""Build a Context Plan and its canonical JSON. Does not import the engine."""

from __future__ import annotations

import hashlib
import json
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from ava_client._schema import check_document, check_text

Error = Tuple[str, str, str]

_ANSWER_MODES = ("context_only", "structured_result", "subscription")


class PlanInvalid(ValueError):
    """One or more plan errors, in the engine's order."""

    def __init__(self, errors: Sequence[Error]):
        self.errors = [(str(c), str(p), str(t)) for c, p, t in errors]
        if not self.errors:
            self.errors = [("E_JSON", "", "not valid JSON")]
        code, path, text = self.errors[0]
        super(PlanInvalid, self).__init__(
            "context plan invalid: %s at %s: %s" % (code, path, text))


def canonical_json(doc: Mapping[str, Any]) -> str:
    return json.dumps(doc, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _raise_if(errors: Sequence[Error]) -> None:
    if errors:
        raise PlanInvalid(errors)


def validate(plan: Mapping[str, Any], need_principal: bool = True) -> List[Error]:
    """Shape and reference errors. An empty list means the plan passed those stages."""
    if not isinstance(plan, dict):
        return [("E_ROOT", "", "plan must be a JSON object")]
    return check_document(plan, need_principal)


def from_json(text: str) -> "ContextPlan":
    errors = check_text(text, True)
    _raise_if(errors)
    doc = json.loads(text)
    return ContextPlan(doc)


def usd_to_microusd(amount: str) -> int:
    """Decimal dollars to integer micro-USD. '0.03' is 30000."""
    try:
        dec = Decimal(amount)
    except (InvalidOperation, ValueError):
        raise PlanInvalid([("E_NUMBER", "", "numbers in a plan are integers")])
    micro = dec * Decimal(1000000)
    if micro != micro.to_integral_value():
        raise PlanInvalid([("E_NUMBER", "", "numbers in a plan are integers")])
    return int(micro)


def ratio_to_bp(ratio: str) -> int:
    """Decimal ratio to integer basis points. '0.95' is 9500."""
    try:
        dec = Decimal(ratio)
    except (InvalidOperation, ValueError):
        raise PlanInvalid([("E_NUMBER", "", "numbers in a plan are integers")])
    bp = dec * Decimal(10000)
    if bp != bp.to_integral_value():
        raise PlanInvalid([("E_NUMBER", "", "numbers in a plan are integers")])
    return int(bp)


def vector_to_text(values: Sequence[float]) -> str:
    """Space-separated decimals, no exponent. Binary floats are not used."""
    parts = []
    for value in values:
        if type(value) is bool or type(value) not in (int, float):
            raise PlanInvalid([("E_NUMBER", "", "numbers in a plan are integers")])
        try:
            dec = Decimal(str(value))
        except InvalidOperation:
            raise PlanInvalid([("E_NUMBER", "", "numbers in a plan are integers")])
        if not dec.is_finite():
            raise PlanInvalid([("E_NUMBER", "", "numbers in a plan are integers")])
        parts.append(format(dec, "f"))
    if not parts:
        raise PlanInvalid([("E_PATTERN", "", "not a permitted name or label")])
    return " ".join(parts)


def _reject_float(value: Any, path: str) -> None:
    if type(value) is float:
        raise PlanInvalid([("E_NUMBER", path, "numbers in a plan are integers")])


def _copy(doc: Mapping[str, Any]) -> Dict[str, Any]:
    return json.loads(json.dumps(doc))


class PlanTemplate(object):
    """A plan with no principal."""

    def __init__(self, doc: Mapping[str, Any]):
        self._doc = _copy(doc)
        self._doc.pop("principal", None)

    def to_dict(self) -> Dict[str, Any]:
        return _copy(self._doc)

    def shape_hash(self) -> str:
        return _sha(canonical_json(self._doc))

    def bind(self, principal: Mapping[str, Any]) -> "ContextPlan":
        doc = self.to_dict()
        doc["principal"] = _copy(principal)
        _raise_if(validate(doc, True))
        return ContextPlan(doc)


class ContextPlan(object):
    def __init__(self, doc: Mapping[str, Any]):
        self._doc = _copy(doc)

    def to_dict(self) -> Dict[str, Any]:
        return _copy(self._doc)

    def canonical_json(self) -> str:
        return canonical_json(self._doc)

    def plan_hash(self) -> str:
        return _sha(self.canonical_json())

    def shape_hash(self) -> str:
        doc = self.to_dict()
        doc.pop("principal", None)
        doc.pop("parameters", None)
        return _sha(canonical_json(doc))


class ContextPlanBuilder(object):
    """Field names follow conf/schemas/context_plan_v1.json. No identity setters."""

    def __init__(self, name: Optional[str] = None):
        self._doc = {
            "plan_version": "1",
            "sources": [],
            "operations": [],
            "requirements": {},
            "response": {},
        }
        if name is not None:
            self._doc["name"] = name

    def source(self, name: str, table: str, role: Optional[str] = None,
               key: Optional[Sequence[str]] = None,
               event_time_column: Optional[str] = None,
               valid_from_column: Optional[str] = None,
               valid_to_column: Optional[str] = None,
               recorded_at_column: Optional[str] = None,
               max_source_lag_ms: Optional[int] = None) -> "ContextPlanBuilder":
        row = {"name": name, "table": table}
        if role is not None:
            row["role"] = role
        if key is not None:
            row["key"] = list(key)
        if event_time_column is not None:
            row["event_time_column"] = event_time_column
        if valid_from_column is not None:
            row["valid_from_column"] = valid_from_column
        if valid_to_column is not None:
            row["valid_to_column"] = valid_to_column
        if recorded_at_column is not None:
            row["recorded_at_column"] = recorded_at_column
        if max_source_lag_ms is not None:
            _reject_float(max_source_lag_ms, "/sources")
            row["max_source_lag_ms"] = max_source_lag_ms
        self._doc["sources"].append(row)
        return self

    def adapter(self, name: str, kind: str, endpoint: str,
                model_revision: Optional[str] = None,
                max_calls: Optional[int] = None,
                max_tokens: Optional[int] = None) -> "ContextPlanBuilder":
        row = {"name": name, "kind": kind, "endpoint": endpoint}
        if model_revision is not None:
            row["model_revision"] = model_revision
        if max_calls is not None:
            _reject_float(max_calls, "/adapters")
            row["max_calls"] = max_calls
        if max_tokens is not None:
            _reject_float(max_tokens, "/adapters")
            row["max_tokens"] = max_tokens
        self._doc.setdefault("adapters", []).append(row)
        return self

    def parameter(self, name: str, value: Union[str, int, bool]) -> "ContextPlanBuilder":
        _reject_float(value, "/parameters/" + name)
        if type(value) not in (str, int, bool):
            raise PlanInvalid([("E_TYPE", "/parameters/" + name, "expected string")])
        self._doc.setdefault("parameters", {})[name] = value
        return self

    def time(self, known_at: Optional[str] = None, valid_at: Optional[str] = None,
             snapshot: Optional[str] = None) -> "ContextPlanBuilder":
        row = self._doc.setdefault("time", {})
        if known_at is not None:
            row["known_at"] = known_at
        if valid_at is not None:
            row["valid_at"] = valid_at
        if snapshot is not None:
            row["snapshot"] = snapshot
        return self

    def select(self, id: str, source: str, columns: Sequence[str], filters=None,
               order_by=None, limit: Optional[int] = None,
               output: Optional[str] = None) -> "ContextPlanBuilder":
        row = {"id": id, "op": "select", "source": source, "columns": list(columns)}
        if filters is not None:
            row["filters"] = filters
        if order_by is not None:
            row["order_by"] = order_by
        if limit is not None:
            _reject_float(limit, "/operations")
            row["limit"] = limit
        if output is not None:
            row["output"] = output
        self._doc["operations"].append(row)
        return self

    def aggregate(self, id: str, source: str, aggs: Sequence[Mapping[str, str]],
                  group_by=None, filters=None,
                  output: Optional[str] = None) -> "ContextPlanBuilder":
        row = {"id": id, "op": "aggregate", "source": source, "aggs": list(aggs)}
        if group_by is not None:
            row["group_by"] = list(group_by)
        if filters is not None:
            row["filters"] = filters
        if output is not None:
            row["output"] = output
        self._doc["operations"].append(row)
        return self

    def search(self, id: str, source: str, text_col: str, vec_col: str,
               query_vector: Union[str, Sequence[float]], top_k: int,
               query_text: Optional[str] = None, query_param: Optional[str] = None,
               filters=None, output: Optional[str] = None) -> "ContextPlanBuilder":
        _reject_float(top_k, "/operations")
        if isinstance(query_vector, str):
            vector = query_vector
        else:
            vector = vector_to_text(query_vector)
        row = {
            "id": id,
            "op": "search",
            "source": source,
            "text_col": text_col,
            "vec_col": vec_col,
            "query_vector": vector,
            "top_k": top_k,
        }
        if query_text is not None:
            row["query_text"] = query_text
        if query_param is not None:
            row["query_param"] = query_param
        if filters is not None:
            row["filters"] = filters
        if output is not None:
            row["output"] = output
        self._doc["operations"].append(row)
        return self

    def output_schema(self, name: str, revision: Optional[int] = None) -> "ContextPlanBuilder":
        row = {"name": name}
        if revision is not None:
            _reject_float(revision, "/output_schema/revision")
            row["revision"] = revision
        self._doc["output_schema"] = row
        return self

    def require(self, correctness: str, **limits: Any) -> "ContextPlanBuilder":
        row = {"correctness": correctness}
        for key, value in limits.items():
            _reject_float(value, "/requirements/" + key)
            row[key] = value
        self._doc["requirements"] = row
        return self

    def approximations(self, **flags: bool) -> "ContextPlanBuilder":
        self._doc["approximations"] = dict(flags)
        return self

    def evidence(self, required: Optional[bool] = None, max_spans: Optional[int] = None,
                 spans_from: Optional[Sequence[str]] = None) -> "ContextPlanBuilder":
        row = {}
        if required is not None:
            row["required"] = required
        if max_spans is not None:
            _reject_float(max_spans, "/evidence/max_spans")
            row["max_spans"] = max_spans
        if spans_from is not None:
            row["spans_from"] = list(spans_from)
        self._doc["evidence"] = row
        return self

    def response(self, mode: str) -> "ContextPlanBuilder":
        if mode not in _ANSWER_MODES:
            raise PlanInvalid([
                ("E_ANSWER", "/response/mode", "AVA returns context, not answers")
                if mode in ("model_answer", "answer", "prompt")
                else ("E_ENUM", "/response/mode",
                      "must be one of context_only structured_result subscription")
            ])
        self._doc["response"] = {"mode": mode}
        return self

    def template(self) -> PlanTemplate:
        doc = _copy(self._doc)
        doc.pop("principal", None)
        _raise_if(validate(doc, False))
        return PlanTemplate(doc)
