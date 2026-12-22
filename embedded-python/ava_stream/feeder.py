"""A feeder that speaks version 2 on a Unix socket. Standard library only."""

import os
import socket
import time

from . import frame


class FeedError(Exception):
    """A result the feeder does not retry."""

    def __init__(self, ack):
        self.ack = ack
        name = ack.get("result_name", "failed") if isinstance(ack, dict) else "failed"
        Exception.__init__(self, name)


class Feeder(object):
    def __init__(self, socket_path, stream, source_id, partition=0,
                 keep_until="applied", token_env=None, retry_seconds=30,
                 schema_revision=None):
        if keep_until not in ("applied", "durable"):
            raise ValueError("keep_until")
        self.socket_path = socket_path
        self.stream = stream
        self.source_id = source_id
        self.partition = int(partition)
        self.keep_until = keep_until
        self.token_env = token_env
        self.retry_seconds = int(retry_seconds)
        self.schema_revision = schema_revision
        self._sock = None
        self._layout = None
        self._seq = 1
        self._kept = []
        self._next_offset = 1
        self.hello()
        if keep_until == "durable" and not self._layout["position"].get("durable", False):
            self.close()
            raise ValueError("keep_until=durable but the stream is not durable")

    def _token(self):
        if not self.token_env:
            return b""
        return os.environ.get(self.token_env, "").encode("ascii")

    def _connect(self):
        if self._sock is not None:
            return
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(30)
        sock.connect(self.socket_path)
        self._sock = sock

    def hello(self):
        self._connect()
        raw = frame.build_hello(self.stream, self.source_id, self.partition, self._token())
        self._sock.sendall(raw)
        self._layout = self._read_answer()
        if "error" in self._layout:
            err = self._layout["error"]
            self.close()
            raise FeedError({"result_name": err, "error": err})
        if self.schema_revision is None:
            self.schema_revision = int(self._layout["schema_revision"])
        return self._layout

    def _read_answer(self):
        hdr = self._readn(12)
        if hdr[0:4] != b"AVSI":
            raise FeedError({"result_name": "failed"})
        n = int.from_bytes(hdr[8:12], "little")
        return frame.parse_hello_answer(hdr + self._readn(n))

    def _readn(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self._sock.recv(n - len(buf))
            if not chunk:
                raise FeedError({"result_name": "closed", "error": "eof"})
            buf += chunk
        return buf

    def _widths(self):
        return [int(c["width"]) for c in self._layout["columns"]]

    def _flags(self, operation, meta):
        flags = 0
        if self._layout["role"] == "keyed":
            flags |= 1
        if meta.get("row_offsets") is not None:
            flags |= 2
        if meta.get("row_event_times") is not None:
            flags |= 4
        if meta.get("row_ops") is not None:
            flags |= 8
        if meta.get("continues"):
            flags |= 16
        extra = int(meta.get("flags", 0))
        return flags | extra

    def _fields(self, columns, first_offset, last_offset, operation, meta, seq):
        widths = self._widths()
        if len(columns) != len(widths):
            raise ValueError("columns")
        nrows = 0
        if widths and widths[0]:
            nrows = len(columns[0]) // widths[0]
        if "nrows" in meta:
            nrows = int(meta["nrows"])
        fields = {
            "stream_id": int(self._layout["stream_id"]),
            "batch_seq": seq,
            "nrows": nrows,
            "flags": self._flags(operation, meta),
            "source_id": self.source_id,
            "partition": self.partition,
            "schema_revision": int(meta.get("schema_revision", self.schema_revision)),
            "first_offset": int(first_offset),
            "last_offset": int(last_offset),
            "event_time_min_ms": int(meta.get("event_time_min_ms", frame.INT64_MIN)),
            "event_time_max_ms": int(meta.get("event_time_max_ms", frame.INT64_MIN)),
            "observed_time_ms": int(meta.get("observed_time_ms", 1000)),
            "watermark_ms": int(meta.get("watermark_ms", -1)),
            "idempotency_key": meta.get("idempotency_key", "00" * 16),
            "operation": int(operation),
        }
        if fields["flags"] & 2:
            fields["row_offsets"] = list(meta["row_offsets"])
        if fields["flags"] & 4:
            fields["row_event_times"] = list(meta["row_event_times"])
        if fields["flags"] & 8:
            fields["row_ops"] = list(meta["row_ops"])
        body = frame.header_bytes(fields)
        tail = b""
        if fields["flags"] & 2:
            tail += b"".join(frame._u64(x) for x in fields["row_offsets"])
        if fields["flags"] & 4:
            tail += b"".join(frame._i64(x) for x in fields["row_event_times"])
        if fields["flags"] & 8:
            tail += b"".join(frame._u8(x) for x in fields["row_ops"])
        for col in columns:
            tail += bytes(col)
        return fields, body + tail

    def _release(self, ack):
        which = "durable_offset" if self.keep_until == "durable" else "applied_offset"
        passed = int(ack.get(which, 0))
        self._kept = [item for item in self._kept if int(item["last_offset"]) > passed]

    def _raise_terminal(self, ack):
        name = ack.get("result_name")
        if name in ("schema_mismatch", "bad_operation", "bad_batch", "failed",
                    "too_large", "table_full"):
            raise FeedError(ack)

    def _rehello(self, fields, payload):
        self.close()
        self.hello()
        fields["stream_id"] = int(self._layout["stream_id"])
        return frame.header_bytes(fields) + payload[144:]

    def _exchange(self, payload, fields):
        delay = 0.01
        deadline = time.time() + self.retry_seconds
        resent = 0
        while True:
            try:
                self._sock.sendall(payload)
                ack = frame.parse_ack(self._readn(48))
            except FeedError as exc:
                if exc.ack.get("result_name") != "closed" or resent:
                    raise
                payload = self._rehello(fields, payload)
                resent = 1
                continue
            except OSError as exc:
                if isinstance(exc, socket.timeout) or resent:
                    raise FeedError({"result_name": "closed", "error": "eof"})
                payload = self._rehello(fields, payload)
                resent = 1
                continue
            name = ack["result_name"]
            if name == "dropped":
                if time.time() >= deadline:
                    raise FeedError(ack)
                time.sleep(delay)
                delay = min(delay * 2, 1.0)
                continue
            if name == "closed" and resent == 0:
                payload = self._rehello(fields, payload)
                resent = 1
                continue
            self._raise_terminal(ack)
            self._release(ack)
            return ack

    def send(self, columns, first_offset, last_offset, operation=0, **meta):
        seq = self._seq
        self._seq += 1
        fields, payload = self._fields(columns, first_offset, last_offset, operation, meta, seq)
        self._kept.append({
            "payload": payload,
            "fields": fields,
            "last_offset": int(last_offset),
        })
        if int(last_offset) + 1 > self._next_offset:
            self._next_offset = int(last_offset) + 1
        return self._exchange(payload, fields)

    def send_correction(self, columns, event_times, **meta):
        """Upsert facts that were already sent.

        The offsets sit above every offset this feeder has sent. The
        idempotency key is new, so a repeat of an earlier frame is not reused.
        event_times are the event times of the facts being corrected.
        """
        if not event_times:
            raise ValueError("event_times")
        times = [int(t) for t in event_times]
        count = len(times)
        first = self._next_offset
        last = first + count - 1
        key = "%032x" % ((self._seq * 1315423911 + last) & ((1 << 128) - 1))
        fields = dict(meta)
        fields["row_event_times"] = times
        fields["row_offsets"] = list(range(first, last + 1))
        fields["event_time_min_ms"] = min(times)
        fields["event_time_max_ms"] = max(times)
        fields["idempotency_key"] = key
        if "watermark_ms" not in fields:
            fields["watermark_ms"] = fields["event_time_max_ms"]
        return self.send(columns, first, last, 1, **fields)

    def send_group(self, frames):
        """frames is a list of dicts. All but the last are CONTINUES."""
        last = None
        for i, one in enumerate(frames):
            meta = dict(one.get("meta") or {})
            if i + 1 < len(frames):
                meta["continues"] = True
            last = self.send(
                one["columns"],
                one.get("first_offset", 0),
                one.get("last_offset", 0),
                one.get("operation", 0),
                **meta)
        return last

    def pending(self):
        return list(self._kept)

    def resume(self):
        """Hello, then send each kept frame whose last offset is above the durable offset."""
        self.close()
        layout = self.hello()
        durable = int(layout["position"].get("durable_offset", 0))
        acks = []
        items = list(self._kept)
        self._kept = []
        for item in items:
            if int(item["last_offset"]) <= durable:
                continue
            self._kept.append(item)
            acks.append(self._exchange(item["payload"], item["fields"]))
        return acks

    def close(self):
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
