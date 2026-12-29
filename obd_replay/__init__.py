"""Scripted ELM327 byte streams with a virtual millisecond clock."""

import json
from collections import deque
from importlib.resources import files
from pathlib import Path


class UnexpectedCommand(ValueError):
    """The write did not match the next scripted request."""


def _milliseconds(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected nonnegative integer milliseconds")
    return value


def _normalize(command):
    return command.replace(b" ", b"").replace(b"\t", b"").upper()


def _unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate JSON field {key!r}")
        fields[key] = value
    return fields


def _parse_step(step):
    if not isinstance(step, dict) or set(step) != {"command", "chunks"}:
        raise ValueError("expected command and chunks")
    command = step["command"]
    if (not isinstance(command, str) or not command.isascii()
            or not command.replace("\t", "").isprintable()):
        raise ValueError("expected printable ASCII command")
    key = _normalize(command.encode())
    if not key or not isinstance(step["chunks"], list):
        raise ValueError("expected nonempty command and a chunk list")
    result = []
    for index, chunk in enumerate(step["chunks"]):
        if not isinstance(chunk, list) or len(chunk) != 2:
            raise ValueError(f"chunk {index}: expected [delay_ms, text]")
        delay, data = chunk
        if not isinstance(data, str) or not data or not data.isascii():
            raise ValueError(f"chunk {index}: expected nonempty ASCII response")
        try:
            result.append((_milliseconds(delay), data.encode()))
        except ValueError as exc:
            raise ValueError(f"chunk {index}: {exc}") from exc
    return key, result


class Replay:
    """One ordered transcript. Time advances only through reads."""

    def __init__(self, steps):
        if not isinstance(steps, list):
            raise ValueError("expected a list of steps")
        self._steps = deque()
        for index, step in enumerate(steps):
            try:
                self._steps.append(_parse_step(step))
            except ValueError as exc:
                raise ValueError(f"step {index}: {exc}") from exc
        self._pending = deque()
        self._now = 0

    @classmethod
    def from_file(cls, path):
        text = Path(path).read_text(encoding="utf-8-sig")
        return cls(json.loads(text, object_pairs_hook=_unique_fields))

    @classmethod
    def demo(cls):
        return cls(json.loads(files(__package__).joinpath("demo.json").read_text(encoding="utf-8")))

    @property
    def now_ms(self):
        return self._now

    @property
    def complete(self):
        """All requests matched and all scripted bytes consumed."""
        return not self._steps and not self._pending

    @property
    def response_pending(self) -> bool:
        """True even when the remaining bytes are scheduled for later."""
        return bool(self._pending)

    @property
    def in_waiting(self) -> int:
        """Bytes available without advancing time."""
        count = 0
        for due, data in self._pending:
            if due > self._now:
                break
            count += len(data)
        return count

    @property
    def next_command(self) -> bytes | None:
        """Normalized next request, without the CR, or None at end of script."""
        return self._steps[0][0] if self._steps else None

    def write(self, data: bytes) -> int:
        """Accept exactly one CR-terminated command, optionally followed by LF."""
        if not isinstance(data, bytes):
            raise TypeError("write requires bytes")
        line = data.removesuffix(b"\n")
        if not line.endswith(b"\r") or b"\r" in line[:-1] or b"\n" in line:
            raise UnexpectedCommand("send one CR-terminated command")
        if self._pending:
            raise RuntimeError("read remaining response bytes before writing")
        if not self._steps:
            raise UnexpectedCommand("transcript exhausted")
        expected, chunks = self._steps[0]
        if _normalize(line[:-1]) != expected:
            raise UnexpectedCommand(f"expected {expected!r}, received {line[:-1]!r}")
        self._steps.popleft()
        due = self._now
        for delay, payload in chunks:
            due += delay
            self._pending.append((due, payload))
        return len(data)

    def read_until(self, marker: bytes = b">", *, timeout_ms: int = 1000) -> bytes:
        """Return through the first marker or all bytes available by the deadline."""
        if not isinstance(marker, bytes) or not marker:
            raise ValueError("marker must be nonempty bytes")
        return self._read(timeout_ms, marker=marker)

    def read(self, size: int = 1, *, timeout_ms: int = 1000) -> bytes:
        """Wait for size bytes or return a partial result at the deadline."""
        if type(size) is not int or size < 0:
            raise ValueError("expected nonnegative integer size")
        return self._read(timeout_ms, size=size)

    def _read(self, timeout_ms, *, marker=None, size=None):
        deadline = self._now + _milliseconds(timeout_ms)
        if size == 0:
            return b""
        output = bytearray()
        while self._pending and self._pending[0][0] <= deadline:
            self._now, data = self._pending.popleft()
            if size is not None:
                take = size - len(output)
                output.extend(data[:take])
                if len(data) > take:
                    self._pending.appendleft((self._now, memoryview(data)[take:]))
                if len(output) == size:
                    return bytes(output)
                continue
            start = max(0, len(output) - len(marker) + 1)
            output.extend(data)
            position = output.find(marker, start)
            if position >= 0:
                end = position + len(marker)
                if end < len(output):
                    self._pending.appendleft((self._now, bytes(output[end:])))
                return bytes(output[:end])
        self._now = deadline
        return bytes(output)
