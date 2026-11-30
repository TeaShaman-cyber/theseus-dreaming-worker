"""Finite conditional certificates over the exact frozen #97 authored policies."""
import hashlib
import itertools
import json
from collections import Counter

from certificates import Policy, STATES, analytical
from graph_policy_probe import ROOT, load_snapshots

SOURCE_PINS = {
    "paired-cases.json": "8c375a3ebfd2f7cf94560cf864c9e3f76c5c9ace7472be3a3012841b21ae39a0",
    "reuse-cases.json": "fc6ed93751c1584648109c471797f611dbf91c7e093b326f0b266cab52a07dfc",
    "new-cases.json": "1caf99dbd40a7409a41731dc61edcc9bd812e14c6d861ec01d1e1441dcb417c1",
}


def source_texts():
    data = {}
    for name,digest in SOURCE_PINS.items():
        raw = (ROOT/name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("source fixture identity")
        data[name] = json.loads(raw)
    result = {c["id"]:c["sources"] for name in ("paired-cases.json","new-cases.json")
              for c in data[name]["cases"]}
    for name, sources in data["reuse-cases.json"].items():
        result[name+"-changed"] = result[name] | sources
    return result


def detail(policy, snap, sources):
    states = {p["id"]:p["state"] for p in snap["premises"]}
    refs = {p["id"]:set(p["refs"]) for p in snap["premises"]}
    certs = policy.certificates(states)
    if policy.possible(states) != frozenset({snap["decision"]}):
        raise ValueError("archived decision mismatch")
    if certs != analytical(policy.terms,states):
        raise ValueError("analytical certificate mismatch")
    all_refs = sorted(set().union(*refs.values()))
    cert_refs = [sorted(set().union(*(refs[a] for a in cert))) for cert in certs]
    sensitivity = {}
    for atom,state in states.items():
        sensitivity[atom] = {s: next(iter(policy.possible(states | {atom:s})))
                             for s in STATES if s != state}
    changed = {a: sorted(s for s, d in vals.items() if d != snap["decision"])
               for a,vals in sensitivity.items()}
    hashes = {ref:hashlib.sha256(sources[ref].encode()).hexdigest() for ref in all_refs}
    identity = hashlib.sha256(json.dumps(
        {"terms":policy.terms,"source":sources["E1"]},
        ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return {
        "decision":snap["decision"], "states":states,
        "policy_identity":identity, "premise_refs":{a:sorted(r) for a,r in refs.items()},
        "certificates":[list(c) for c in certs],
        "certificate_refs":cert_refs,
        "all_refs":all_refs,
        "minimum_premises":len(certs[0]),
        "minimum_cardinality_certificates":[list(c) for c in certs if len(c)==len(certs[0])],
        "smallest_reference_count":min(map(len,cert_refs)),
        "reference_hashes":hashes,
        "single_atom_changes":{a:s for a,s in changed.items() if s},
    }


def reuse(old, new):
    # Equal state and exact bound evidence reference/hash required, not just
    # equal final verdict. No authority claim about these authored fixtures.
    same = {a for a,s in old["states"].items() if s == new["states"][a]}
    valid = []
    if old["policy_identity"] == new["policy_identity"]:
        for cert, refs in zip(old["certificates"],old["certificate_refs"],strict=True):
            same_binding = all(old["premise_refs"][a] == new["premise_refs"].get(a) for a in cert)
            same_bytes = all(old["reference_hashes"][r] == new["reference_hashes"].get(r) for r in refs)
            if set(cert) <= same and same_binding and same_bytes:
                if any(cert == candidate and refs == candidate_refs for candidate,candidate_refs in
                       zip(new["certificates"],new["certificate_refs"],strict=True)):
                    valid.append(cert)
    return {"same_decision":old["decision"]==new["decision"],
            "unchanged_certificates":valid,
            "changed_states":sorted(set(old["states"])-same),
            "changed_refs":sorted(r for r,h in old["reference_hashes"].items()
                                  if new["reference_hashes"].get(r)!=h)}


def report():
    snaps, sources = load_snapshots(), source_texts()
    details, totals = {}, Counter()
    histogram = Counter()
    for name, snap in snaps.items():
        if name.endswith("-changed"):
            continue
        with Policy(snap["supportSets"]) as policy:
            totals["partial_valuations"] += 4**len(policy.atoms)
            for vals in itertools.product(STATES,repeat=len(policy.atoms)):
                states = dict(zip(policy.atoms,vals,strict=True))
                certs = policy.certificates(states)
                if certs != analytical(policy.terms,states):
                    raise ValueError("analytical certificate mismatch")
                totals["full_valuations"] += 1
                totals["minimal_certificates"] += len(certs)
                totals["multiple_minimal_valuations"] += len(certs)>1
                totals["unequal_minimal_size_valuations"] += len({len(c) for c in certs})>1
                histogram[str(len(certs[0]))] += 1
            details[name] = detail(policy,snap,sources[name])
            changed = name+"-changed"
            if changed in snaps:
                details[changed] = detail(policy,snaps[changed],sources[changed])
    return {"kind":"DETERMINISTIC_CERTIFICATE_CONTROL", **totals,
            "snapshots":len(details), "minimum_size_histogram":dict(histogram),
            "full_reference_count":sum(len(d["all_refs"]) for d in details.values()),
            "smallest_reference_count":sum(d["smallest_reference_count"] for d in details.values()),
            "snapshot_details":details,
            "reuse":{n:reuse(details[n],details[n+"-changed"]) for n in ("ash","birch")}}


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True))
