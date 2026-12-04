"""Offline receipt consistency; fresh byte verification requires readback.py."""
import json
from pathlib import Path
import readback as r

HERE = Path(__file__).resolve().parent


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_witnesses(observation, witnesses):
    require(r.n.valid(observation), "invalid observation")
    require(len(witnesses) == len(observation["members"]) + 1, "witness roster")
    expected = {"SHA256SUMS": observation["manifest_sha256"], **observation["members"]}
    require({w["name"]: w["sha256"] for w in witnesses} == expected, "witness identities")
    for w in witnesses:
        require(set(w) == {"name", "blob", "bytes", "sha256"}, "witness shape")
        require(r.n.HEX40.fullmatch(w["blob"]) and type(w["bytes"]) is int
                and 0 <= w["bytes"] <= 1_000_000, "witness bounds")


def verify(data):
    require(data["status"] == "COMPLETE" and data["external_model_calls"] == 0, "execution state")
    require(len(data["cases"]) == len(r.CASES), "case roster")
    rows = []
    for c, (case, number, head, merge, members, shape) in zip(data["cases"], r.CASES, strict=True):
        p = c["packet"]
        a, b = p["content"]["prior"], p["content"]["incoming"]
        scope = dict(repository=r.REPO, directory=f"experiments/historical/tid-recovery/{case}",
                     case=case, role="experiment-result", schema=f"{case}-top-level-v1",
                     members=members, shape=shape)
        require(c["case"] == case and a["scope"] == b["scope"] == scope, "scope")
        require(a["revision"] == head and b["revision"] == merge, "revision")
        event = dict(repository=r.REPO, number=number, head=head, merge=merge, merged=True)
        require(p == r.n.prepare(a,b,event), "packet replay")
        verify_witnesses(a,c["prior_blobs"])
        verify_witnesses(b,c["incoming_blobs"])
        require(c["prior_blobs"] == c["incoming_blobs"], "blob parity")
        require(p["content"]["decision"] == "SAME_BOUND_CONTENT"
                and p["lifecycle"]["decision"] == "REVIEW", "scope decisions")
        rows.append(dict(case=case, content=p["content"]["decision"],
                         lifecycle=p["lifecycle"]["decision"], members=len(members),
                         manifest_sha256=a["manifest_sha256"]))
    return dict(status="COMPLETE", scope="explicit manifest-bound content only",
                external_model_calls=0, rows=rows)


if __name__ == "__main__":
    print(json.dumps(verify(json.loads((HERE/"observations.json").read_bytes())),sort_keys=True,indent=2))
