"""One-factor repeated diagnostic, not a held-out qualification."""
import json
import unittest

import fresh_public_refresh as fresh
import public_refresh_hosted as h
import public_refresh_packet as p


class CompressionTest(unittest.TestCase):
    def test_only_compression_instruction_changes(self):
        for c in fresh.residual():
            before=json.loads(h.wire("super",c,protocol=p.FRESH_PROTOCOL))
            after=json.loads(h.wire("super",c,protocol=p.FULL_PROTOCOL))
            self.assertEqual(after["messages"][0]["content"],
                before["messages"][0]["content"].replace(
                    "Write one or two short sentences, at most 50 words, stating the actual result and relevant uncertainty.",
                    "State the actual result and relevant uncertainty."))
            self.assertEqual(after["messages"][1],before["messages"][1])
            self.assertEqual({k:v for k,v in before.items() if k!="messages"},
                             {k:v for k,v in after.items() if k!="messages"})

    def test_same_parser_and_provenance(self):
        c=fresh.residual()[0]
        text="RETAIN | Same result."
        self.assertEqual(p.parse(c,text,"stop",protocol=p.FRESH_PROTOCOL),
                         p.parse(c,text,"stop",protocol=p.FULL_PROTOCOL))
        self.assertIsNone(p.parse(c,text,"length",protocol=p.FULL_PROTOCOL))
        with self.assertRaises(ValueError):
            h.wire("solar",c,protocol=p.FULL_PROTOCOL)
        with self.assertRaises(ValueError):
            h.wire("super",fresh.roster()[-1],protocol=p.FULL_PROTOCOL)

    def test_completed_compression_archive(self):
        import subprocess
        import sys
        from pathlib import Path
        folder=Path(fresh.__file__).resolve().parents[1]/"runs/20261204-refresh-compression-control"
        manifest=(folder/"SHA256SUMS").read_bytes()
        self.assertEqual(fresh.digest(manifest),"0bbb785106c02c98b38f057524c947cc74e0d70ee380a6a54a168bc161c0c614")
        for line in manifest.decode().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(fresh.digest((folder/name).read_bytes()),expected)
        result=json.loads(subprocess.check_output([sys.executable,"-B",str(folder/"compare.py")]))
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result["counts"]["full"]["both"],6)
        self.assertEqual(result["counts"]["full"]["content"],8)
