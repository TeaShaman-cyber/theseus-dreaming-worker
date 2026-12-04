"""Scoped native observations: identity is not truth or acceptance."""
import hashlib
import json
import unittest

import native_receipts as n


class NativeReceiptTest(unittest.TestCase):
    def setUp(self):
        self.scope=dict(repository="owner/repo",directory="experiments/T1",
                        case="T1",role="experiment-result",schema="test-v1",
                        members=["result.json","run.py"],
                        shape={"case":"str","rows":"list"})
        self.files={"result.json":b'{"case":"T1","rows":[1]}',
                    "run.py":b"print(1)\n"}
        self.old_ref="a"*40
        self.new_ref="b"*40

    def bundle(self,files=None,ref=None,scope=None,coverage="COMPLETE",manifest=None):
        files=self.files if files is None else files
        if manifest is None:
            manifest="".join(hashlib.sha256(v).hexdigest()+"  "+k+"\n"
                             for k,v in sorted(files.items())).encode()
        return n.project_bundle(scope or self.scope,ref or self.old_ref,manifest,files,coverage)

    def test_equal_content_keeps_both_revisions(self):
        a,b=self.bundle(),self.bundle(ref=self.new_ref)
        r=n.compare(a,b)
        self.assertEqual(r["decision"],"SAME_BOUND_CONTENT")
        self.assertEqual(r["prior"]["revision"],self.old_ref)
        self.assertEqual(r["incoming"]["revision"],self.new_ref)
        self.assertEqual(a["fingerprint"],b["fingerprint"])

    def test_changed_dependency_requires_review(self):
        a=self.bundle()
        b=self.bundle(dict(self.files,**{"run.py":b"print(2)\n"}),ref=self.new_ref)
        self.assertEqual(n.compare(a,b)["decision"],"REVIEW")

    def test_partial_or_missing_member_abstains(self):
        a=self.bundle()
        for b in (self.bundle(coverage="PARTIAL"), self.bundle({"result.json":self.files["result.json"]})):
            self.assertEqual(n.compare(a,b)["decision"],"UNRESOLVED")

    def test_hash_mismatch_and_duplicate_manifest_rejected(self):
        digest=hashlib.sha256(self.files["result.json"]).hexdigest()
        line=(digest+"  result.json\n").encode()
        for manifest in (line+line,b"0"*64+b"  result.json\n"):
            self.assertEqual(self.bundle(manifest=manifest)["status"],"UNRESOLVED")
        good="".join(hashlib.sha256(v).hexdigest()+"  "+k+"\n"
                      for k,v in sorted(self.files.items())).encode()
        self.assertEqual(self.bundle(dict(self.files,**{"run.py":b"changed"}),manifest=good)["status"],"UNRESOLVED")

    def test_wrong_role_schema_or_case_never_reuses(self):
        a=self.bundle()
        for scope in (dict(self.scope,role="proposal"),dict(self.scope,schema="test-v2")):
            self.assertEqual(n.compare(a,self.bundle(scope=scope))["decision"],"UNRESOLVED")
        wrong=dict(self.files,**{"result.json":b'{"case":"OTHER","rows":[]}'})
        self.assertEqual(self.bundle(wrong)["status"],"UNRESOLVED")

    def test_invalid_result_shape_or_duplicate_key_abstains(self):
        for result in (b'{"case":"T1","rows":false}',b'{"case":"T1","case":"T1","rows":[]}',b'{"case":"T1","rows":[],"extra":1}'):
            self.assertEqual(self.bundle(dict(self.files,**{"result.json":result}))["status"],"UNRESOLVED")

    def test_extra_unbound_member_is_not_claimed_complete(self):
        self.assertEqual(self.bundle(dict(self.files,**{"extra.txt":b"new"}))["status"],"UNRESOLVED")

    def test_merge_observation_does_not_replace_content(self):
        a,b=self.bundle(),self.bundle(ref=self.new_ref)
        event=dict(repository=self.scope["repository"],number=1,head=self.old_ref,
                   merge=self.new_ref,merged=True)
        packet=n.prepare(a,b,event)
        self.assertEqual(packet["content"]["decision"],"SAME_BOUND_CONTENT")
        self.assertEqual(packet["lifecycle"]["decision"],"REVIEW")
        self.assertEqual(packet["lifecycle"]["relation"],"NEW_MERGE_OBSERVATION")
        self.assertEqual(packet["lifecycle"]["prior_status"],"UNKNOWN")
        self.assertEqual(packet["independent_discovery"],"REQUIRED_SEPARATELY")

    def test_wrong_merge_binding_abstains_without_hiding_content(self):
        event=dict(repository=self.scope["repository"],number=1,head="c"*40,
                   merge=self.new_ref,merged=True)
        packet=n.prepare(self.bundle(),self.bundle(ref=self.new_ref),event)
        self.assertEqual(packet["content"]["decision"],"SAME_BOUND_CONTENT")
        self.assertEqual(packet["lifecycle"]["decision"],"UNRESOLVED")

    def test_receipt_mutation_is_not_reusable(self):
        a=self.bundle()
        b=json.loads(json.dumps(a))
        b["members"]["run.py"]="0"*64
        self.assertEqual(n.compare(a,b)["decision"],"UNRESOLVED")

    def test_incomplete_content_does_not_hide_valid_merge_observation(self):
        a,b=self.bundle(),self.bundle(ref=self.new_ref,coverage="PARTIAL")
        event=dict(repository=self.scope["repository"],number=1,head=self.old_ref,
                   merge=self.new_ref,merged=True)
        packet=n.prepare(a,b,event)
        self.assertEqual(packet["content"]["decision"],"UNRESOLVED")
        self.assertEqual(packet["lifecycle"]["decision"],"REVIEW")

    def test_real_receipt_archive_replays(self):
        from pathlib import Path
        import subprocess
        import sys
        folder=Path(__file__).resolve().parents[1]/"runs/20261204-native-receipt-projection"
        manifest=(folder/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "f60ea69cf363796193c288a7a8b515b15a8bc06b3e15d0e63a33a1524e27bef2")
        for line in manifest.decode().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(hashlib.sha256((folder/name).read_bytes()).hexdigest(),expected)
        output=subprocess.check_output([sys.executable,"-B",str(folder/"verify_archive.py")])
        self.assertEqual(output,(folder/"comparison.json").read_bytes())
        d=json.loads(output)
        self.assertEqual(len(d["rows"]),2)
        self.assertTrue(all(r["content"]=="SAME_BOUND_CONTENT" and r["lifecycle"]=="REVIEW"
                            for r in d["rows"]))

    def test_native_git_object_identity(self):
        from pathlib import Path
        import subprocess
        import sys
        folder=Path(__file__).resolve().parents[1]/"runs/20261204-native-receipt-projection"
        script="""
import readback
assert readback.git_blob_id(b'hello\\n')=='ce013625030ba8dba906f756967f9e9ca394464a'
assert readback.git_blob_id(b'')=='e69de29bb2d1d6434b8b29ae775ad8c2e48c5391'
"""
        subprocess.check_call([sys.executable,"-B","-c",script],cwd=folder)
