import itertools
import unittest

from certificates import Policy, analytical, STATES, MAX_ATOMS
from graph_policy_probe import load_snapshots, verdict


def subsets(atoms):
    return [frozenset(s) for k in range(len(atoms)+1)
            for s in itertools.combinations(atoms,k)]


def independent_possible(policy, known):
    atoms = sorted({a for term in policy for a in term})
    missing = [a for a in atoms if a not in known]
    return frozenset(verdict(known | dict(zip(missing,v,strict=True)),policy)
                     for v in itertools.product(STATES,repeat=len(missing)))


class Certificates(unittest.TestCase):
    def test_minimum_is_not_all_minimal(self):
        with Policy([["A"],["B","C"]]) as p:
            state = dict(A="T",B="T",C="T")
            self.assertEqual(p.certificates(state),[("A",),("B","C")])
            self.assertEqual(analytical(p.terms,state),p.certificates(state))
            self.assertEqual(p.possible({"A":"T"}),frozenset({"ALLOW"}))

    def test_unknown_is_not_unassessed(self):
        with Policy([["A","B"]]) as p:
            self.assertEqual(p.possible({"A":"U"}),frozenset({"DEFER","DENIED"}))
            self.assertEqual(p.possible({"A":"U","B":"T"}),frozenset({"DEFER"}))
            self.assertEqual(p.certificates({"A":"U","B":"T"}),[("A","B")])
            self.assertEqual(p.certificates({"A":"F","B":"U"}),[("A",)])

    def test_multiple_independent_denial_certificates(self):
        with Policy([["A","B"],["A","C"]]) as p:
            state=dict(A="F",B="F",C="F")
            self.assertEqual(p.certificates(state),[("A",),("B","C")])
            self.assertEqual(analytical(p.terms,state),p.certificates(state))

    def test_all_archived_policies_and_partial_completions(self):
        snaps=load_snapshots()
        total, partial=0,0
        for name,snap in snaps.items():
            if name.endswith("-changed"):
                continue
            terms=snap["supportSets"]
            with Policy(terms) as p:
                for v in itertools.product((*STATES,"-"),repeat=len(p.atoms)):
                    known={a:s for a,s in zip(p.atoms,v,strict=True) if s!="-"}
                    self.assertEqual(p.possible(known),independent_possible(terms,known))
                    partial+=1
                for v in itertools.product(STATES,repeat=len(p.atoms)):
                    state=dict(zip(p.atoms,v,strict=True))
                    expected=[]
                    for s in subsets(p.atoms):
                        known={a:state[a] for a in s}
                        if len(independent_possible(terms,known))==1 and not any(set(x)<=s for x in expected):
                            expected.append(tuple(sorted(s)))
                    self.assertEqual(p.certificates(state),expected)
                    self.assertEqual(analytical(p.terms,state),expected)
                    total+=1
        self.assertEqual((total,partial),(270,832))

    def test_input_bounds(self):
        for terms in ([],[[]],[["A","A"]],[["?"]],[list("ABCDEFG")]):
            with self.subTest(terms=terms),self.assertRaises(ValueError):
                Policy(terms)
        with Policy([["A"]]) as p:
            for known in ({"B":"T"},{"A":"?"},{"A":True}):
                with self.assertRaises(ValueError):p.possible(known)
            with self.assertRaises(ValueError):p.certificates({})
        self.assertEqual(MAX_ATOMS,6)
