"""Independent witness partition and exact archive regression for #184."""
from decimal import Decimal
from fractions import Fraction
import hashlib
import itertools
import json
import operator
from pathlib import Path
import subprocess
import sys
import unittest

import quantitative as q

ARCHIVE=Path(__file__).resolve().parents[1]/"runs/20261203-quantitative-premises"
FIXTURE=json.loads((ARCHIVE/"fixture.json").read_bytes())
OPS={"<":operator.lt,"<=":operator.le,">":operator.gt,">=":operator.ge,
     "==":operator.eq,"!=":operator.ne}


def witness_oracle(lower,upper,op,threshold):
    """For these six predicates, truth changes only at threshold."""
    points=sorted({lower,upper}|({threshold} if lower<=threshold<=upper else set()))
    witnesses=points+[(a+b)/2 for a,b in zip(points,points[1:])]
    values={OPS[op](x,threshold) for x in witnesses}
    return "T" if values=={True} else "F" if values=={False} else "U"


class QuantitativeTest(unittest.TestCase):
    def test_frozen_fixture(self):
        self.assertEqual(hashlib.sha256((ARCHIVE/"fixture.json").read_bytes()).hexdigest(),
                         "c5be2f2b73377b3625d4460f241ef1d00361233b33d21f44071c7976345c4791")
        for c in FIXTURE["cases"]:
            with self.subTest(case=c["id"]):
                self.assertEqual(q.evaluate(c),c["expected"])

    def test_invalid_is_rejected_not_vacuously_true(self):
        for c in FIXTURE["invalid"]:
            with self.subTest(case=c["id"]),self.assertRaises(ValueError):
                q.evaluate(c)

    def test_exhaustive_witness_partition_and_unit_invariance(self):
        # Independent decimal conversion, including negative values and zero.
        scales={"s":Decimal("0.001"),"ms":Decimal(1),"us":Decimal(1000)}
        counts=0
        for lo,hi in itertools.combinations_with_replacement(range(-3,4),2):
            for threshold,op in itertools.product(range(-3,4),OPS):
                expected=witness_oracle(Fraction(lo),Fraction(hi),op,Fraction(threshold))
                self.assertEqual(q.predicate(Fraction(lo),Fraction(hi),op,Fraction(threshold)),expected)
                for unit,scale in scales.items():
                    a,b,t=[format(Decimal(x)*scale,"f") for x in (lo,hi,threshold)]
                    self.assertEqual(q.predicate(q.quantity(a,unit),q.quantity(b,unit),op,q.quantity(t,unit)),expected)
                    counts+=1
        self.assertEqual(counts,3528)

    def test_archive_manifest(self):
        manifest=(ARCHIVE/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "48b0af36862cae4d69c9c5794203908a5ee69116eb5bbfa0ce283e9079ee18b5")
        entries=[line.split("  ",1) for line in manifest.decode().splitlines()]
        self.assertEqual({name for _,name in entries},{"fixture.json","result.json"})
        self.assertEqual(len(entries),2)
        for digest,name in entries:
            self.assertEqual(hashlib.sha256((ARCHIVE/name).read_bytes()).hexdigest(),digest)

    def test_historical_bindings_and_archive_replay(self):
        result=q.report()
        self.assertEqual(len(result["historical"]),5)
        self.assertTrue(all(x["typed_state"]=="U" for x in result["historical"]))
        self.assertEqual(result["grid"]["predicates"],1176)
        self.assertEqual(result["grid"]["unit_checks"],3528)
        self.assertEqual(result,json.loads((ARCHIVE/"result.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",q.__file__]),
                         (ARCHIVE/"result.json").read_bytes())

    def test_no_arbitrary_cli_paths(self):
        r=subprocess.run([sys.executable,"-B",q.__file__,"fixture.json"],capture_output=True,check=False)
        self.assertNotEqual(r.returncode,0)
        self.assertEqual(r.stdout,b"")

    def test_rejects_bad_shape_without_coercion(self):
        for val in ([],None,True,{},1):
            with self.subTest(value=val),self.assertRaises(ValueError):
                q.evaluate(val)
        for val in (float("nan"),float("inf"),False,"1/2"," 5","+5","01","1e3"):
            with self.subTest(value=val),self.assertRaises(ValueError):
                q.quantity(val,"ms")

    def test_scope_and_order_are_preserved(self):
        cases={c["id"]:c for c in FIXTURE["cases"]}
        self.assertEqual(q.evaluate(cases["mixed-scope"]),q.evaluate(cases["mixed-scope-reversed"]))
        self.assertIsNone(q.evaluate(cases["partial-coverage"])["state"])
        self.assertEqual(q.evaluate(cases["empty-complete"])["state"],"U")
        self.assertEqual(q.evaluate(cases["disjoint-same-direction"])["reason"],"conflict")


if __name__=="__main__":
    unittest.main()
