"""Opt-in post-dispatch response deadlines for one-shot HTTP connections."""
from contextlib import nullcontext
from dataclasses import dataclass
import http.client
import math
import socket
import threading
import time

from .wire_debug import CapturedResponse


@dataclass(frozen=True)
class NetworkDeadlines:
    header: float
    body: float
    total: float

    def __post_init__(self):
        for value in (self.header, self.body, self.total):
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError("invalid network deadline")


class DeadlineExpired(TimeoutError):
    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


class Watchdog:
    def __init__(self, handle, deadline, reason):
        self.handle = handle
        self.deadline = deadline
        self.reason = reason
        self.expired = threading.Event()

    def cancel(self):
        self.expired.set()
        try:
            self.handle.shutdown(socket.SHUT_RDWR)
        except OSError:
            # Peer may already be closed; monotonic deadline remains authoritative.
            pass

    def check(self):
        if self.expired.is_set() or time.monotonic() >= self.deadline:
            raise DeadlineExpired(self.reason)

    def __enter__(self):
        self.check()
        self.timer = threading.Timer(max(0, self.deadline - time.monotonic()), self.cancel)
        self.timer.start()
        return self.check

    def __exit__(self, exc_type, exc, traceback):
        try:
            if isinstance(exc, (OSError, ValueError, http.client.HTTPException)):
                self.check()
        finally:
            self.timer.cancel()
            self.timer.join()
        if exc_type is None:
            self.check()


class ResponseWindow:
    def __init__(self, policy):
        if not isinstance(policy, NetworkDeadlines):
            raise ValueError("explicit deadline policy required")
        self.policy = policy
        self.total = time.monotonic() + policy.total

    def phase(self, end, reason):
        if self.total <= end:
            return Watchdog(self.handle, self.total, "TOTAL_TIMEOUT")
        return Watchdog(self.handle, end, reason)

    def headers(self, connection, resources):
        sock = connection.sock
        self.handle = socket.fromfd(sock.fileno(), sock.family, sock.type, sock.proto)
        resources.callback(self.handle.close)
        with self.phase(time.monotonic() + self.policy.header, "HEADER_TIMEOUT"):
            response = connection.getresponse()
            resources.callback(response.close)
        self.body_end = time.monotonic() + self.policy.body
        return response

    def body(self):
        return self.phase(self.body_end, "BODY_TIMEOUT")


def body_guard(window):
    return nullcontext() if window is None else window.body()


class DeadlineReader:
    """Bounded SSE line assembly; retain observed bytes without decoding partial lines."""

    def __init__(self, source, check):
        self.capture = source if isinstance(source, CapturedResponse) else None
        self.response = self.capture.response if self.capture is not None else source
        self.check = check
        self.pending = bytearray()

    def consume(self, size):
        data = bytes(self.pending[:size])
        del self.pending[:size]
        if self.capture is not None and data:
            self.capture.debug.append(data)
            if self.capture.on_read is not None:
                self.capture.on_read()
        return data

    def next_line(self, limit):
        while True:
            self.check()
            end = self.pending.find(b"\n", 0, limit)
            if end >= 0:
                return self.consume(end + 1)
            if len(self.pending) >= limit:
                return self.consume(limit)
            data = self.response.read1(min(8192, limit - len(self.pending)))
            self.pending.extend(data)
            self.check()
            if not data:
                if self.pending:
                    raise ValueError("incomplete SSE line")
                return b""

    def readline(self, limit):
        try:
            return self.next_line(limit)
        except (OSError, ValueError, http.client.HTTPException) as exc:
            if isinstance(exc, http.client.IncompleteRead):
                self.pending.extend(exc.partial)
            if self.pending and self.capture is not None:
                self.capture.debug.append(bytes(self.pending))
            self.pending.clear()
            raise
