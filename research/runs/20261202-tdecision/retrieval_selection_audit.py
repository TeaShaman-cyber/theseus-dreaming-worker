"""Reproduce the historical retrieval/selection separation from SS #392."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

RETRIEVAL_SHA = "4cb0022b929d35ec13ae0dd6c86d66c7e7fe850270332b2205ee78d257739f77"
SUMMARY_SHA = "8415eb769f3b7e5cb68f3cfae3a8f42af3e010e789f1cdb0786437d025b9736f"
ARMS = ("recall", "hybrid", "hybrid_cross")


def load(raw, expected):
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("archive identity")
    return json.loads(raw)


def audit(retrieval, summary):
    result = {}
    for arm in ARMS:
        complete, incomplete, options = Counter(), Counter(), Counter()
        for row in retrieval["results"]:
            q = row["query"]
            if q == "exact":
                continue
            gold = set(row["gold"])
            ids = row["orders"][arm][:5]
            if len(set(ids)) != len(ids):
                raise ValueError("duplicate candidate")
            present = bool(gold) and gold <= set(ids)
            outcome = summary["per_case"][q][arm]
            (complete if present else incomplete)[outcome] += 1
            options[len(ids)*(len(ids)-1)//2+1] += 1
        old = summary["arms"][arm]
        if (sum(complete.values()) != old["available"]
                or sum(complete.values())+sum(incomplete.values()) != old["calls"]
                or any(complete[k]+incomplete[k] != old[k] for k in (
                    "grounded","invalid","wrong_selection","deferred_incomplete","missed_available"))
                or incomplete["grounded"]):
            raise ValueError("historical metric parity")
        result[arm] = dict(complete=dict(complete), incomplete=dict(incomplete),
                           oracle_ceiling=sum(complete.values()),
                           option_counts={str(k):v for k,v in sorted(options.items())},
                           decision_calls=old["calls"]-options[1])
    return result


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("retrieval_selection_audit.py does not accept arguments")
    archive = Path(__file__).resolve().parent
    print(json.dumps(audit(
        load((archive/"ss-retrieval.json").read_bytes(), RETRIEVAL_SHA),
        load((archive/"ss-agent-summary.json").read_bytes(), SUMMARY_SHA)),
        sort_keys=True, indent=2))
