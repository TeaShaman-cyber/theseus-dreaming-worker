"""Project a bounded OpenAI-compatible SSE response to metadata, not content."""
import json
import math
import time

MAX_BODY = 65536
MAX_STREAM = 2 * 1024 * 1024


FINISH_REASONS = {"stop", "tool_calls", "length", "content_filter"}


def count_usage(value):
    return {k: v for k, v in value.items()
            if k in {"prompt_tokens", "completion_tokens", "total_tokens"}
            and type(v) is int and v >= 0}


class StreamEvidence:
    def __init__(self, row):
        self.row = row
        self.done = False
        self.proposed = {}
        row.update(stream_done=False, output_chars=0, reasoning_chars=0)

    def observe(self, event):
        for choice in event.get("choices", []):
            self.observe_choice(choice)
        usage = event.get("usage")
        if isinstance(usage, dict):
            self.row["usage"] = count_usage(usage)
            self.record_extra_usage(usage)
            details = usage.get("completion_tokens_details") or {}
            reasoning = details.get("reasoning_tokens") if isinstance(details, dict) else None
            if type(reasoning) is int and reasoning >= 0:
                self.row["reasoning_tokens"] = reasoning

    def record_extra_usage(self, usage):
        for key in ("estimated_cost", "cost"):
            value = usage.get(key)
            if type(value) in (float, int) and 0 <= value < 1e6 and math.isfinite(value):
                self.row[key] = value
        details = usage.get("prompt_tokens_details")
        cached = details.get("cached_tokens") if isinstance(details, dict) else None
        if type(cached) is int and cached >= 0:
            self.row["cached_tokens"] = cached

    def observe_choice(self, choice):
        delta = choice.get("delta") or {}
        reasoning = delta.get("reasoning_content") or delta.get("reasoning")
        if isinstance(reasoning, str) and reasoning:
            self.row["reasoning_present"] = True
            self.row["reasoning_chars"] += len(reasoning)
        content = delta.get("content")
        if isinstance(content, str):
            self.row["output_chars"] += len(content)
        finish = choice.get("finish_reason")
        if finish:
            self.row["finish"] = finish if finish in FINISH_REASONS else "unknown"
        calls = delta.get("tool_calls", [])
        if calls is None:
            self.row["nullable_tool_calls"] = self.row.get("nullable_tool_calls", 0) + 1
            return
        if not isinstance(calls, list):
            raise ValueError("tool_calls must be an array or null")
        for call in calls:
            key = (choice.get("index", 0), call["index"])
            item = self.proposed.setdefault(key, ["", ""])
            item[0] += call.get("id") or ""
            item[1] += (call.get("function") or {}).get("name") or ""

    def outcome(self):
        if self.row.get("transport_error_class") == "TimeoutError":
            return "timeout"
        if self.row.get("transport_error"):
            return "transport_error"
        if self.row.get("http") not in (None, 200):
            return "http_error"
        if not self.done:
            return "incomplete_stream"
        if self.row.get("finish") == "length":
            return "budget_exhausted"
        return self.row.get("finish") or "unknown"

    def finish(self, start, end):
        self.row["stream_done"] = self.done
        self.row["outcome"] = self.outcome()
        return {**self.row, "start": start, "end": end,
                "proposed": [tuple(v) for v in self.proposed.values()]}

def read_sse(response, evidence, *, forbidden=b"", deadline=None, max_stream=None, max_line=MAX_BODY):
    """Bounded line-level SSE decoder; never forward a provider error as success."""
    limit = MAX_STREAM if max_stream is None else max_stream
    total = 0
    while line := response.readline(max_line + 1):
        total += len(line)
        if deadline is not None and time.monotonic() > deadline:
            raise TimeoutError("stream deadline")
        if len(line) > max_line or total > limit or (forbidden and forbidden in line):
            raise ValueError("unsafe or excessive provider response")
        event = decode_sse_line(line, evidence)
        yield line, event
        if evidence.done:
            break


def decode_sse_line(line, evidence):
    if line.strip() == b"data: [DONE]":
        if not line.endswith(b"\n"):
            raise ValueError("incomplete terminal line")
        evidence.done = True
        return None
    if not line.startswith(b"data: "):
        return None
    event = json.loads(line[6:])
    if not isinstance(event, dict) or event.get("error"):
        raise ValueError("provider stream error")
    evidence.observe(event)
    return event
