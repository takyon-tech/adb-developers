"""Typed results of a context run. Standard library only."""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Tuple


class ResultInvalid(ValueError):
    pass


class SourceRead(NamedTuple):
    table: str
    version: int
    watermark_kind: str
    watermark_ms: int


class EvidenceSpan(NamedTuple):
    source_id: str
    source_version: int
    span_start: int
    span_end: int
    content_hash: str
    text: Optional[str] = None


_KINDS = ("none", "observed", "source")


class _Parse:
    def __init__(self, text: str):
        self.s = text
        self.i = 0

    def _reject_ws(self) -> None:
        if self.i < len(self.s) and self.s[self.i] in " \t\n\r":
            raise ResultInvalid("snapshot token invalid: whitespace")

    def peek(self) -> str:
        self._reject_ws()
        if self.i >= len(self.s):
            raise ResultInvalid("snapshot token invalid: truncated")
        return self.s[self.i]

    def eat(self, ch: str) -> None:
        if self.peek() != ch:
            raise ResultInvalid("snapshot token invalid: not canonical")
        self.i += 1

    def key(self, want: str, missing: Optional[str] = None) -> None:
        self.eat('"')
        got = []
        while self.i < len(self.s) and self.s[self.i] != '"':
            c = self.s[self.i]
            if c in " \t\n\r" or c == "\\" or ord(c) < 0x20:
                raise ResultInvalid("snapshot token invalid: not canonical")
            got.append(c)
            self.i += 1
        self.eat('"')
        name = "".join(got)
        if name == want:
            return
        if missing:
            raise ResultInvalid("snapshot token invalid: " + missing)
        raise ResultInvalid("snapshot token invalid: unknown key")

    def u64(self) -> int:
        c = self.peek()
        if c in "+-":
            raise ResultInvalid("snapshot token invalid: not canonical")
        if c == "0":
            self.i += 1
            if self.i < len(self.s) and "0" <= self.s[self.i] <= "9":
                raise ResultInvalid("snapshot token invalid: not canonical")
            return 0
        if c < "0" or c > "9":
            raise ResultInvalid("snapshot token invalid: not canonical")
        v = 0
        while self.i < len(self.s) and "0" <= self.s[self.i] <= "9":
            v = v * 10 + (ord(self.s[self.i]) - 48)
            if v > 2 ** 64 - 1:
                raise ResultInvalid("snapshot token invalid: not canonical")
            self.i += 1
        return v

    def i64(self) -> int:
        neg = False
        if self.peek() == "-":
            neg = True
            self.i += 1
        elif self.peek() == "+":
            raise ResultInvalid("snapshot token invalid: not canonical")
        mag = self.u64()
        if neg and mag == 0:
            raise ResultInvalid("snapshot token invalid: not canonical")
        limit = 9223372036854775807
        if not neg:
            if mag > limit:
                raise ResultInvalid("snapshot token invalid: not canonical")
            return mag
        if mag > limit + 1:
            raise ResultInvalid("snapshot token invalid: not canonical")
        if mag == limit + 1:
            return -limit - 1
        return -mag

    def kind(self) -> str:
        self.eat('"')
        got = []
        while self.i < len(self.s) and self.s[self.i] != '"':
            if self.s[self.i] in " \t\n\r":
                raise ResultInvalid("snapshot token invalid: whitespace")
            got.append(self.s[self.i])
            self.i += 1
        self.eat('"')
        name = "".join(got)
        if name not in _KINDS:
            raise ResultInvalid("snapshot token invalid: watermark_kind")
        return name

    def string(self) -> str:
        self.eat('"')
        out = []
        while self.i < len(self.s) and self.s[self.i] != '"':
            c = self.s[self.i]
            if c == "\\":
                self.i += 1
                if self.i >= len(self.s):
                    raise ResultInvalid("snapshot token invalid: truncated")
                e = self.s[self.i]
                self.i += 1
                mapping = {'"': '"', "\\": "\\", "b": "\b", "t": "\t", "n": "\n", "f": "\f", "r": "\r"}
                if e in mapping:
                    out.append(mapping[e])
                    continue
                if e == "u":
                    if self.i + 4 > len(self.s) or self.s[self.i:self.i + 2] != "00":
                        raise ResultInvalid("snapshot token invalid: not canonical")
                    try:
                        u = int(self.s[self.i + 2:self.i + 4], 16)
                    except ValueError:
                        raise ResultInvalid("snapshot token invalid: not canonical")
                    if u >= 0x20:
                        raise ResultInvalid("snapshot token invalid: not canonical")
                    out.append(chr(u))
                    self.i += 4
                    continue
                raise ResultInvalid("snapshot token invalid: not canonical")
            if ord(c) < 0x20:
                raise ResultInvalid("snapshot token invalid: not canonical")
            out.append(c)
            self.i += 1
        self.eat('"')
        return "".join(out)

    def one_read(self, prev: Optional[SourceRead]) -> SourceRead:
        self.eat("{")
        self.key("table")
        self.eat(":")
        table = self.string()
        if prev is not None:
            if table == prev.table:
                raise ResultInvalid("snapshot token invalid: repeated table")
            if table < prev.table:
                raise ResultInvalid("snapshot token invalid: unsorted")
        self.eat(",")
        self.key("version")
        self.eat(":")
        version = self.u64()
        self.eat(",")
        self.key("watermark_kind")
        self.eat(":")
        kind = self.kind()
        self.eat(",")
        self.key("watermark_ms")
        self.eat(":")
        ms = self.i64()
        self.eat("}")
        return SourceRead(table, version, kind, ms)


def _append_string(out: List[str], text: str) -> None:
    out.append('"')
    for ch in text:
        o = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\f":
            out.append("\\f")
        elif ch == "\r":
            out.append("\\r")
        elif o < 0x20:
            out.append("\\u00%02x" % o)
        else:
            out.append(ch)
    out.append('"')


class SnapshotToken(object):
    def __init__(self, epoch: Optional[int], reads: Tuple[SourceRead, ...]):
        self.epoch = epoch
        self.reads = reads

    @classmethod
    def from_json(cls, text: str) -> "SnapshotToken":
        p = _Parse(text)
        p.eat("{")
        p.key("epoch", "missing epoch")
        p.eat(":")
        epoch = p.u64()
        p.eat(",")
        p.key("reads")
        p.eat(":")
        p.eat("[")
        reads = []
        if p.peek() != "]":
            while True:
                prev = reads[-1] if reads else None
                reads.append(p.one_read(prev))
                if p.peek() == "]":
                    break
                p.eat(",")
        p.eat("]")
        p.eat(",")
        p.key("token_version")
        p.eat(":")
        if p.u64() != 1:
            raise ResultInvalid("snapshot token invalid: token_version")
        p.eat("}")
        if p.i != len(p.s):
            raise ResultInvalid("snapshot token invalid: not canonical")
        return cls(epoch, tuple(reads))

    def to_json(self) -> str:
        out = ["{\"epoch\":"]
        out.append(str(0 if self.epoch is None else int(self.epoch)))
        out.append(",\"reads\":[")
        for i, read in enumerate(self.reads):
            if i:
                out.append(",")
            out.append("{\"table\":")
            _append_string(out, read.table)
            out.append(",\"version\":")
            out.append(str(int(read.version)))
            out.append(",\"watermark_kind\":\"")
            if read.watermark_kind not in _KINDS:
                raise ResultInvalid("snapshot token invalid: watermark_kind")
            out.append(read.watermark_kind)
            out.append("\",\"watermark_ms\":")
            out.append(str(int(read.watermark_ms)))
            out.append("}")
        out.append("],\"token_version\":1}")
        return "".join(out)


class ExplainResult(object):
    def __init__(self, plan_hash: str, shape_hash: str, policy_revision: str,
                 rows: List[Dict[str, Any]]):
        self.plan_hash = plan_hash
        self.shape_hash = shape_hash
        self.policy_revision = policy_revision
        self.rows = rows


class ContextPackage(object):
    def __init__(self, manifest_id: str, run_id: str, plan_hash: str, context_hash: str,
                 snapshot: SnapshotToken, deviations: List[Any], into: str,
                 tables: Tuple[str, ...], mode: str = "", adapter_uses: int = 0):
        self.manifest_id = manifest_id
        self.run_id = run_id
        self.plan_hash = plan_hash
        self.context_hash = context_hash
        self.snapshot = snapshot
        self.deviations = deviations
        self.into = into
        self.tables = tables
        self.mode = mode
        self.adapter_uses = adapter_uses

    @classmethod
    def from_summary(cls, obj: Dict[str, Any]) -> "ContextPackage":
        for field in ("manifest_id", "plan_hash", "context_hash", "snapshot"):
            if field not in obj or obj[field] in (None, ""):
                raise ResultInvalid("context package lacks %s" % field)
        snap = obj["snapshot"]
        if isinstance(snap, str):
            token = SnapshotToken.from_json(snap)
        elif isinstance(snap, dict):
            token = SnapshotToken.from_json(_snapshot_text(snap))
        else:
            raise ResultInvalid("context package lacks snapshot")
        devs = obj.get("deviations") or []
        tables = tuple(obj.get("tables") or [])
        return cls(
            str(obj["manifest_id"]),
            str(obj.get("run_id") or ""),
            str(obj["plan_hash"]),
            str(obj["context_hash"]),
            token,
            list(devs),
            str(obj.get("into") or ""),
            tables,
            str(obj.get("mode") or ""),
            int(obj.get("adapter_uses") or 0),
        )

    def table_of(self, operation_id: str) -> str:
        name = self.into + "_" + operation_id
        if name not in self.tables:
            raise ResultInvalid("context package lacks operation %s" % operation_id)
        return name

    def manifest(self, fetch: Callable[[str], Any]) -> Dict[str, Any]:
        got = fetch(self.manifest_id)
        if isinstance(got, str):
            got = json.loads(got)
        return got


def _snapshot_text(snap: Dict[str, Any]) -> str:
    """Serialize a parsed snapshot object in the engine's key order."""
    allowed = {"epoch", "reads", "token_version"}
    for key in snap.keys():
        if key not in allowed:
            raise ResultInvalid("snapshot token invalid: unknown key")
    if "epoch" not in snap or "reads" not in snap or "token_version" not in snap:
        raise ResultInvalid("snapshot token invalid: missing epoch")
    reads_in = snap["reads"]
    if not isinstance(reads_in, list):
        raise ResultInvalid("snapshot token invalid: not canonical")
    parts = ["{\"epoch\":", str(int(snap["epoch"])), ",\"reads\":["]
    prev = ""
    for i, read in enumerate(reads_in):
        if not isinstance(read, dict):
            raise ResultInvalid("snapshot token invalid: not canonical")
        for key in read.keys():
            if key not in ("table", "version", "watermark_kind", "watermark_ms"):
                raise ResultInvalid("snapshot token invalid: unknown key")
        table = read["table"]
        if not isinstance(table, str):
            raise ResultInvalid("snapshot token invalid: not canonical")
        if i and table == prev:
            raise ResultInvalid("snapshot token invalid: repeated table")
        if i and table < prev:
            raise ResultInvalid("snapshot token invalid: unsorted")
        prev = table
        kind = read["watermark_kind"]
        if kind not in _KINDS:
            raise ResultInvalid("snapshot token invalid: watermark_kind")
        if i:
            parts.append(",")
        parts.append("{\"table\":")
        buf: List[str] = []
        _append_string(buf, table)
        parts.extend(buf)
        parts.append(",\"version\":")
        parts.append(str(int(read["version"])))
        parts.append(",\"watermark_kind\":\"")
        parts.append(kind)
        parts.append("\",\"watermark_ms\":")
        parts.append(str(int(read["watermark_ms"])))
        parts.append("}")
    parts.append("],\"token_version\":")
    parts.append(str(int(snap["token_version"])))
    parts.append("}")
    return "".join(parts)


def evidence_spans(manifest: Dict[str, Any]) -> List[EvidenceSpan]:
    body = manifest.get("body") if isinstance(manifest.get("body"), dict) else manifest
    spans = body.get("spans") or []
    out = []
    for span in spans:
        out.append(EvidenceSpan(
            source_id=str(span["source_id"]),
            source_version=int(span["source_version"]),
            span_start=int(span["span_start"]),
            span_end=int(span["span_end"]),
            content_hash=str(span["content_hash"]),
            text=span.get("text"),
        ))
    return out
