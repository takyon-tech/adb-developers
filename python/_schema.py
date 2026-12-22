"""Client-side shape and reference checks for a Context Plan.

The engine validates every plan again. This module is a convenience and a
drift check. It implements the keywords the shipped schema uses, and the
shape and reference stages of the server validator. It does not
implement the capability stage.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

Error = Tuple[str, str, str]

SCHEMA_KEYWORDS = frozenset({
    "$schema",
    "$ref",
    "title",
    "type",
    "additionalProperties",
    "required",
    "properties",
    "definitions",
    "const",
    "enum",
    "items",
    "maxItems",
    "maxLength",
    "maxProperties",
    "maximum",
    "minItems",
    "minimum",
    "oneOf",
    "pattern",
    "patternProperties",
    "propertyNames",
    "uniqueItems",
})

_REF_CODES = frozenset({
    "E_DUP_NAME",
    "E_REF_SOURCE",
    "E_REF_PARAM",
    "E_REF_OPERATION",
    "E_REF_ADAPTER",
    "E_OP_FIELDS",
    "E_STRICT_APPROX",
    "E_CAP_ADAPTER",
    "E_CAP_SUBSCRIPTION",
    "E_CAP_VIEW",
    "E_RULE",
})

_INT64_MAX = 9223372036854775807
_INT64_MIN = -9223372036854775808


def schema_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "schemas", "context_plan_v1.json")


def assert_supported_schema(node: Any) -> None:
    """Raise ValueError naming the first schema keyword this module does not implement."""
    _walk_schema(node)


def load_schema(path: Optional[str] = None) -> Dict[str, Any]:
    with open(path or schema_path(), "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    assert_supported_schema(doc)
    return doc


def _walk_schema(node: Any) -> None:
    if isinstance(node, list):
        for item in node:
            if isinstance(item, (dict, list)):
                _walk_schema(item)
        return
    if not isinstance(node, dict):
        return
    for key, value in node.items():
        if key in ("properties", "definitions", "patternProperties"):
            if key not in SCHEMA_KEYWORDS:
                raise ValueError("unsupported schema keyword: %s" % key)
            if isinstance(value, dict):
                for sub in value.values():
                    _walk_schema(sub)
            continue
        if key in ("required", "enum"):
            if key not in SCHEMA_KEYWORDS:
                raise ValueError("unsupported schema keyword: %s" % key)
            continue
        if key not in SCHEMA_KEYWORDS:
            raise ValueError("unsupported schema keyword: %s" % key)
        if isinstance(value, (dict, list)):
            _walk_schema(value)


def _err(code: str, path: str, text: str) -> Error:
    return (code, path, text)


def _is_bool(value: Any) -> bool:
    return type(value) is bool


def _is_int(value: Any) -> bool:
    return type(value) is int


def _is_float(value: Any) -> bool:
    return type(value) is float


def _is_number(value: Any) -> bool:
    return _is_int(value) or _is_float(value)


def _ident_ok(text: str) -> bool:
    if not text or len(text) > 64:
        return False
    c = text[0]
    if not (("A" <= c <= "Z") or ("a" <= c <= "z") or c == "_"):
        return False
    for ch in text[1:]:
        if not (("A" <= ch <= "Z") or ("a" <= ch <= "z") or ("0" <= ch <= "9") or ch == "_"):
            return False
    return True


def _label_ok(text: str) -> bool:
    if not text or len(text) > 128:
        return False
    for ch in text:
        ok = (("A" <= ch <= "Z") or ("a" <= ch <= "z") or ("0" <= ch <= "9")
              or ch in "_.:@-")
        if not ok:
            return False
    return True


def _digits(text: str, at: int, n: int) -> bool:
    if at + n > len(text):
        return False
    for i in range(n):
        if text[at + i] < "0" or text[at + i] > "9":
            return False
    return True


def _timestamp_ok(text: str) -> bool:
    if len(text) != 20 and len(text) != 25:
        return False
    if not (_digits(text, 0, 4) and text[4] == "-" and _digits(text, 5, 2)
            and text[7] == "-" and _digits(text, 8, 2)):
        return False
    if not (text[10] == "T" and _digits(text, 11, 2) and text[13] == ":"
            and _digits(text, 14, 2) and text[16] == ":" and _digits(text, 17, 2)):
        return False
    if len(text) == 20:
        return text[19] == "Z"
    if text[19] not in "+-":
        return False
    return _digits(text, 20, 2) and text[22] == ":" and _digits(text, 23, 2)


def _query_vector_ok(text: str) -> bool:
    if not text:
        return False
    i = 0
    n = len(text)
    while i < n:
        if text[i] == "-":
            i += 1
        if i >= n or text[i] < "0" or text[i] > "9":
            return False
        while i < n and "0" <= text[i] <= "9":
            i += 1
        if i < n and text[i] == ".":
            i += 1
            if i >= n or text[i] < "0" or text[i] > "9":
                return False
            while i < n and "0" <= text[i] <= "9":
                i += 1
        if i == n:
            return True
        if text[i] != " ":
            return False
        i += 1
    return False


def _integer_value(value: Any) -> Optional[int]:
    if _is_bool(value) or not _is_int(value):
        return None
    if value > _INT64_MAX or value < _INT64_MIN:
        return None
    return value


def _answer_key(key: str) -> bool:
    return key in ("answer", "prompt", "model_answer")


def _write_op(op: str) -> bool:
    return op in ("drop", "insert", "update", "delete", "truncate", "alter", "create", "merge")


def _answer_op(op: str) -> bool:
    return op in ("generate", "answer", "complete")


def _unknown(key: str, path: str, errs: List[Error]) -> None:
    if key == "sql":
        errs.append(_err("E_RAW_SQL", path, "raw sql is not allowed"))
    elif _answer_key(key):
        errs.append(_err("E_ANSWER", path, "AVA returns context, not answers"))
    else:
        errs.append(_err("E_UNKNOWN_FIELD", path, "unknown field"))


def _allow_only(obj: Dict[str, Any], keys: List[str], path: str, errs: List[Error]) -> None:
    known = set(keys)
    for key in obj.keys():
        if key not in known:
            _unknown(key, path + "/" + key, errs)


def _check_ident(obj: Dict[str, Any], key: str, path: str, required: bool, errs: List[Error]) -> None:
    if key not in obj:
        if required:
            errs.append(_err("E_MISSING", path + "/" + key, "required field is missing"))
        return
    value = obj[key]
    if not isinstance(value, str):
        errs.append(_err("E_TYPE", path + "/" + key, "expected string"))
        return
    if not _ident_ok(value):
        errs.append(_err("E_PATTERN", path + "/" + key, "not a permitted name or label"))


def _check_label(obj: Dict[str, Any], key: str, path: str, required: bool, errs: List[Error]) -> None:
    if key not in obj:
        if required:
            errs.append(_err("E_MISSING", path + "/" + key, "required field is missing"))
        return
    value = obj[key]
    if not isinstance(value, str):
        errs.append(_err("E_TYPE", path + "/" + key, "expected string"))
        return
    if not _label_ok(value):
        errs.append(_err("E_PATTERN", path + "/" + key, "not a permitted name or label"))


def _range_text(has_min: bool, lo: int, has_max: bool, hi: int) -> str:
    left = lo if has_min else _INT64_MIN
    right = hi if has_max else _INT64_MAX
    return "must be between %d and %d" % (left, right)


def _check_int(obj: Dict[str, Any], key: str, path: str, required: bool,
               has_min: bool, lo: int, has_max: bool, hi: int, errs: List[Error]) -> None:
    if key not in obj:
        if required:
            errs.append(_err("E_MISSING", path + "/" + key, "required field is missing"))
        return
    value = obj[key]
    n = _integer_value(value)
    if n is None:
        if not _is_number(value):
            errs.append(_err("E_TYPE", path + "/" + key, "expected integer"))
        return
    if (has_min and n < lo) or (has_max and n > hi):
        errs.append(_err("E_RANGE", path + "/" + key, _range_text(has_min, lo, has_max, hi)))


def _check_rank_head(obj: Dict[str, Any], path: str, errs: List[Error]) -> None:
    # Absent stays the numeric head. "auto" is the budget-sized head.
    # A number keeps 1..4096. The auto head itself is chosen in 512..4096.
    if "rank_head" not in obj:
        return
    value = obj["rank_head"]
    if isinstance(value, str):
        if value != "auto":
            errs.append(_err("E_ENUM", path + "/rank_head", "must be one of auto"))
        return
    _check_int(obj, "rank_head", path, False, True, 1, True, 4096, errs)


def _check_bool(obj: Dict[str, Any], key: str, path: str, errs: List[Error]) -> None:
    if key not in obj:
        return
    if not _is_bool(obj[key]):
        errs.append(_err("E_TYPE", path + "/" + key, "expected boolean"))


def _check_enum(obj: Dict[str, Any], key: str, path: str, required: bool,
                values: List[str], errs: List[Error]) -> None:
    if key not in obj:
        if required:
            errs.append(_err("E_MISSING", path + "/" + key, "required field is missing"))
        return
    value = obj[key]
    if not isinstance(value, str):
        errs.append(_err("E_TYPE", path + "/" + key, "expected string"))
        return
    if key == "op" and _answer_op(value):
        errs.append(_err("E_ANSWER", path + "/" + key, "AVA returns context, not answers"))
        return
    if key == "op" and _write_op(value):
        errs.append(_err("E_WRITE_OP", path + "/" + key, "write operations are not allowed"))
        return
    if key == "mode" and value == "model_answer":
        errs.append(_err("E_ANSWER", path + "/" + key, "AVA returns context, not answers"))
        return
    if value in values:
        return
    text = "must be one of"
    for item in values:
        text += " " + item
    errs.append(_err("E_ENUM", path + "/" + key, text))


def _check_ident_array(obj: Dict[str, Any], key: str, path: str, required: bool,
                       min_n: int, max_n: int, errs: List[Error]) -> None:
    if key not in obj:
        if required:
            errs.append(_err("E_MISSING", path + "/" + key, "required field is missing"))
        return
    value = obj[key]
    ap = path + "/" + key
    if not isinstance(value, list):
        errs.append(_err("E_TYPE", ap, "expected array"))
        return
    if len(value) < min_n or len(value) > max_n:
        errs.append(_err("E_COUNT", ap, "too many or too few entries"))
    limit = max_n + 1
    for i, item in enumerate(value):
        if i >= limit:
            break
        if not isinstance(item, str):
            errs.append(_err("E_TYPE", ap + "/" + str(i), "expected string"))
        elif not _ident_ok(item):
            errs.append(_err("E_PATTERN", ap + "/" + str(i), "not a permitted name or label"))


def _check_filter(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["col", "op", "value", "param"], path, errs)
    has_value = "value" in obj
    has_param = "param" in obj
    if has_value == has_param:
        errs.append(_err("E_FILTER_VALUE", path, "a filter has exactly one of value and param"))
        return
    _check_ident(obj, "col", path, True, errs)
    _check_enum(obj, "op", path, True, ["eq", "ne", "lt", "le", "gt", "ge"], errs)
    if has_param:
        _check_ident(obj, "param", path, True, errs)
    if has_value:
        value = obj["value"]
        if (not isinstance(value, str) and not _is_bool(value)
                and _integer_value(value) is None and not _is_number(value)):
            errs.append(_err("E_TYPE", path + "/value", "expected string"))


def _check_agg(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["fn", "col", "as"], path, errs)
    _check_enum(obj, "fn", path, True,
                ["SUM", "AVG", "COUNT", "MIN", "MAX", "STD", "SDV", "FIRST", "LAST"], errs)
    _check_ident(obj, "col", path, True, errs)
    _check_ident(obj, "as", path, True, errs)


def _check_order(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["col", "dir"], path, errs)
    _check_ident(obj, "col", path, True, errs)
    _check_enum(obj, "dir", path, False, ["ASC", "DESC"], errs)


def _check_object_array(obj: Dict[str, Any], key: str, path: str, max_n: int,
                        each, errs: List[Error]) -> None:
    if key not in obj:
        return
    value = obj[key]
    ap = path + "/" + key
    if not isinstance(value, list):
        errs.append(_err("E_TYPE", ap, "expected array"))
        return
    if len(value) > max_n:
        errs.append(_err("E_COUNT", ap, "too many or too few entries"))
    n = len(value) if len(value) < max_n else max_n
    for i in range(n):
        each(value[i], ap + "/" + str(i), errs)


def _check_source(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, [
        "name", "table", "role", "key", "event_time_column", "valid_from_column",
        "valid_to_column", "recorded_at_column", "max_source_lag_ms",
    ], path, errs)
    _check_ident(obj, "name", path, True, errs)
    _check_ident(obj, "table", path, True, errs)
    _check_enum(obj, "role", path, False, ["facts", "documents", "chunks"], errs)
    _check_ident_array(obj, "key", path, False, 0, 8, errs)
    _check_ident(obj, "event_time_column", path, False, errs)
    _check_ident(obj, "valid_from_column", path, False, errs)
    _check_ident(obj, "valid_to_column", path, False, errs)
    _check_ident(obj, "recorded_at_column", path, False, errs)
    _check_int(obj, "max_source_lag_ms", path, False, True, 0, False, 0, errs)


def _check_adapter(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["name", "kind", "endpoint", "model_revision", "max_calls", "max_tokens", "decode"],
                path, errs)
    _check_ident(obj, "name", path, True, errs)
    _check_enum(obj, "kind", path, True, ["embed", "rerank", "extract"], errs)
    _check_label(obj, "endpoint", path, True, errs)
    _check_label(obj, "model_revision", path, False, errs)
    _check_int(obj, "max_calls", path, False, True, 0, False, 0, errs)
    _check_int(obj, "max_tokens", path, False, True, 0, False, 0, errs)
    _check_enum(obj, "decode", path, False, ["free", "grammar"], errs)


_ANALYTIC_OPS = ("derive", "statistic", "timeseries")
_ANALYTIC_KEYS = ("rule", "value_col", "order_col", "partition", "name", "args", "method", "y", "x",
                  "p_bp", "features", "asof")
_POOL_KEYS = ("tokens_col", "pool_tokens", "pool_rows_max", "legs", "aspects")
_RANK_KEYS = ("rank_head", "rank_head_per_aspect")
_DRILL_OPS = ("detect_change", "decompose", "price_volume_mix", "attribute", "compare_peers")
_DRILL_KEYS = ("period_col", "entity_col", "window", "min_stat", "dim", "from", "to", "measure",
               "numerator", "denominator", "price_col", "quantity_col", "target", "drivers",
               "intercept", "peer_col", "groups", "at")
_DRILL_ALLOWS = {
    "detect_change": ("period_col", "value_col", "entity_col", "window", "method", "min_stat"),
    "decompose": ("dim", "period_col", "from", "to", "measure", "numerator", "denominator", "entity_col"),
    "price_volume_mix": ("dim", "period_col", "from", "to", "price_col", "quantity_col", "entity_col"),
    "attribute": ("target", "drivers", "period_col", "entity_col", "from", "to", "intercept"),
    "compare_peers": ("entity_col", "period_col", "value_col", "peer_col", "groups", "at"),
}
_DRILL_NEEDS = {
    "price_volume_mix": ("dim", "period_col", "from", "to", "price_col", "quantity_col"),
    "attribute": ("target", "drivers", "period_col"),
    "compare_peers": ("entity_col", "period_col", "value_col"),
}


def _check_pool_aspect(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["id", "terms", "vector_from"], path, errs)
    _check_ident(obj, "id", path, True, errs)
    if "terms" not in obj:
        errs.append(_err("E_MISSING", path + "/terms", "required field is missing"))
    elif not isinstance(obj["terms"], str):
        errs.append(_err("E_TYPE", path + "/terms", "expected string"))
    elif len(obj["terms"]) > 512:
        errs.append(_err("E_COUNT", path + "/terms", "too many or too few entries"))
    _check_ident(obj, "vector_from", path, False, errs)


def _check_feature(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["fn", "n", "alpha_bp"], path, errs)
    if "fn" not in obj:
        errs.append(_err("E_MISSING", path + "/fn", "required field is missing"))
    elif not isinstance(obj["fn"], str):
        errs.append(_err("E_TYPE", path + "/fn", "expected string"))
    _check_int(obj, "n", path, False, True, 1, True, 1000, errs)
    _check_int(obj, "alpha_bp", path, False, True, 1, True, 9999, errs)


def _check_pool_rank_shape(obj: Dict[str, Any], path: str, errs: List[Error]) -> None:
    # Check the pool shape and rank bounds.
    _check_ident(obj, "tokens_col", path, False, errs)
    _check_int(obj, "pool_tokens", path, False, True, 1, True, 16000000, errs)
    _check_int(obj, "pool_rows_max", path, False, True, 1, True, 1000000, errs)
    if "legs" in obj:
        legs = obj["legs"]
        lp = path + "/legs"
        if not isinstance(legs, dict):
            errs.append(_err("E_TYPE", lp, "expected object"))
        else:
            _allow_only(legs, ["bm25", "vec", "memory"], lp, errs)
            _check_enum(legs, "bm25", lp, False, ["auto", "off"], errs)
            _check_enum(legs, "vec", lp, False, ["auto", "off"], errs)
            _check_enum(legs, "memory", lp, False, ["auto", "off"], errs)
    _check_object_array(obj, "aspects", path, 32, _check_pool_aspect, errs)
    _check_rank_head(obj, path, errs)
    _check_int(obj, "rank_head_per_aspect", path, False, True, 0, True, 256, errs)


def _check_analytic_shape(obj: Dict[str, Any], path: str, errs: List[Error]) -> None:
    # Check the analytic operation shape.
    for key in ("rule", "method"):
        if key in obj and not isinstance(obj[key], str):
            errs.append(_err("E_TYPE", path + "/" + key, "expected string"))
    for key in ("value_col", "order_col", "name", "y"):
        _check_ident(obj, key, path, False, errs)
    _check_ident_array(obj, "partition", path, False, 0, 4, errs)
    _check_ident_array(obj, "x", path, False, 1, 8, errs)
    _check_int(obj, "p_bp", path, False, True, 0, True, 10000, errs)
    if "args" in obj:
        args = obj["args"]
        ap = path + "/args"
        if not isinstance(args, dict):
            errs.append(_err("E_TYPE", ap, "expected object"))
        else:
            _allow_only(args, ["from", "to", "periods_per_year", "group", "window"], ap, errs)
            _check_enum(args, "from", ap, False, ["first", "last"], errs)
            _check_enum(args, "to", ap, False, ["first", "last"], errs)
            _check_int(args, "periods_per_year", ap, False, True, 1, True, 365, errs)
            _check_ident_array(args, "group", ap, False, 0, 4, errs)
            _check_int(args, "window", ap, False, True, 2, True, 1000, errs)
    if "features" in obj:
        feats = obj["features"]
        fp = path + "/features"
        if not isinstance(feats, list):
            errs.append(_err("E_TYPE", fp, "expected array"))
        else:
            if len(feats) == 0 or len(feats) > 16:
                errs.append(_err("E_COUNT", fp, "too many or too few entries"))
            for i in range(min(len(feats), 16)):
                _check_feature(feats[i], fp + "/" + str(i), errs)
    if "asof" in obj:
        asof = obj["asof"]
        ap = path + "/asof"
        if not isinstance(asof, dict):
            errs.append(_err("E_TYPE", ap, "expected object"))
        else:
            _allow_only(asof, ["source", "on", "by", "columns"], ap, errs)
            _check_ident(asof, "source", ap, True, errs)
            _check_ident(asof, "on", ap, True, errs)
            _check_ident_array(asof, "by", ap, False, 0, 4, errs)
            _check_ident_array(asof, "columns", ap, True, 1, 16, errs)


def _check_drill_shape(obj: Dict[str, Any], path: str, errs: List[Error]) -> None:
    # Check drill types only. The window, groups and the
    # driver count are E_COUNT in the field stage, not E_RANGE here.
    for key in ("period_col", "entity_col", "dim", "measure", "numerator", "denominator", "price_col",
                "quantity_col", "target", "peer_col"):
        _check_ident(obj, key, path, False, errs)
    for key in ("window", "min_stat", "groups"):
        if key in obj and _integer_value(obj[key]) is None and not _is_float(obj[key]):
            errs.append(_err("E_TYPE", path + "/" + key, "expected integer"))
    for key in ("from", "to"):
        if key in obj and not isinstance(obj[key], str) and _integer_value(obj[key]) is None \
                and not _is_float(obj[key]):
            errs.append(_err("E_TYPE", path + "/" + key, "expected string or integer"))
    _check_bool(obj, "intercept", path, errs)
    _check_ident_array(obj, "drivers", path, False, 0, 64, errs)
    if "at" in obj and not isinstance(obj["at"], str) and not _is_number(obj["at"]):
        errs.append(_err("E_TYPE", path + "/at", "expected string or number"))


def _check_operation(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, [
        "id", "op", "source", "output", "columns", "filters", "group_by", "aggs", "order_by",
        "limit", "text_col", "vec_col", "query_text", "query_param", "query_vector", "top_k",
        "adapter", "input", "extract_schema", "query_vector_from", "binds",
    ] + list(_POOL_KEYS) + list(_RANK_KEYS) + list(_ANALYTIC_KEYS) + list(_DRILL_KEYS), path, errs)
    _check_ident(obj, "id", path, True, errs)
    _check_enum(obj, "op", path, True, ["select", "aggregate", "search", "embed", "rerank", "extract",
                                        "pool", "rank"] + list(_ANALYTIC_OPS) + list(_DRILL_OPS), errs)
    _check_ident(obj, "source", path, True, errs)
    _check_enum(obj, "output", path, False, ["facts", "evidence"], errs)
    _check_ident_array(obj, "columns", path, False, 1, 64, errs)
    _check_object_array(obj, "filters", path, 16, _check_filter, errs)
    _check_ident_array(obj, "group_by", path, False, 0, 8, errs)
    if "aggs" in obj:
        aggs = obj["aggs"]
        ap = path + "/aggs"
        if not isinstance(aggs, list):
            errs.append(_err("E_TYPE", ap, "expected array"))
        else:
            if len(aggs) == 0 or len(aggs) > 16:
                errs.append(_err("E_COUNT", ap, "too many or too few entries"))
            n = len(aggs) if len(aggs) < 16 else 16
            for i in range(n):
                _check_agg(aggs[i], ap + "/" + str(i), errs)
    _check_object_array(obj, "order_by", path, 8, _check_order, errs)
    _check_int(obj, "limit", path, False, True, 1, True, 10000, errs)
    _check_ident(obj, "text_col", path, False, errs)
    _check_ident(obj, "vec_col", path, False, errs)
    if "query_text" in obj:
        value = obj["query_text"]
        if not isinstance(value, str):
            errs.append(_err("E_TYPE", path + "/query_text", "expected string"))
        elif len(value) > 4096:
            errs.append(_err("E_COUNT", path + "/query_text", "too many or too few entries"))
    _check_ident(obj, "query_param", path, False, errs)
    if "query_vector" in obj:
        value = obj["query_vector"]
        if not isinstance(value, str):
            errs.append(_err("E_TYPE", path + "/query_vector", "expected string"))
        elif not _query_vector_ok(value):
            errs.append(_err("E_PATTERN", path + "/query_vector", "not a permitted name or label"))
    _check_int(obj, "top_k", path, False, True, 1, True, 100, errs)
    _check_ident(obj, "adapter", path, False, errs)
    _check_ident(obj, "input", path, False, errs)
    _check_ident(obj, "query_vector_from", path, False, errs)
    _check_pool_rank_shape(obj, path, errs)
    _check_analytic_shape(obj, path, errs)
    _check_drill_shape(obj, path, errs)
    if "extract_schema" not in obj:
        return
    sch = obj["extract_schema"]
    sp = path + "/extract_schema"
    if not isinstance(sch, dict):
        errs.append(_err("E_TYPE", sp, "expected object"))
        return
    if len(sch) > 32:
        errs.append(_err("E_COUNT", sp, "too many or too few entries"))
        return
    for key, value in sch.items():
        kp = sp + "/" + key
        if not _ident_ok(key):
            errs.append(_err("E_PATTERN", kp, "not a permitted name or label"))
        if not isinstance(value, str):
            errs.append(_err("E_TYPE", kp, "expected string"))
        elif len(value) > 16:
            errs.append(_err("E_COUNT", kp, "too many or too few entries"))


def _check_principal(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["tenant", "subject", "policy_scope"], path, errs)
    _check_label(obj, "tenant", path, True, errs)
    _check_label(obj, "subject", path, True, errs)
    if "policy_scope" not in obj:
        return
    value = obj["policy_scope"]
    ap = path + "/policy_scope"
    if not isinstance(value, list):
        errs.append(_err("E_TYPE", ap, "expected array"))
        return
    if len(value) > 16:
        errs.append(_err("E_COUNT", ap, "too many or too few entries"))
    seen = set()
    for i, item in enumerate(value):
        if i >= 17:
            break
        if not isinstance(item, str):
            errs.append(_err("E_TYPE", ap + "/" + str(i), "expected string"))
            continue
        if not _label_ok(item):
            errs.append(_err("E_PATTERN", ap + "/" + str(i), "not a permitted name or label"))
        if item in seen:
            errs.append(_err("E_DUP_NAME", ap + "/" + str(i), "name is used twice"))
        else:
            seen.add(item)


def _check_parameters(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    if len(obj) > 64:
        errs.append(_err("E_COUNT", path, "too many or too few entries"))
    for key, value in obj.items():
        ap = path + "/" + key
        if not _ident_ok(key):
            errs.append(_err("E_PATTERN", ap, "not a permitted name or label"))
        if (not isinstance(value, str) and not _is_bool(value)
                and _integer_value(value) is None and not _is_number(value)):
            errs.append(_err("E_TYPE", ap, "expected string"))
        elif _is_number(value) and _integer_value(value) is None and not _is_float(value):
            errs.append(_err("E_TYPE", ap, "expected integer"))
        elif not isinstance(value, str) and not _is_bool(value) and not _is_number(value):
            errs.append(_err("E_TYPE", ap, "expected string"))


def _check_time(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["known_at", "valid_at", "snapshot"], path, errs)
    for key in ("known_at", "valid_at"):
        if key not in obj:
            continue
        value = obj[key]
        if not isinstance(value, str):
            errs.append(_err("E_TYPE", path + "/" + key, "expected string"))
        elif not _timestamp_ok(value):
            errs.append(_err("E_PATTERN", path + "/" + key, "not a permitted name or label"))
    _check_enum(obj, "snapshot", path, False, ["latest"], errs)


def _counter_known(name: str) -> bool:
    low = name.lower()
    if name == "" or low in ("heuristic", "chars4", "chars/4"):
        return True
    return ("cl100k" in low or "gpt-4" in low or "gpt-3.5" in low
            or low.startswith("openai:") or low.startswith("xai:"))


def _check_token_counter(obj: Dict[str, Any], path: str, errs: List[Error]) -> None:
    # Match the server's token counter validation.
    if "token_counter" not in obj:
        return
    value = obj["token_counter"]
    at = path + "/token_counter"
    if isinstance(value, str) and value.startswith("rho:"):
        errs.append(_err("E_COUNTER_UNKNOWN", at, "rho: is internal"))
        return
    before = len(errs)
    _check_label(obj, "token_counter", path, False, errs)
    if len(errs) != before or _counter_known(value):
        return
    if value.startswith("calibrated:"):
        adapter = value[len("calibrated:"):]
        if _label_ok(adapter) and len(adapter) <= 48 and ":" not in adapter and "@" not in adapter:
            return
    errs.append(_err("E_COUNTER_UNKNOWN", at, "token counter '%s' is not known" % value))


def _check_requirements(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, [
        "correctness", "max_source_lag_ms", "context_deadline_ms", "max_input_tokens",
        "max_context_cost_microusd", "max_adapter_calls", "min_evidence_coverage_bp",
        "min_search_recall_bp", "citations_required", "token_counter", "token_margin_bp",
    ], path, errs)
    _check_enum(obj, "correctness", path, True, ["strict", "bounded", "exploratory"], errs)
    _check_int(obj, "max_source_lag_ms", path, False, True, 0, False, 0, errs)
    _check_int(obj, "context_deadline_ms", path, False, True, 1, False, 0, errs)
    _check_int(obj, "max_input_tokens", path, False, True, 1, False, 0, errs)
    _check_int(obj, "max_context_cost_microusd", path, False, True, 0, False, 0, errs)
    _check_int(obj, "max_adapter_calls", path, False, True, 0, False, 0, errs)
    _check_int(obj, "min_evidence_coverage_bp", path, False, True, 0, True, 10000, errs)
    _check_int(obj, "min_search_recall_bp", path, False, True, 0, True, 10000, errs)
    _check_bool(obj, "citations_required", path, errs)
    _check_token_counter(obj, path, errs)
    _check_int(obj, "token_margin_bp", path, False, True, 0, True, 5000, errs)


def _check_approximations(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["approximate_search", "stale_view", "reused_candidates", "skipped_adapter"], path, errs)
    _check_bool(obj, "approximate_search", path, errs)
    _check_bool(obj, "stale_view", path, errs)
    _check_bool(obj, "reused_candidates", path, errs)
    _check_bool(obj, "skipped_adapter", path, errs)


def _check_evidence(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["required", "max_spans", "spans_from"], path, errs)
    _check_bool(obj, "required", path, errs)
    _check_int(obj, "max_spans", path, False, True, 1, True, 1000, errs)
    _check_ident_array(obj, "spans_from", path, False, 0, 32, errs)


def _check_response(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["mode"], path, errs)
    _check_enum(obj, "mode", path, True, ["context_only", "structured_result", "subscription"], errs)


def _check_output_schema(obj: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(obj, dict):
        errs.append(_err("E_TYPE", path, "expected object"))
        return
    _allow_only(obj, ["name", "revision"], path, errs)
    _check_ident(obj, "name", path, True, errs)
    _check_int(obj, "revision", path, False, True, 1, False, 0, errs)


def _shape_failed(errs: List[Error]) -> bool:
    for code, _path, _text in errs:
        if code not in _REF_CODES:
            return True
    return False


def _str_at(obj: Any, key: str) -> str:
    if not isinstance(obj, dict) or key not in obj or not isinstance(obj[key], str):
        return ""
    return obj[key]


def _note_dup(seen: Dict[str, str], name: str, path: str, errs: List[Error]) -> None:
    if not name:
        return
    if name in seen:
        errs.append(_err("E_DUP_NAME", path, "name is used twice"))
    else:
        seen[name] = path


_OP_FIELD_TEXT = "field does not belong to this operation, or a field it needs is missing"
_EXTRACT_TEXT = "extract_schema is not valid"
_EXTRACT_RESERVED = frozenset({
    "infer_job", "infer_attempt", "model_revision", "prompt_revision", "input_hash",
})


def _extract_type_ok(raw: str) -> bool:
    text = raw.strip()
    if text.endswith("?"):
        text = text[:-1].rstrip()
    if not text:
        return False
    upper = text.upper()
    if upper in ("INT", "LONG", "DOUBLE", "BOOL", "DATE", "DATETIME"):
        return True
    if upper.startswith("VARCHAR(") and upper.endswith(")"):
        mid = upper[8:-1]
        if mid.isdigit():
            width = int(mid)
            return 1 <= width <= 4096
    return False


def _extract_schema_values_ok(sch: Any) -> bool:
    if not isinstance(sch, dict):
        return False
    for key, value in sch.items():
        if not isinstance(key, str) or not _ident_ok(key) or key in _EXTRACT_RESERVED:
            return False
        if not isinstance(value, str) or not value or len(value) > 16 or not _extract_type_ok(value):
            return False
    return True


def _add_op_field(errs: List[Error], path: str) -> None:
    errs.append(_err("E_OP_FIELDS", path, _OP_FIELD_TEXT))


def _refuse_keys(op: Dict[str, Any], keys, path: str, errs: List[Error]) -> None:
    for key in keys:
        if key in op:
            _add_op_field(errs, path + "/" + key)


def _check_analytic_fields(op: Dict[str, Any], kind: str, path: str, errs: List[Error]) -> None:
    # Use E_RULE for an unknown rule,
    # method or fn and for a missing rule argument.
    _refuse_keys(op, ("columns", "aggs", "order_by", "limit", "text_col", "vec_col", "query_text",
                      "query_param", "query_vector", "query_vector_from", "top_k", "adapter",
                      "extract_schema", "binds") + _POOL_KEYS + _RANK_KEYS, path, errs)
    if op.get("output") != "facts":
        _add_op_field(errs, path + "/output")
    if kind == "derive":
        for key in ("input", "rule", "value_col", "name"):
            if key not in op:
                _add_op_field(errs, path + "/" + key)
        _refuse_keys(op, ("filters", "group_by", "method", "y", "x", "p_bp", "features", "asof"), path, errs)
        rule = op.get("rule")
        if not isinstance(rule, str):
            return
        ends = rule in ("pp_delta", "pct_change")
        grouped = rule in ("rank_within", "share_of_total")
        if not ends and not grouped and rule not in ("cagr", "zscore"):
            errs.append(_err("E_RULE", path + "/rule",
                             "rule must be one of pp_delta pct_change cagr rank_within zscore share_of_total"))
            return
        if (ends or rule in ("cagr", "zscore")) and "order_col" not in op:
            _add_op_field(errs, path + "/order_col")
        if grouped:
            _refuse_keys(op, ("order_col", "partition"), path, errs)
        args = op.get("args") if isinstance(op.get("args"), dict) else {}
        if rule == "cagr" and "periods_per_year" not in args:
            errs.append(_err("E_RULE", path + "/args/periods_per_year", "rule cagr needs periods_per_year"))
        if grouped and "group" not in args:
            errs.append(_err("E_RULE", path + "/args/group", "rule " + rule + " needs group"))
        for key in args:
            fits = ((key in ("from", "to") and ends) or (key == "periods_per_year" and rule == "cagr")
                    or (key == "group" and grouped) or (key == "window" and rule == "zscore"))
            if not fits:
                _add_op_field(errs, path + "/args/" + key)
        return
    if kind == "statistic":
        for key in ("method", "y"):
            if key not in op:
                _add_op_field(errs, path + "/" + key)
        _refuse_keys(op, ("rule", "value_col", "order_col", "partition", "name", "args", "features", "asof"),
                     path, errs)
        if "input" in op and "filters" in op:
            _add_op_field(errs, path + "/filters")
        if isinstance(op.get("group_by"), list) and len(op["group_by"]) > 4:
            errs.append(_err("E_COUNT", path + "/group_by", "too many or too few entries"))
        method = op.get("method")
        if not isinstance(method, str):
            return
        if method not in ("STD", "PERCENTILE", "CORR", "REGRESS"):
            errs.append(_err("E_RULE", path + "/method", "method must be one of STD PERCENTILE CORR REGRESS"))
            return
        if method == "PERCENTILE" and "p_bp" not in op:
            errs.append(_err("E_RULE", path + "/p_bp", "method PERCENTILE needs p_bp"))
        if method != "PERCENTILE" and "p_bp" in op:
            _add_op_field(errs, path + "/p_bp")
        wants_x = method in ("CORR", "REGRESS")
        if wants_x and "x" not in op:
            errs.append(_err("E_RULE", path + "/x", "method " + method + " needs x"))
        if not wants_x and "x" in op:
            _add_op_field(errs, path + "/x")
        if method == "CORR" and isinstance(op.get("x"), list) and len(op["x"]) != 1:
            errs.append(_err("E_COUNT", path + "/x", "too many or too few entries"))
        if method == "REGRESS" and "group_by" in op:
            _add_op_field(errs, path + "/group_by")
        return
    for key in ("value_col", "order_col", "features"):
        if key not in op:
            _add_op_field(errs, path + "/" + key)
    _refuse_keys(op, ("group_by", "rule", "name", "args", "method", "y", "x", "p_bp"), path, errs)
    if "input" in op and "filters" in op:
        _add_op_field(errs, path + "/filters")
    feats = op.get("features")
    if not isinstance(feats, list):
        return
    for i, f in enumerate(feats):
        fp = path + "/features/" + str(i)
        if not isinstance(f, dict) or not isinstance(f.get("fn"), str):
            continue
        fn = f["fn"]
        moving = fn in ("LAG", "LEAD", "MAVG", "MSTD", "MSUM", "LAGRET")
        if not moving and fn != "EMA":
            errs.append(_err("E_RULE", fp + "/fn", "fn must be one of LAG LEAD EMA MAVG MSTD MSUM LAGRET"))
            continue
        if fn == "EMA" and "alpha_bp" not in f:
            errs.append(_err("E_RULE", fp + "/alpha_bp", "fn EMA needs alpha_bp"))
        if fn == "EMA" and "n" in f:
            _add_op_field(errs, fp + "/n")
        if moving and "n" not in f:
            errs.append(_err("E_RULE", fp + "/n", "fn " + fn + " needs n"))
        if moving and "alpha_bp" in f:
            _add_op_field(errs, fp + "/alpha_bp")


def _same_bound(a: Any, b: Any) -> bool:
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    x = _integer_value(a)
    y = _integer_value(b)
    return x is not None and y is not None and x == y


def _check_drill_fields(op: Dict[str, Any], kind: str, path: str, errs: List[Error]) -> None:
    # Check drill fields. Foreign keys are
    # reported before a missing field.
    _refuse_keys(op, ("columns", "group_by", "aggs", "order_by", "limit", "text_col", "vec_col", "query_text",
                      "query_param", "query_vector", "query_vector_from", "top_k", "adapter", "input",
                      "extract_schema", "binds") + _POOL_KEYS + _RANK_KEYS
                 + ("rule", "order_col", "partition", "name", "args", "y", "x", "p_bp", "features", "asof"),
                 path, errs)
    allowed = _DRILL_ALLOWS[kind]
    for key in _DRILL_KEYS + ("value_col", "method"):
        if key in op and key not in allowed:
            _add_op_field(errs, path + "/" + key)
    if op.get("output") != "facts":
        _add_op_field(errs, path + "/output")
    if kind == "detect_change":
        for key in ("period_col", "value_col"):
            if key not in op:
                _add_op_field(errs, path + "/" + key)
        method = op.get("method")
        if isinstance(method, str) and method not in ("zscore", "cusum"):
            errs.append(_err("E_ENUM", path + "/method", "must be one of zscore cusum"))
    elif kind == "decompose":
        for key in ("dim", "period_col", "from", "to"):
            if key not in op:
                _add_op_field(errs, path + "/" + key)
        measure = "measure" in op
        num = "numerator" in op
        den = "denominator" in op
        if measure and (num or den):
            _add_op_field(errs, path + "/numerator")
        if not measure and not (num and den):
            _add_op_field(errs, path + ("/denominator" if num else "/measure"))
    else:
        for key in _DRILL_NEEDS[kind]:
            if key not in op:
                _add_op_field(errs, path + "/" + key)
    for key in ("window", "groups"):
        n = _integer_value(op.get(key))
        if n is not None and (n < 2 or n > 100):
            errs.append(_err("E_COUNT", path + "/" + key, "too many or too few entries"))
    drivers = op.get("drivers")
    if isinstance(drivers, list) and (len(drivers) < 1 or len(drivers) > 8):
        errs.append(_err("E_COUNT", path + "/drivers", "too many or too few entries"))
    if "from" in op and "to" in op and _same_bound(op["from"], op["to"]):
        _add_op_field(errs, path + "/from")


def _check_op_fields(op: Any, path: str, errs: List[Error]) -> None:
    if not isinstance(op, dict) or "op" not in op or not isinstance(op["op"], str):
        return
    kind = op["op"]
    if kind in _DRILL_OPS:
        _check_drill_fields(op, kind, path, errs)
        return
    _refuse_keys(op, _DRILL_KEYS, path, errs)
    if kind in _ANALYTIC_OPS:
        _check_analytic_fields(op, kind, path, errs)
        return
    _refuse_keys(op, _ANALYTIC_KEYS, path, errs)
    if kind != "pool":
        _refuse_keys(op, _POOL_KEYS, path, errs)
    if kind != "rank":
        _refuse_keys(op, _RANK_KEYS, path, errs)
    if kind == "pool":
        for key in ("text_col", "vec_col", "pool_tokens"):
            if key not in op:
                _add_op_field(errs, path + "/" + key)
        if ("query_vector" in op) == ("query_vector_from" in op):
            _add_op_field(errs, path + "/query_vector")
        has_text = "query_text" in op
        if has_text == ("query_param" in op):
            _add_op_field(errs, path + ("/query_text" if has_text else "/query_param"))
        _refuse_keys(op, ("top_k", "output", "limit", "order_by", "columns", "aggs", "group_by", "adapter",
                          "input", "extract_schema", "binds"), path, errs)
        return
    if kind == "rank":
        if "adapter" not in op:
            _add_op_field(errs, path + "/adapter")
        _refuse_keys(op, ("output", "filters", "group_by", "aggs", "order_by", "limit", "text_col", "vec_col",
                          "query_text", "query_param", "query_vector", "query_vector_from", "top_k",
                          "extract_schema", "binds"), path, errs)
        return
    if kind == "select":
        if "columns" not in op:
            _add_op_field(errs, path + "/columns")
        for key in ("group_by", "aggs", "text_col", "vec_col", "query_text", "query_param",
                    "query_vector", "top_k", "adapter", "input", "extract_schema"):
            if key in op:
                _add_op_field(errs, path + "/" + key)
    elif kind == "aggregate":
        if "aggs" not in op:
            _add_op_field(errs, path + "/aggs")
        for key in ("columns", "order_by", "limit", "text_col", "vec_col", "query_text",
                    "query_param", "query_vector", "top_k", "adapter", "input", "extract_schema"):
            if key in op:
                _add_op_field(errs, path + "/" + key)
    elif kind == "search":
        for key in ("text_col", "vec_col", "top_k"):
            if key not in op:
                _add_op_field(errs, path + "/" + key)
        if ("query_vector" in op) == ("query_vector_from" in op):
            _add_op_field(errs, path + "/query_vector")
        has_text = "query_text" in op
        has_param = "query_param" in op
        if has_text == has_param:
            _add_op_field(errs, path + ("/query_text" if has_text else "/query_param"))
        for key in ("columns", "group_by", "aggs", "order_by", "limit", "adapter", "input",
                    "extract_schema"):
            if key in op:
                _add_op_field(errs, path + "/" + key)
    elif kind in ("embed", "rerank"):
        if "adapter" not in op:
            _add_op_field(errs, path + "/adapter")
        for key in ("output", "filters", "group_by", "aggs", "order_by", "limit", "text_col",
                    "vec_col", "query_text", "query_param", "query_vector", "top_k",
                    "extract_schema"):
            if key in op:
                _add_op_field(errs, path + "/" + key)
    elif kind == "extract":
        sp = path + "/extract_schema"
        if "extract_schema" not in op:
            _add_op_field(errs, sp)
        else:
            sch = op["extract_schema"]
            if not isinstance(sch, dict):
                errs.append(_err("E_EXTRACT_SCHEMA", sp, _EXTRACT_TEXT))
            elif len(sch) > 32:
                errs.append(_err("E_COUNT", sp, "too many or too few entries"))
            elif not _extract_schema_values_ok(sch):
                errs.append(_err("E_EXTRACT_SCHEMA", sp, _EXTRACT_TEXT))
        if "adapter" not in op:
            _add_op_field(errs, path + "/adapter")
        for key in ("output", "filters", "group_by", "aggs", "order_by", "limit", "text_col",
                    "vec_col", "query_text", "query_param", "query_vector", "top_k"):
            if key in op:
                _add_op_field(errs, path + "/" + key)


def _check_adapter_ops(doc: Dict[str, Any], errs: List[Error]) -> None:
    ops = doc.get("operations")
    if not isinstance(ops, list):
        return
    earlier = []
    adapter_kind = {}
    adapters = doc.get("adapters")
    if isinstance(adapters, list):
        for item in adapters:
            if isinstance(item, dict):
                adapter_kind[_str_at(item, "name")] = _str_at(item, "kind")
    for i, op in enumerate(ops):
        if not isinstance(op, dict):
            earlier.append(("", ""))
            continue
        kind = _str_at(op, "op")
        ident = _str_at(op, "id")
        if kind in ("embed", "rerank", "extract", "rank"):
            base = "/operations/" + str(i)
            adapter = _str_at(op, "adapter")
            want_kind = "rerank" if kind == "rank" else kind
            if (not adapter) or adapter not in adapter_kind or adapter_kind[adapter] != want_kind:
                errs.append(_err("E_ADAPTER_KIND", base + "/adapter",
                                  "adapter kind does not match the operation"))
            incoming = _str_at(op, "input")
            at = -1
            for e, row in enumerate(earlier):
                if row[0] == incoming:
                    at = e
            if ((not incoming) or at < 0 or (kind == "rerank" and earlier[at][1] != "search")
                    or (kind == "rank" and earlier[at][1] != "pool")):
                errs.append(_err("E_ADAPTER_INPUT", base + "/input",
                                  "adapter input is not an operation this adapter can read"))
            cols = op.get("columns")
            one = (isinstance(cols, list) and len(cols) == 1 and isinstance(cols[0], str)
                   and cols[0] != "")
            if not one:
                errs.append(_err("E_ADAPTER_INPUT", base + "/columns",
                                  "adapter input is not an operation this adapter can read"))
        earlier.append((ident, kind))


def _check_references(doc: Dict[str, Any], errs: List[Error]) -> None:
    sources: Dict[str, str] = {}
    adapters: Dict[str, str] = {}
    ops: Dict[str, str] = {}
    arr = doc.get("sources")
    if isinstance(arr, list):
        for i, item in enumerate(arr):
            if isinstance(item, dict):
                _note_dup(sources, _str_at(item, "name"), "/sources/" + str(i) + "/name", errs)
    arr = doc.get("adapters")
    if isinstance(arr, list):
        for i, item in enumerate(arr):
            if isinstance(item, dict):
                _note_dup(adapters, _str_at(item, "name"), "/adapters/" + str(i) + "/name", errs)
    arr = doc.get("operations")
    if isinstance(arr, list):
        for i, item in enumerate(arr):
            if isinstance(item, dict):
                _note_dup(ops, _str_at(item, "id"), "/operations/" + str(i) + "/id", errs)
    params = {}
    if isinstance(doc.get("parameters"), dict):
        for key in doc["parameters"].keys():
            params[key] = 1
    arr = doc.get("operations")
    if isinstance(arr, list):
        for i, op in enumerate(arr):
            if not isinstance(op, dict):
                continue
            base = "/operations/" + str(i)
            source = _str_at(op, "source")
            if source and source not in sources:
                errs.append(_err("E_REF_SOURCE", base + "/source", "source is not declared"))
            adapter = _str_at(op, "adapter")
            if adapter and adapter not in adapters:
                errs.append(_err("E_REF_ADAPTER", base + "/adapter", "adapter is not declared"))
            incoming = _str_at(op, "input")
            if incoming and incoming not in ops and incoming not in params:
                errs.append(_err("E_REF_OPERATION", base + "/input", "operation is not declared"))
            elif incoming and _str_at(op, "op") in _ANALYTIC_OPS:
                # The input is an earlier facts op with known output columns.
                earlier_facts = False
                for e in range(i):
                    prev = arr[e]
                    if not isinstance(prev, dict) or _str_at(prev, "id") != incoming:
                        continue
                    k = _str_at(prev, "op")
                    earlier_facts = ((k in ("select", "aggregate") or k in _ANALYTIC_OPS)
                                     and _str_at(prev, "output") == "facts")
                if not earlier_facts:
                    errs.append(_err("E_REF_OPERATION", base + "/input",
                                      "input is not an earlier facts operation"))
            asof = op.get("asof")
            if isinstance(asof, dict):
                asrc = _str_at(asof, "source")
                if asrc and asrc not in sources:
                    errs.append(_err("E_REF_SOURCE", base + "/asof/source", "source is not declared"))
            qparam = _str_at(op, "query_param")
            if qparam and qparam not in params:
                errs.append(_err("E_REF_PARAM", base + "/query_param", "parameter is not declared"))
            filters = op.get("filters")
            if isinstance(filters, list):
                for f, item in enumerate(filters):
                    if not isinstance(item, dict):
                        continue
                    param = _str_at(item, "param")
                    if param and param not in params:
                        errs.append(_err(
                            "E_REF_PARAM",
                            base + "/filters/" + str(f) + "/param",
                            "parameter is not declared"))
            _check_op_fields(op, base, errs)
    _check_adapter_ops(doc, errs)
    ev = doc.get("evidence")
    if isinstance(ev, dict) and isinstance(ev.get("spans_from"), list):
        for i, item in enumerate(ev["spans_from"]):
            if isinstance(item, str) and item not in ops:
                errs.append(_err("E_REF_OPERATION", "/evidence/spans_from/" + str(i),
                                  "operation is not declared"))
    strict = False
    req = doc.get("requirements")
    if isinstance(req, dict) and req.get("correctness") == "strict":
        strict = True
    approx = doc.get("approximations")
    if strict and isinstance(approx, dict):
        any_flag = False
        for flag in ("approximate_search", "stale_view", "reused_candidates", "skipped_adapter"):
            if _is_bool(approx.get(flag)) and approx.get(flag):
                any_flag = True
        if any_flag:
            errs.append(_err("E_STRICT_APPROX", "/requirements/correctness",
                              "correctness strict permits no approximation"))


def _check_root(doc: Dict[str, Any], errs: List[Error], need_principal: bool) -> None:
    _allow_only(doc, [
        "plan_version", "name", "view", "principal", "sources", "adapters", "parameters",
        "time", "operations", "output_schema", "requirements", "approximations", "evidence",
        "response",
    ], "", errs)
    if "plan_version" not in doc:
        errs.append(_err("E_MISSING", "/plan_version", "required field is missing"))
    elif not isinstance(doc["plan_version"], str):
        errs.append(_err("E_TYPE", "/plan_version", "expected string"))
    elif doc["plan_version"] != "1":
        errs.append(_err("E_VERSION", "/plan_version", "plan_version must be \"1\""))
    _check_ident(doc, "name", "", False, errs)
    _check_ident(doc, "view", "", False, errs)
    if "principal" not in doc:
        if need_principal:
            errs.append(_err("E_MISSING", "/principal", "required field is missing"))
    else:
        _check_principal(doc["principal"], "/principal", errs)
    if "sources" not in doc:
        errs.append(_err("E_MISSING", "/sources", "required field is missing"))
    elif not isinstance(doc["sources"], list):
        errs.append(_err("E_TYPE", "/sources", "expected array"))
    else:
        arr = doc["sources"]
        if len(arr) == 0 or len(arr) > 32:
            errs.append(_err("E_COUNT", "/sources", "too many or too few entries"))
        n = len(arr) if len(arr) < 32 else 32
        for i in range(n):
            _check_source(arr[i], "/sources/" + str(i), errs)
    if "adapters" in doc:
        arr = doc["adapters"]
        if not isinstance(arr, list):
            errs.append(_err("E_TYPE", "/adapters", "expected array"))
        else:
            if len(arr) > 8:
                errs.append(_err("E_COUNT", "/adapters", "too many or too few entries"))
            n = len(arr) if len(arr) < 8 else 8
            for i in range(n):
                _check_adapter(arr[i], "/adapters/" + str(i), errs)
    if "parameters" in doc:
        _check_parameters(doc["parameters"], "/parameters", errs)
    if "time" in doc:
        _check_time(doc["time"], "/time", errs)
    if "operations" not in doc:
        errs.append(_err("E_MISSING", "/operations", "required field is missing"))
    elif not isinstance(doc["operations"], list):
        errs.append(_err("E_TYPE", "/operations", "expected array"))
    else:
        arr = doc["operations"]
        if len(arr) == 0 or len(arr) > 32:
            errs.append(_err("E_COUNT", "/operations", "too many or too few entries"))
        n = len(arr) if len(arr) < 32 else 32
        for i in range(n):
            _check_operation(arr[i], "/operations/" + str(i), errs)
    if "output_schema" in doc:
        _check_output_schema(doc["output_schema"], "/output_schema", errs)
    if "requirements" not in doc:
        errs.append(_err("E_MISSING", "/requirements", "required field is missing"))
    else:
        _check_requirements(doc["requirements"], "/requirements", errs)
    if "approximations" in doc:
        _check_approximations(doc["approximations"], "/approximations", errs)
    if "evidence" in doc:
        _check_evidence(doc["evidence"], "/evidence", errs)
    if "response" not in doc:
        errs.append(_err("E_MISSING", "/response", "required field is missing"))
    else:
        _check_response(doc["response"], "/response", errs)


def check_document(doc: Any, need_principal: bool = True, numbers_checked: bool = False) -> List[Error]:
    """Shape and reference errors for a parsed object. Floats are E_NUMBER."""
    errs: List[Error] = []
    if not numbers_checked:
        _walk_numbers(doc, "", errs)
        if errs:
            return errs
    if not isinstance(doc, dict):
        return [_err("E_ROOT", "", "plan must be a JSON object")]
    before = 0
    _check_root(doc, errs, need_principal)
    if _shape_failed(errs) and len(errs) > before:
        return errs
    if _shape_failed(errs):
        return errs
    ref_at = len(errs)
    _check_references(doc, errs)
    if len(errs) != ref_at:
        return errs
    return errs


def _pointer_escape(key: str) -> str:
    return key.replace("~", "~0").replace("/", "~1")


def _walk_numbers(value: Any, path: str, errs: List[Error]) -> None:
    if isinstance(value, dict):
        for key in sorted(value.keys()):
            _walk_numbers(value[key], path + "/" + _pointer_escape(key), errs)
        return
    if isinstance(value, list):
        for i, item in enumerate(value):
            _walk_numbers(item, path + "/" + str(i), errs)
        return
    if _is_float(value):
        errs.append(_err("E_NUMBER", path, "numbers in a plan are integers"))
        return
    if _is_int(value) and (value > _INT64_MAX or value < _INT64_MIN):
        errs.append(_err(
            "E_RANGE", path,
            "must be between -9223372036854775808 and 9223372036854775807"))


def _raw_neg_zero(text: str) -> bool:
    in_str = False
    esc = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            i += 1
            continue
        if ch != "-" and (ch < "0" or ch > "9"):
            i += 1
            continue
        j = i
        if text[j] == "-":
            j += 1
        digits = j
        while j < n:
            c = text[j]
            if not (("0" <= c <= "9") or c in ".eE+-"):
                break
            j += 1
        if j > digits and text[i:j] == "-0":
            return True
        if j > i:
            i = j
        else:
            i += 1
    return False


class _DupKeys(Exception):
    pass


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise _DupKeys()
        out[key] = value
    return out


def _too_deep(text: str) -> bool:
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
            continue
        if ch in "{[":
            if depth >= 32:
                return True
            depth += 1
        elif ch in "}]":
            if depth:
                depth -= 1
    return False


def check_text(text: str, need_principal: bool = True) -> List[Error]:
    """Errors for the raw JSON the engine's ContextPlan::check would see."""
    if len(text.encode("utf-8")) > 262144:
        return [_err("E_SIZE", "", "plan is larger than 262144 bytes")]
    if _too_deep(text):
        return [_err("E_JSON", "", "plan is nested too deeply")]
    try:
        doc = json.loads(text, object_pairs_hook=_pairs)
    except _DupKeys:
        return [_err("E_DUP_NAME", "", "name is used twice")]
    except ValueError as exc:
        return [_err("E_JSON", "", "not valid JSON: %s" % exc)]
    if not isinstance(doc, dict):
        return [_err("E_ROOT", "", "plan must be a JSON object")]
    walked: List[Error] = []
    _walk_numbers(doc, "", walked)
    if walked:
        return walked
    if _raw_neg_zero(text):
        return [_err("E_NUMBER", "", "numbers in a plan are integers")]
    return check_document(doc, need_principal, numbers_checked=True)
