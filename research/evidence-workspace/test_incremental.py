"""Independent full rebuild and adversarial incremental controls."""
import copy
import hashlib
import itertools
import random
import unittest

from incremental import Refresh, MAX_POLICIES
def verdict(states, terms):
    # Independent three-valued DNF evaluation via the ordered truth lattice.
    rank={"F":0,"U":1,"T":2}
    value=max(min(rank[states[a]] for a in term) for term in terms)
    return ("DENIED","DEFER","ALLOW")[value]


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def premise(state, ref, content=None):
    return {"state":state,"refs":{ref:digest(ref if content is None else content)}}


def policy(terms, bindings, label="rule"):
    return {"terms":terms,"bindings":bindings,"source_sha":digest(label)}


def sample():
    return {"coverage":"COMPLETE","premises":{
        "a":premise("T","r1"),"b":premise("T","r2"),"c":premise("F","r3"),
        "z":premise("U","r4")
    },"policies":{
        "p":policy([["A","B"],["C"]],{"A":"a","B":"b","C":"c"}),
        "q":policy([["A"]],{"A":"b"}),
        "r":policy([["A"]],{"A":"z"})
    }}


def oracle(snapshot):
    """No incremental dependencies or analytical certificate implementation."""
    out={}
    for ident,p in sorted(snapshot["policies"].items()):
        atoms=sorted(p["bindings"])
        bound={a:copy.deepcopy(snapshot["premises"].get(p["bindings"][a])) for a in atoms}
        available=snapshot["coverage"]=="COMPLETE" and all(v is not None for v in bound.values())
        r={"policy":copy.deepcopy(p),"coverage":snapshot["coverage"],"bound":bound,
           "decision":None,"certificates":[]}
        if available:
            known={a:v["state"] for a,v in bound.items()}
            r["decision"]=verdict(known,p["terms"])
            for n in range(len(atoms)+1):
                for sub in itertools.combinations(atoms,n):
                    if any(set(c)<=set(sub) for c in r["certificates"]):
                        continue
                    missing=[a for a in atoms if a not in sub]
                    results={verdict({a:known[a] for a in sub}|dict(zip(missing,v,strict=True)),p["terms"])
                             for v in itertools.product("TFU",repeat=len(missing))}
                    if len(results)==1:
                        r["certificates"].append(list(sub))
        out[ident]=r
    return out


class IncrementalTest(unittest.TestCase):
    def setUp(self):
        self.refresh=Refresh()

    def compare(self,snapshot,expected):
        result=self.refresh.apply(snapshot)
        self.assertEqual(result["results"],oracle(snapshot))
        self.assertEqual(result["evaluated"],expected)
        return result

    def test_exact_diff_and_unrelated_evidence(self):
        s=sample()
        self.compare(s,["p","q","r"])
        self.compare(s,[])
        s["premises"]["b"]=premise("T","r2","changed same state")
        self.compare(s,["p","q"])
        s["premises"]["unused"]=premise("T","new")
        self.compare(s,[])
        s["premises"]["c"]=premise("T","r3","now established")
        self.compare(s,["p"])
        self.assertEqual(self.refresh.apply(s)["results"]["p"]["certificates"],[["C"],["A","B"]])

    def test_removal_missing_and_restoration(self):
        s=sample()
        self.compare(s,["p","q","r"])
        del s["premises"]["b"]
        r=self.compare(s,["p","q"])
        self.assertIsNone(r["results"]["p"]["decision"])
        s["premises"]["b"]=premise("U","r2")
        self.assertEqual(self.compare(s,["p","q"])["results"]["p"]["decision"],"DEFER")

    def test_policy_change_dependencies_and_removal(self):
        s=sample()
        self.compare(s,["p","q","r"])
        s["policies"]["p"]=policy([["A"]],{"A":"z"},"new policy")
        del s["policies"]["q"]
        r=self.compare(s,["p"])
        self.assertEqual(r["removed"],["q"])
        s["premises"]["b"]=premise("F","r2")
        self.compare(s,[])
        s["premises"]["z"]=premise("T","r4")
        self.compare(s,["p","r"])

    def test_incomplete_coverage_never_carries_a_verdict(self):
        s=sample()
        self.compare(s,["p","q","r"])
        s["coverage"]="PARTIAL"
        r=self.compare(s,["p","q","r"])
        self.assertTrue(all(v["decision"] is None for v in r["results"].values()))
        self.compare(s,[])
        s["coverage"]="STALE"
        self.compare(s,["p","q","r"])
        s["coverage"]="COMPLETE"
        self.compare(s,["p","q","r"])

    def test_invalid_input_and_aliasing_cannot_corrupt_previous_state(self):
        s=sample()
        r=self.compare(s,["p","q","r"])
        r["results"]["p"]["bound"]["A"]["state"]="F"
        self.compare(s,[])
        bad=copy.deepcopy(s)
        bad["premises"]["a"]["refs"]["r1"]="not-a-digest"
        with self.assertRaises(ValueError):
            self.refresh.apply(bad)
        self.compare(s,[])
        s["premises"]["a"]["state"]="F"
        self.compare(s,["p"])

    def test_bounds_and_wrong_scope(self):
        s=sample()
        s["policies"]["p"]["bindings"]["A"]="other/a"
        r=self.compare(s,["p","q","r"])
        self.assertIsNone(r["results"]["p"]["decision"])
        bad=sample()
        bad["policies"]={str(i):bad["policies"]["p"] for i in range(MAX_POLICIES+1)}
        with self.assertRaises(ValueError):
            self.refresh.apply(bad)

    def test_seeded_mutations_match_full_rebuild(self):
        rng=random.Random(97)
        s=sample()
        for i in range(12):
            s["policies"][f"generated/{i}"]=policy(
                [["A","B"],["C"]],
                dict(zip("ABC",rng.sample(list(s["premises"]),3),strict=True)),
                f"rule/{i}")
        self.assertEqual(self.refresh.apply(s)["results"],oracle(s))
        for i in range(48):
            previous=copy.deepcopy(s)
            pid=rng.choice(("a","b","c","z","unrelated"))
            event=i%6
            if event==0:
                s["premises"][pid]=premise(rng.choice("TFU"),f"ref/{pid}",str(i))
            elif event==1:
                s["premises"].pop(pid,None)
            elif event==2:
                s["coverage"]=rng.choice(("COMPLETE","PARTIAL","STALE"))
            elif event==3:
                name=f"generated/{rng.randrange(12)}"
                s["policies"][name]=policy([["A"],["B","C"]],
                    dict(zip("ABC",rng.sample(["a","b","c","z"],3),strict=True)),str(i))
            elif event==4:
                s["policies"].pop(f"generated/{rng.randrange(12)}",None)
            else:
                s["coverage"]="COMPLETE"
            changed={k for k in previous["premises"].keys()|s["premises"].keys()
                     if previous["premises"].get(k)!=s["premises"].get(k)}
            affected=sorted(k for k,p in s["policies"].items()
                            if previous["coverage"]!=s["coverage"]
                            or previous["policies"].get(k)!=p
                            or changed.intersection(p["bindings"].values()))
            with self.subTest(step=i):
                self.compare(s,affected)

    def test_thin_dependency_route_matches_sql(self):
        from incremental import Refresh
        from incremental_probe import transitions
        sql, memory = Refresh("sql"), Refresh("memory")
        for name,s in transitions():
            with self.subTest(event=name):
                self.assertEqual(sql.apply(s),memory.apply(s))
        with self.assertRaises(ValueError):
            Refresh("unknown")
