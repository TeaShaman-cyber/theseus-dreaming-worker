import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scratch import scratch_file, write_new
from batch import expected_digest
from tokenizer_setup import verify_bytes

class ResearchIO(unittest.TestCase):
    def test_only_fixed_runner_artifact_paths(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"RUNNER_TEMP":td}):
            root=Path(td)
            self.assertEqual(scratch_file("summary.json",root/"summary.json"),root/"summary.json")
            for path in (root/"other.json", root.parent/"summary.json", root/"../summary.json"):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    scratch_file("summary.json",path)
            (root/"tokenizer.json").symlink_to(root/"other.json")
            with self.assertRaises(ValueError):scratch_file("tokenizer.json",root/"tokenizer.json")
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"summary.json"
            write_new(p,b"first")
            with self.assertRaises(FileExistsError):write_new(p,b"second")
            self.assertEqual(p.read_bytes(),b"first")
    def test_non_lfs_digest_pinned_and_metadata_bound(self):
        pin={"oid":"a"*40,"size":4,"sha256":hashlib.sha256(b"test").hexdigest()}
        item={"path":"a.csv","oid":pin["oid"],"size":4}
        self.assertEqual(expected_digest(item,{"a.csv":pin}),pin["sha256"])
        with self.assertRaises(ValueError):expected_digest(dict(item,size=5),{"a.csv":pin})
        with self.assertRaises(ValueError):expected_digest(item,{})
        self.assertEqual(expected_digest(dict(item,lfs={"oid":pin["sha256"],"size":4}),{}),pin["sha256"])
    def test_tokenizer_digest_rejects_same_length_tampering(self):
        with self.assertRaises(ValueError):verify_bytes(b"x"*7031645)
