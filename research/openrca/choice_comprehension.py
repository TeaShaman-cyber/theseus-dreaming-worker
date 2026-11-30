"""Counterbalanced restricted next-token diagnostic, not free generation."""
import math
from cpu_comprehension import (
    ARMS, MAX_BYTES, MAX_PROMPT, MAX_RECEIPT_BYTES, MODEL, REVISION, MODEL_FILES,
    VERSIONS, ROOT, fixtures, compact_json, sha, file_sha, strict_json,
)
from comprehension_fixtures import cases, oracle

LABELS = ("X", "Y", "Z")
# Manually frozen plausible distractors, not generated from model outputs.
DISTRACTORS = {
    "flat-binding": ((8.5, 1.5), (44, 72), ("api-a", "db"), (19, 1.25)),
    "numeric-decoys": ((4.0, 99.0), (-1.25, 3.0), (1700000037, 1700000011), (3, 5)),
    "fused-sources": ((3, 2), (23, 11), (2.5, 9.5), (1, 2)),
    "fused-order": (("db-a", "api"), ("db-b", "api"), (1, 3), (20, 4)),
    "singleton": ((0, 2), (0.0, 1.5), (-2.0, 1.0), (0.0, -2.0)),
    "empty": ((1, 2), ("api-a", "db"), (0.0, 91.25), (1, 2)),
}
SYSTEM = ("Use only the supplied evidence packet. A packet is either an array of named "
          "card objects or a columnar object with card_columns, source_columns when "
          "present, and metric_columns naming the corresponding row fields in order. "
          "A metric row belongs to its enclosing component. Sources and ranks are "
          "distinct from metric names and scores. Null means absent or not established. "
          "Choose the best answer. Respond with exactly one letter: X, Y, or Z.")


def roster():
    rows = []
    for case, frozen in zip(cases(), fixtures(), strict=True):
        if case["id"] != frozen["id"] or oracle(case) != frozen["gold"]:
            raise ValueError("fixture identity")
        for q, distractors in zip(frozen["questions"], DISTRACTORS[frozen["id"]], strict=True):
            values = [frozen["gold"][q["id"]], *distractors]
            if len(set(values)) != 3:
                raise ValueError("ambiguous candidates")
            for rotation in range(3):
                options = values[rotation:] + values[:rotation]
                option_text = "\n".join(f"{label}: {compact_json(value)}"
                                        for label, value in zip(LABELS, options, strict=True))
                for arm in ARMS if (len(rows)//2) % 2 == 0 else reversed(ARMS):
                    messages = [
                        {"role": "system", "content": SYSTEM},
                        {"role": "user", "content": "Question: " + q["text"] + "\nPacket: "
                         + frozen[arm] + "\nOptions:\n" + option_text},
                    ]
                    wire = compact_json(messages).encode()
                    if len(wire) > MAX_BYTES:
                        raise ValueError("input byte bound")
                    rows.append(dict(id=frozen["id"], question=q["id"], arm=arm,
                                     rotation=rotation, options=options, gold_index=(-rotation) % 3,
                                     messages=messages, request_sha256=sha(wire)))
    if len(rows) != 144 or len({r["request_sha256"] for r in rows}) != 144:
        raise ValueError("unexpected roster")
    return rows


def validate_row(req, row):
    if row.get("kind") != "attempt" or row.get("request_sha256") != req["request_sha256"]:
        raise ValueError("attempt identity")
    n = row.get("prompt_tokens")
    if type(n) is not int or not 1 <= n <= MAX_PROMPT:
        raise ValueError("prompt token bound")
    tokens = row.get("candidate_tokens")
    if (not isinstance(tokens, list) or len(tokens) != 3
            or any(type(x) is not int or x < 0 for x in tokens) or len(set(tokens)) != 3):
        raise ValueError("candidate token identity")
    logits = row.get("logits")
    if (not isinstance(logits, list) or len(logits) != 3
            or any(type(x) not in (int, float) or not -1e6 <= x <= 1e6 for x in logits)):
        raise ValueError("logit bound")
    seconds = row.get("seconds")
    if type(seconds) not in (int, float) or not 0 <= seconds <= 1200:
        raise ValueError("duration")


def select(logits):
    best = max(logits)
    return logits.index(best) if logits.count(best) == 1 else None


def summarize(rows):
    expected = roster()
    if len(rows) > len(expected):
        raise ValueError("too many attempts")
    stats = {arm: dict(attempted=0, correct=0, abstained=0, prompt_tokens=0,
                       all_rotations_correct=0, all_rotations_same_answer=0)
             for arm in ARMS}
    discordance = dict(both_correct=0, compact_only=0, verbose_only=0, both_wrong=0)
    pairs = {}
    groups = {}
    for req, row in zip(expected, rows):
        validate_row(req, row)
        arm = req["arm"]
        chosen = select(row["logits"])
        correct = chosen == req["gold_index"]
        st = stats[arm]
        st["attempted"] += 1
        st["correct"] += correct
        st["abstained"] += chosen is None
        st["prompt_tokens"] += row["prompt_tokens"]
        key = (req["id"], req["question"])
        groups.setdefault((*key, arm), []).append((correct, None if chosen is None else (chosen + req["rotation"]) % 3))
        pairs.setdefault((*key, req["rotation"]), {})[arm] = correct
    for (_, _, arm), outcomes in groups.items():
        if len(outcomes) == 3:
            stats[arm]["all_rotations_correct"] += all(correct for correct, _ in outcomes)
            selected = [v for _, v in outcomes]
            stats[arm]["all_rotations_same_answer"] += None not in selected and len(set(selected)) == 1
    count = 0
    for outcomes in pairs.values():
        if set(outcomes) != set(ARMS):
            continue
        count += 1
        v, c = outcomes["verbose"], outcomes["compact"]
        label = "both_correct" if v and c else "verbose_only" if v else "compact_only" if c else "both_wrong"
        discordance[label] += 1
    return dict(complete=len(rows) == len(expected), pairs=count, arms=stats, discordance=discordance,
                random_expected_per_arm=24, fixed_position_correct_per_arm=24)


def roster_sha():
    return sha(compact_json(roster(), sort_keys=True).encode())


def verify_receipt(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_RECEIPT_BYTES:
        raise ValueError("receipt input bound")
    records = [strict_json(line) for line in raw.decode("utf-8").splitlines()]
    if not records or records[0].get("kind") != "header":
        raise ValueError("missing header")
    h = records[0]
    required = dict(protocol="single-token-choice-v1", model=MODEL, revision=REVISION,
                    files=MODEL_FILES, versions=VERSIONS, device="cpu", dtype="float32",
                    seed=7, threads=4, max_prompt_tokens=MAX_PROMPT, forward_limit=144,
                    fixture_sha256=file_sha(ROOT/"comprehension-fixtures.json"), roster_sha256=roster_sha())
    if compact_json({k:h.get(k) for k in required},sort_keys=True) != compact_json(required,sort_keys=True):
        raise ValueError("header mismatch")
    source = h.get("source_sha")
    if not isinstance(source,str) or len(source)!=40 or any(c not in "0123456789abcdef" for c in source):
        raise ValueError("source sha")
    if any(not isinstance(h.get(k),str) or not h[k].isascii() or not h[k].isdigit()
           for k in ("run_id","run_attempt")):
        raise ValueError("run identity")
    rows = records[1:]
    terminal = rows.pop() if rows and rows[-1].get("kind") == "summary" else None
    result = summarize(rows)
    if terminal is not None and compact_json(terminal["result"],sort_keys=True)!=compact_json(result,sort_keys=True):
        raise ValueError("summary mismatch")
    return dict(status="COMPLETE" if terminal is not None and result["complete"] else "PARTIAL",
                source_sha=source,result=result)
