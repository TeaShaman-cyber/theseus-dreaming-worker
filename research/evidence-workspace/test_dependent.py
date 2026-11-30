import copy
import unittest

from dependent import refresh


def node(deps=(), source=None):
    return {"deps":list(deps),"source":source,"version":"v1"}


def sample():
    return {"scope":"r1","coverage":"COMPLETE",
            "sources":{"a":"T","b":"F","c":"U"},
            "nodes":{"a":node(source="a"),"b":node(source="b"),"c":node(source="c"),
                     "x":node(("a","b")),"y":node(("x","c")),"z":node(("c",))},
            "edges":[["x","a"],["x","b"],["y","x"],["y","c"],["z","c"]]}


class DependencyRefresh(unittest.TestCase):
    def test_exact_reuse_and_transitive_identity(self):
        s=sample()
        first=refresh(s)
        self.assertEqual(first["computed"],6)
        self.assertEqual(refresh(s,first["candidates"])["computed"],0)
        changed=copy.deepcopy(s)
        changed["nodes"]["a"]["version"]="v2"
        result=refresh(changed,first["candidates"])
        self.assertEqual(result["computed"],3)
        self.assertEqual(result["candidates"],refresh(changed)["candidates"])
        self.assertEqual(result["candidates"]["y"]["value"],"F")
        self.assertNotEqual(result["candidates"]["y"]["artifact"],first["candidates"]["y"]["artifact"])
        self.assertEqual(result["candidates"]["z"],first["candidates"]["z"])

    def test_value_only_negative_control(self):
        s=sample()
        first=refresh(s)
        s["nodes"]["a"]["version"]="v2"
        stale=refresh(s,first["candidates"],mode="value")
        self.assertEqual(stale["computed"],1)
        self.assertNotEqual(stale["candidates"],refresh(s)["candidates"])

    def test_cycles_and_consumers_are_unassessed(self):
        s=sample()
        first=refresh(s)
        s["nodes"]["x"]["deps"].append("y")
        s["edges"].append(["x","y"])
        result=refresh(s,first["candidates"])
        self.assertEqual(result["unassessed"],["x","y"])
        self.assertEqual(result["candidates"]["c"]["value"],"U")
        self.assertIn("z",result["candidates"])

    def test_missing_and_incomplete(self):
        s=sample()
        del s["sources"]["a"]
        result=refresh(s)
        self.assertEqual(result["unassessed"],["a","x","y"])
        for field in ("coverage","edges"):
            changed=sample()
            changed[field]="PARTIAL" if field=="coverage" else []
            self.assertEqual(refresh(changed)["status"],"BLOCKED")

    def test_graph_roster_and_scope(self):
        s=sample()
        old=refresh(s)
        s["scope"]="r2"
        self.assertEqual(refresh(s,old["candidates"])["computed"],6)
        s=sample()
        s["edges"][0]=["x","c"]
        self.assertEqual(refresh(s)["status"],"BLOCKED")


if __name__=="__main__":
    unittest.main()


def independent(snapshot):
    """Recursive full reconstruction; no cache, topological scheduler or imported hash helpers."""
    import hashlib
    import json
    from collections import Counter

    def hash_value(v):
        return hashlib.sha256(json.dumps(v, ensure_ascii=False, sort_keys=True,
                                         separators=(",", ":")).encode("utf-8")).hexdigest()

    declared = Counter((k, d) for k, n in snapshot["nodes"].items() for d in n["deps"])
    observed = Counter(tuple(e) for e in snapshot["edges"])
    if snapshot["coverage"] != "COMPLETE" or declared != observed:
        return {}, sorted(snapshot["nodes"])
    resolved = {}

    def visit(name, active):
        if name in active or name not in snapshot["nodes"]:
            return None
        if name in resolved:
            return resolved[name]
        n = snapshot["nodes"][name]
        parent_records = []
        for parent in n["deps"]:
            r = visit(parent, active | {name})
            if r is None:
                return None
            parent_records.append([parent, r["artifact"], r["value"]])
        source = None
        if n["source"] is not None:
            if n["source"] not in snapshot["sources"]:
                return None
            source = [n["source"], snapshot["sources"][n["source"]]]
            value = source[1].partition("|")[0]
        else:
            values = [r[2] for r in parent_records]
            value = "F" if "F" in values else "U" if "U" in values else "T"
        request = dict(scope=snapshot["scope"], node=name, version=n["version"],
                       source=source, deps=parent_records)
        by_value = dict(request, deps=[[r[0], r[2]] for r in parent_records])
        candidate = dict(request=hash_value(request), value_key=hash_value(by_value),
                         value=value, source=[source[0], hash_value(source[1])] if source else None,
                         parents=[r[:2] for r in parent_records])
        candidate["artifact"] = hash_value(candidate)
        resolved[name] = candidate
        return candidate

    for name in sorted(snapshot["nodes"]):
        visit(name, set())
    return resolved, sorted(set(snapshot["nodes"]) - resolved.keys())


class IndependentParity(unittest.TestCase):
    def test_downstream_of_cycle_is_unassessed_until_recovered(self):
        s = sample()
        s["nodes"]["w"] = node(("y",))
        s["edges"].append(["w", "y"])
        first = refresh(s)
        s["nodes"]["x"]["deps"].append("y")
        s["edges"].append(["x", "y"])
        r = refresh(s, first["candidates"])
        self.assertEqual(r["unassessed"], ["w", "x", "y"])
        self.assertEqual((r["candidates"], r["unassessed"]), independent(s))
        s["nodes"]["x"]["deps"].remove("y")
        s["edges"].remove(["x", "y"])
        recovered = refresh(s, r["candidates"])
        self.assertEqual(recovered["computed"], 3)
        self.assertEqual((recovered["candidates"], recovered["unassessed"]), independent(s))

    def test_seeded_graph_edits(self):
        import random
        rng = random.Random(97)
        s = sample()
        previous = {}
        for step in range(64):
            choice = step % 8
            if choice == 0:
                s["sources"]["a"] = rng.choice(("T", "F", "U")) + "|edition " + str(step)
            elif choice == 1:
                s["nodes"]["x"]["deps"] = rng.sample(["a", "b", "c", "y", "missing"], 2)
            elif choice == 2:
                s["nodes"]["c"]["version"] = str(step)
            elif choice == 3:
                s["sources"].pop("b", None)
            elif choice == 4:
                s["sources"]["b"] = rng.choice(("T", "F", "U"))
            elif choice == 5:
                s["coverage"] = rng.choice(("PARTIAL", "STALE", "COMPLETE"))
            elif choice == 6:
                s["coverage"] = "COMPLETE"
            else:
                s["scope"] = "r" + str(step)
            s["edges"] = [[k, d] for k, n in s["nodes"].items() for d in n["deps"]]
            r = refresh(s, previous)
            self.assertEqual((r["candidates"], r["unassessed"]), independent(s), step)
            previous = r["candidates"]

    def test_duplicate_edges_and_corrupted_record(self):
        s = sample()
        old = refresh(s)["candidates"]
        old["a"]["value"] = "F"
        r = refresh(s, old)
        self.assertEqual(r["computed"], 1)
        self.assertEqual((r["candidates"], r["unassessed"]), independent(s))
        s["edges"].append(s["edges"][0])
        self.assertEqual(refresh(s)["status"], "BLOCKED")
