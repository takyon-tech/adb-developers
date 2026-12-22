"""Build and read version-2 stream messages. Standard library only."""

import json
import math
import struct
import zlib

INT64_MIN = -9223372036854775808
INT64_MAX = 9223372036854775807

RESULT_NAMES = (
    "applied",
    "held",
    "duplicate",
    "dropped",
    "overlap",
    "schema_mismatch",
    "bad_operation",
    "bad_batch",
    "closed",
    "failed",
    "too_large",
    "table_full",
)

_SIGNED = ("SHORT", "INT", "LONG", "DATE", "TIME", "DATETIME2", "DATETIME2TZ")
_UNSIGNED = ("USHORT", "UINT", "ULONG")
_FLOATS = ("FLOAT", "DOUBLE")


def _u8(n):
    return struct.pack("<B", int(n) & 0xFF)


def _u16(n):
    return struct.pack("<H", int(n) & 0xFFFF)


def _u32(n):
    return struct.pack("<I", int(n) & 0xFFFFFFFF)


def _u64(n):
    return struct.pack("<Q", int(n) & 0xFFFFFFFFFFFFFFFF)


def _i64(n):
    return struct.pack("<q", int(n))


def _ru16(b, at):
    return struct.unpack_from("<H", b, at)[0]


def _ru32(b, at):
    return struct.unpack_from("<I", b, at)[0]


def _ru64(b, at):
    return struct.unpack_from("<Q", b, at)[0]


def _ri64(b, at):
    return struct.unpack_from("<q", b, at)[0]


def _crc32(data):
    return zlib.crc32(data) & 0xFFFFFFFF


def _pad(text, n):
    raw = text.encode("ascii") if isinstance(text, str) else bytes(text)
    if len(raw) > n:
        raise ValueError("source_id")
    return raw + (b"\x00" * (n - len(raw)))


def _source_ok(raw):
    if len(raw) != 32:
        raise ValueError("source_id")
    n = raw.find(b"\x00")
    if n < 1:
        raise ValueError("source_id")
    body = raw[:n]
    for c in body:
        ok = (48 <= c <= 57) or (65 <= c <= 90) or (97 <= c <= 122) or c in (95, 46, 58, 45)
        if not ok:
            raise ValueError("source_id")
    if raw[n:] != b"\x00" * (32 - n):
        raise ValueError("source_id")
    return body.decode("ascii")


def _rule(name):
    raise ValueError(name)


def header_bytes(fields, crc_override=None):
    src = fields.get("source_id_raw")
    if src is None:
        src = _pad(fields.get("source_id", "svc"), 32)
    elif isinstance(src, str):
        src = src.encode("ascii")
    if len(src) != 32:
        _rule("source_id")
    key = bytes.fromhex(fields.get("idempotency_key", "00" * 16))
    if len(key) != 16:
        _rule("idempotency_key")
    body = b"".join([
        b"AVS2",
        _u16(2),
        _u16(144),
        _u64(fields.get("stream_id", 42)),
        _u64(fields.get("batch_seq", 1)),
        _u32(fields.get("nrows", 0)),
        _u32(fields.get("flags", 0)),
        src,
        _u32(fields.get("partition", 0)),
        _u32(fields.get("schema_revision", 1)),
        _u64(fields.get("first_offset", 0)),
        _u64(fields.get("last_offset", 0)),
        _i64(fields.get("event_time_min_ms", INT64_MIN)),
        _i64(fields.get("event_time_max_ms", INT64_MIN)),
        _i64(fields.get("observed_time_ms", 1000)),
        _i64(fields.get("watermark_ms", -1)),
        key,
        _u8(fields.get("operation", 0)),
        b"\x00\x00\x00",
    ])
    if len(body) != 140:
        _rule("header_bytes")
    c = _crc32(body) if crc_override is None else int(crc_override)
    return body + _u32(c)


def _column_bytes(fields):
    out = b""
    for col in fields.get("columns") or []:
        out += pack_column(col["type"], int(col["width"]), col.get("values") or [])
    return out


def _row_tail(fields):
    n = int(fields.get("nrows", 0))
    flags = int(fields.get("flags", 0))
    tail = b""
    if flags & 2:
        offs = fields.get("row_offsets") or []
        if len(offs) != n:
            _rule("row_offsets")
        tail += b"".join(_u64(x) for x in offs)
    if flags & 4:
        times = fields.get("row_event_times") or []
        if len(times) != n:
            _rule("row_event_times")
        tail += b"".join(_i64(x) for x in times)
    if flags & 8:
        ops = fields.get("row_ops") or []
        if len(ops) != n:
            _rule("row_operations")
        tail += b"".join(_u8(x) for x in ops)
    tail += _column_bytes(fields)
    return tail


def build_frame(fields):
    """Bytes of one version-2 frame, header then row blocks then columns."""
    return header_bytes(fields) + _row_tail(fields)


def _check_header(hdr):
    if len(hdr) < 144:
        _rule("header_bytes")
    if hdr[0:4] != b"AVS2":
        _rule("magic")
    if _ru16(hdr, 4) != 2:
        _rule("version")
    if _ru16(hdr, 6) != 144:
        _rule("header_bytes")
    if _ru32(hdr, 140) != _crc32(hdr[:140]):
        _rule("checksum")
    if hdr[137] != 0 or hdr[138] != 0 or hdr[139] != 0:
        _rule("reserved")
    flags = _ru32(hdr, 28)
    if flags & ~0x1F:
        _rule("flags")
    nrows = _ru32(hdr, 24)
    if nrows > 65536:
        _rule("nrows")
    source = _source_ok(hdr[32:64])
    first = _ru64(hdr, 72)
    last = _ru64(hdr, 80)
    if not (first == 0 and last == 0) and last < first:
        _rule("offsets")
    observed = _ri64(hdr, 104)
    if observed <= 0:
        _rule("observed_time_ms")
    operation = hdr[136]
    if operation > 2:
        _rule("operation")
    return {
        "stream_id": _ru64(hdr, 8),
        "batch_seq": _ru64(hdr, 16),
        "nrows": nrows,
        "flags": flags,
        "source_id": source,
        "partition": _ru32(hdr, 64),
        "schema_revision": _ru32(hdr, 68),
        "first_offset": first,
        "last_offset": last,
        "event_time_min_ms": _ri64(hdr, 88),
        "event_time_max_ms": _ri64(hdr, 96),
        "observed_time_ms": observed,
        "watermark_ms": _ri64(hdr, 112),
        "idempotency_key": hdr[120:136].hex(),
        "operation": operation,
    }


def _check_rows(fields, offsets, ops):
    n = fields["nrows"]
    flags = fields["flags"]
    if flags & 2:
        if offsets is None or len(offsets) != n:
            _rule("row_offsets")
        for i in range(n):
            if i and offsets[i] < offsets[i - 1]:
                _rule("row_offsets")
        if n and (offsets[0] != fields["first_offset"] or offsets[-1] != fields["last_offset"]):
            _rule("row_offsets")
    if flags & 8 and n:
        if ops is None or len(ops) != n:
            _rule("row_operations")
        for op in ops:
            if op not in (1, 2):
                _rule("row_operations")


def parse_frame(data, columns=None):
    """Parse one frame. Raises ValueError naming the first broken rule."""
    raw = bytes(data)
    fields = _check_header(raw[:144])
    n = fields["nrows"]
    flags = fields["flags"]
    at = 144
    offsets = None
    times = None
    ops = None
    if flags & 2:
        need = n * 8
        if at + need > len(raw):
            _rule("row_offsets")
        offsets = [_ru64(raw, at + i * 8) for i in range(n)]
        at += need
        fields["row_offsets"] = offsets
    if flags & 4:
        need = n * 8
        if at + need > len(raw):
            _rule("row_event_times")
        times = [_ri64(raw, at + i * 8) for i in range(n)]
        at += need
        fields["row_event_times"] = times
    if flags & 8:
        if at + n > len(raw):
            _rule("row_operations")
        ops = list(raw[at:at + n])
        at += n
        fields["row_ops"] = ops
    _check_rows(fields, offsets, ops)
    fields["column_bytes"] = raw[at:]
    if columns:
        got = []
        cursor = at
        for col in columns:
            width = int(col["width"])
            vals, cursor = _unpack_column(col["type"], width, raw, cursor, n)
            one = {"type": col["type"], "width": width, "values": vals}
            got.append(one)
        fields["columns"] = got
    return fields


def parse_ack(data):
    raw = bytes(data)
    if len(raw) != 48 or raw[0:4] != b"AVSA":
        _rule("magic")
    if _ru16(raw, 4) != 2:
        _rule("version")
    if _ru16(raw, 6) != 48:
        _rule("header_bytes")
    result = _ru32(raw, 24)
    name = RESULT_NAMES[result] if result < len(RESULT_NAMES) else "failed"
    return {
        "stream_id": _ru64(raw, 8),
        "batch_seq": _ru64(raw, 16),
        "result": result,
        "result_name": name,
        "rows_applied": _ru32(raw, 28),
        "applied_offset": _ru64(raw, 32),
        "durable_offset": _ru64(raw, 40),
    }


def build_hello(name, source_id, partition=0, token=b""):
    tok = token.encode("ascii") if isinstance(token, str) else bytes(token)
    if len(tok) > 4096:
        _rule("token_bytes")
    body = b"".join([
        b"AVSH",
        _u16(2),
        _u16(112),
        _pad(name, 64),
        _pad(source_id, 32),
        _u32(partition),
        _u32(len(tok)),
    ])
    if len(body) != 112:
        _rule("header_bytes")
    return body + tok


def parse_hello(data):
    raw = bytes(data)
    if len(raw) < 112 or raw[0:4] != b"AVSH":
        _rule("magic")
    if _ru16(raw, 4) != 2 or _ru16(raw, 6) != 112:
        _rule("header_bytes")
    token_bytes = _ru32(raw, 108)
    if token_bytes > 4096 or 112 + token_bytes != len(raw):
        _rule("token_bytes")
    name = raw[8:72].split(b"\x00", 1)[0].decode("ascii")
    source = _source_ok(raw[72:104])
    return {
        "name": name,
        "source_id": source,
        "partition": _ru32(raw, 104),
        "token": raw[112:].decode("ascii"),
    }


def parse_hello_answer(data):
    raw = bytes(data)
    if len(raw) < 12 or raw[0:4] != b"AVSI":
        _rule("magic")
    if _ru16(raw, 4) != 2:
        _rule("version")
    n = _ru32(raw, 8)
    if 12 + n != len(raw):
        _rule("header_bytes")
    return json.loads(raw[12:].decode("utf-8"))


def _signed_max(width):
    return (1 << (width * 8 - 1)) - 1


def _unsigned_max(width):
    return (1 << (width * 8)) - 1


def pack_column(type_name, width, values):
    """Stored bytes of one column. None is the null of the type."""
    name = type_name.upper()
    width = int(width)
    if width <= 0:
        _rule("width")
    out = b""
    for value in values:
        if name in _SIGNED or name in _UNSIGNED:
            if value is None:
                value = _signed_max(width) if name in _SIGNED else _unsigned_max(width)
            raw = struct.pack("<q", int(value)) if name in _SIGNED else struct.pack("<Q", int(value))
            if name in _SIGNED and int(value) < 0:
                raw = struct.pack("<q", int(value))
            out += raw[:width]
        elif name == "DOUBLE":
            if value is None or (isinstance(value, float) and math.isnan(value)):
                out += struct.pack("<d", float("nan"))
            else:
                out += struct.pack("<d", float(value))
        elif name == "FLOAT":
            if value is None or (isinstance(value, float) and math.isnan(value)):
                out += struct.pack("<f", float("nan"))
            else:
                out += struct.pack("<f", float(value))
        elif name == "BOOL":
            bit = 0 if value is None or value is False else 1
            out += _u8(bit)
        elif name in ("CHAR", "VARCHAR"):
            if value is None:
                text = b""
            else:
                text = value.encode("utf-8") if isinstance(value, str) else bytes(value)
            if len(text) > width - 1:
                raise ValueError("text longer than width-1")
            out += text + (b"\x00" * (width - len(text)))
        else:
            raise ValueError("type")
    return out


def _unpack_column(type_name, width, raw, at, nrows):
    name = type_name.upper()
    vals = []
    for _ in range(nrows):
        chunk = raw[at:at + width]
        if len(chunk) != width:
            _rule("columns")
        if name in ("CHAR", "VARCHAR"):
            vals.append(chunk.split(b"\x00", 1)[0].decode("utf-8"))
        elif name in _SIGNED:
            num = 0
            for i, b in enumerate(chunk):
                num |= b << (8 * i)
            if chunk[-1] & 0x80:
                num -= 1 << (width * 8)
            vals.append(num)
        elif name in _UNSIGNED or name == "BOOL":
            num = 0
            for i, b in enumerate(chunk):
                num |= b << (8 * i)
            vals.append(num)
        elif name == "DOUBLE":
            vals.append(struct.unpack("<d", chunk)[0])
        elif name == "FLOAT":
            vals.append(struct.unpack("<f", chunk)[0])
        else:
            vals.append(chunk.hex())
        at += width
    return vals, at
