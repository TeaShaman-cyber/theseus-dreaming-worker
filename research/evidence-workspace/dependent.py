"""Bounded synthetic transitive candidate refresh, not semantic authority."""
from hashlib import sha256
import json

STATES = ("F", "U", "T")
MAX_NODES = 256
MAX_EDGES = 1024


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False).encode()).hexdigest()


def ident(value):
    return type(value) is str and 0 < len(value) <= 256


def validate(s):
    if set(s) != {"scope", "coverage", "sources", "nodes", "edges"}:
        raise ValueError("snapshot shape")
    if not ident(s["scope"]) or s["coverage"] not in ("COMPLETE", "PARTIAL", "STALE"):
        raise ValueError("scope or coverage")
    for name in ("sources", "nodes"):
        if type(s[name]) is not dict or len(s[name]) > MAX_NODES or not all(ident(k) for k in s[name]):
            raise ValueError("roster")
    for value in s["sources"].values():
        if type(value) is not str or len(value) > 4096 or value.split("|", 1)[0] not in STATES:
            raise ValueError("source value")
    for n in s["nodes"].values():
        if type(n) is not dict or set(n) != {"deps", "source", "version"} or not ident(n["version"]):
            raise ValueError("node shape")
        deps = n["deps"]
        if type(deps) is not list or not all(ident(d) for d in deps) or len(set(deps)) != len(deps):
            raise ValueError("dependency identity")
        if n["source"] is not None and not ident(n["source"]):
            raise ValueError("source identity")
        if (n["source"] is None) == (not deps):
            raise ValueError("exactly one leaf source or nonempty conjunction")
    expected = sorted((k, d) for k, n in s["nodes"].items() for d in n["deps"])
    edges = s["edges"]
    if len(expected) > MAX_EDGES or type(edges) is not list or len(edges) > MAX_EDGES:
        raise ValueError("edge bounds")
    if any(type(e) is not list or len(e) != 2 or not all(ident(v) for v in e) for e in edges):
        raise ValueError("edge shape")
    return sorted(map(tuple, edges)) == expected


def candidate_request(s, name, ready):
    n = s["nodes"][name]
    source = None if n["source"] is None else [n["source"], s["sources"][n["source"]]]
    return {"scope": s["scope"], "node": name, "version": n["version"],
            "source": source, "deps": [[d, ready[d]["artifact"], ready[d]["value"]] for d in n["deps"]]}


def value_key(req):
    return digest({**req, "deps": [[d, v] for d, _, v in req["deps"]]})


def make_candidate(req):
    value = req["source"][1].split("|", 1)[0] if req["source"] else min(
        (v for _, _, v in req["deps"]), key=STATES.index)
    data = {"request": digest(req), "value_key": value_key(req), "value": value,
            "source": None if req["source"] is None else [req["source"][0], digest(req["source"][1])],
            "parents": [[d, a] for d, a, _ in req["deps"]]}
    return {**data, "artifact": digest(data)}


def valid_record(old):
    if type(old) is not dict or set(old) != {"request", "value_key", "value", "source", "parents", "artifact"}:
        return False
    return old["value"] in STATES and old["artifact"] == digest(
        {k: v for k, v in old.items() if k != "artifact"})


def refresh(snapshot, previous=None, mode="exact"):
    """Topological evaluation; a cache is never a seed for a dependency cycle."""
    if mode not in ("exact", "value", "full"):
        raise ValueError("mode")
    roster = validate(snapshot)
    pending = dict(snapshot["nodes"])
    if not roster or snapshot["coverage"] != "COMPLETE":
        return {"status": "BLOCKED", "candidates": {}, "unassessed": sorted(pending),
                "computed": 0, "hits": 0}
    ready = {}
    computed = hits = 0
    previous = previous or {}
    # At most MAX_NODES passes, with a progress check on every pass.
    while pending:
        available = [k for k, n in pending.items()
                     if all(d in ready for d in n["deps"])
                     and (n["source"] is None or n["source"] in snapshot["sources"])]
        if not available:
            break
        for name in sorted(available):
            req = candidate_request(snapshot, name, ready)
            old = previous.get(name)
            match = False
            if mode != "full" and valid_record(old):
                match = (old["request"] == digest(req) if mode == "exact"
                         else old["value_key"] == value_key(req))
            if match:
                ready[name] = json.loads(json.dumps(old))
                hits += 1
            else:
                ready[name] = make_candidate(req)
                computed += 1
            del pending[name]
    return {"status": "UNASSESSED" if pending else "COMPLETE", "candidates": ready,
            "unassessed": sorted(pending), "computed": computed, "hits": hits}
