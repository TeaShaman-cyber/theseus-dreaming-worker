"""Offline request, scoring and receipt contract for the separate CPU arm of #155."""
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
MODEL_FILES = {
    "config.json": "18e18afcaccafade98daf13a54092927904649e1dd4eba8299ab717d5d94ff45",
    "generation_config.json": "e558847a8b4402616f1273797b015104dc266fe4b520056fca88823ba8f8ebe6",
    "merges.txt": "599bab54075088774b1733fde865d5bd747cbcc7a547c5bc12610e874e26f5e3",
    "model.safetensors": "fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe",
    "tokenizer.json": "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539",
    "tokenizer_config.json": "5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583",
    "vocab.json": "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910",
}
VERSIONS = {"torch": "2.8.0+cpu", "transformers": "5.9.0", "huggingface-hub": "1.33.0"}
MAX_NEW = 256
MAX_PROMPT = 4096
MAX_BYTES = 12 * 1024
MAX_RECEIPT_BYTES = 1024 * 1024
ARMS = ("verbose", "compact")


def strict_json(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError("duplicate key")
            result[k] = v
        return result

    def finite_float(value):
        n = float(value)
        if not math.isfinite(n):
            raise ValueError("nonfinite number")
        return n

    def invalid(_):
        raise ValueError("invalid number")

    return json.loads(raw, object_pairs_hook=pairs, parse_float=finite_float,
                      parse_constant=invalid)


def compact_json(value, *, sort_keys=False):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                      sort_keys=sort_keys, allow_nan=False)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fixtures():
    return strict_json((ROOT / "comprehension-fixtures.json").read_text())


def requests(cases):
    system = (ROOT / "comprehension-system.txt").read_text()
    rows = []
    for i, case in enumerate(cases):
        for arm in ARMS if i % 2 == 0 else reversed(ARMS):
            messages = [
                {"role": "system", "content": system},
                {"role": "user", "content": "Questions: " + compact_json(case["questions"])
                 + "\nPacket: " + case[arm]},
            ]
            wire = compact_json(messages).encode()
            if len(wire) > MAX_BYTES:
                raise ValueError("input byte limit")
            rows.append(dict(id=case["id"], arm=arm, messages=messages,
                             request_sha256=sha(wire)))
    if len(rows) != 12:
        raise ValueError("unexpected frozen roster")
    return rows


def scalar_equal(a, b):
    if type(a) in (float, int) and type(b) in (float, int):
        return a == b
    return type(a) is type(b) and a == b


def score(case, raw):
    gold = case["gold"]
    try:
        answer = strict_json(raw)
        if not isinstance(answer, dict) or set(answer) != set(gold):
            raise ValueError("answer keys")
        if not all(v is None or type(v) in (str, bool, int, float) for v in answer.values()):
            raise ValueError("non-scalar answer")
    except (ValueError, TypeError, RecursionError):
        return dict(status="REJECTED", correct=0, total=len(gold), exact=False,
                    items=dict.fromkeys(gold, False))
    items = {k: scalar_equal(answer[k], v) for k, v in gold.items()}
    correct = sum(items.values())
    return dict(status="VALID", correct=correct, total=len(gold),
                exact=correct == len(gold), items=items)


def validate_row(req, row):
    for k in ("id", "arm", "request_sha256"):
        if row.get(k) != req[k]:
            raise ValueError("request identity")
    for k, limit in (("prompt_tokens", MAX_PROMPT), ("completion_tokens", MAX_NEW)):
        if type(row.get(k)) is not int or not 1 <= row[k] <= limit:
            raise ValueError("token bound")
    if row.get("finish") not in ("stop", "length"):
        raise ValueError("finish reason")
    if row["finish"] == "length" and row["completion_tokens"] != MAX_NEW:
        raise ValueError("inconsistent length")
    if not isinstance(row.get("raw"), str):
        raise ValueError("missing output")
    t = row.get("seconds")
    if type(t) not in (int, float) or not 0 <= t <= 1200:
        raise ValueError("duration")


def summarize(cases, rows):
    expected = requests(cases)
    if len(rows) > len(expected):
        raise ValueError("too many attempts")
    stats = {arm: dict(attempted=0, valid=0, rejected=0, length=0, correct=0,
                       total=0, exact=0, prompt_tokens=0, completion_tokens=0)
             for arm in ARMS}
    by_id = {c["id"]: c for c in cases}
    paired = {}
    for req, row in zip(expected, rows):
        validate_row(req, row)
        arm = row["arm"]
        grade = score(by_id[row["id"]], row["raw"] if row["finish"] == "stop" else None)
        st = stats[arm]
        st["attempted"] += 1
        st["valid"] += grade["status"] == "VALID"
        st["rejected"] += grade["status"] == "REJECTED"
        st["length"] += row["finish"] == "length"
        for k in ("correct", "total", "exact"):
            st[k] += grade[k]
        for k in ("prompt_tokens", "completion_tokens"):
            st[k] += row[k]
        paired.setdefault(row["id"], {})[arm] = grade
    discordance = dict(compact_only=0, verbose_only=0, both_correct=0, both_wrong=0)
    pairs = 0
    for grades in paired.values():
        if set(grades) != set(ARMS):
            continue
        pairs += 1
        for k, v in grades["verbose"]["items"].items():
            c = grades["compact"]["items"][k]
            label = "both_correct" if c and v else "compact_only" if c else "verbose_only" if v else "both_wrong"
            discordance[label] += 1
    return dict(complete=len(rows) == len(expected), pairs=pairs, arms=stats,
                discordance=discordance)


def verify_receipt(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_RECEIPT_BYTES:
        raise ValueError("receipt input bound")
    records = [strict_json(line) for line in raw.decode("utf-8").splitlines()]
    if not records or records[0].get("kind") != "header":
        raise ValueError("missing header")
    header = records[0]
    if (header["model"], header["revision"], header["files"]) != (MODEL, REVISION, MODEL_FILES):
        raise ValueError("model custody")
    if header["fixture_sha256"] != file_sha(ROOT / "comprehension-fixtures.json"):
        raise ValueError("fixture custody")
    if header["system_sha256"] != file_sha(ROOT / "comprehension-system.txt"):
        raise ValueError("system custody")
    if header["max_new_tokens"] != MAX_NEW or header["max_prompt_tokens"] != MAX_PROMPT:
        raise ValueError("budget custody")
    source = header["source_sha"]
    if not isinstance(source, str) or len(source) != 40 or any(c not in "0123456789abcdef" for c in source):
        raise ValueError("source sha")
    runtime = dict(device="cpu", dtype="float32", seed=7, threads=4, versions=VERSIONS)
    if compact_json({k: header.get(k) for k in runtime}, sort_keys=True) != compact_json(runtime, sort_keys=True):
        raise ValueError("runtime custody")
    if any(not isinstance(header.get(k), str) or not header[k].isascii() or not header[k].isdigit()
           for k in ("run_id", "run_attempt")):
        raise ValueError("run identity")
    rows = records[1:]
    terminal = rows.pop() if rows and rows[-1].get("kind") == "summary" else None
    if any(row.get("kind") != "attempt" for row in rows):
        raise ValueError("invalid record kind")
    result = summarize(fixtures(), rows)
    if terminal is not None and compact_json(terminal["result"], sort_keys=True) != compact_json(result, sort_keys=True):
        raise ValueError("summary mismatch")
    if terminal is None or not result["complete"]:
        return dict(status="PARTIAL", source_sha=header["source_sha"], result=result)
    return dict(status="COMPLETE", source_sha=header["source_sha"], result=result)
