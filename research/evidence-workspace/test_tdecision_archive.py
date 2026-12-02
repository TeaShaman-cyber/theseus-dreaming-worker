import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tdecision_probe import verify


class TDecisionArchive(unittest.TestCase):
    def test_exact_archive_and_independent_audit(self):
        p=Path(__file__).resolve().parents[1]/"runs/20261202-tdecision"
        manifest=(p/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "a85fa406e3bc396202b2406794c9b7c9246c097270a0b44f919d496688437e1e")
        entries=[line.split("  ",1) for line in manifest.decode().splitlines()]
        self.assertEqual(len(entries),len({name for _,name in entries}))
        self.assertEqual({name for _,name in entries},
                         {f.name for f in p.iterdir() if f.is_file() and f.name not in ("README.md","SHA256SUMS")})
        for sha,name in entries:
            self.assertEqual(Path(name).name,name)
            self.assertEqual(hashlib.sha256((p/name).read_bytes()).hexdigest(),sha)
        raw=(p/"receipt.jsonl").read_bytes()
        head=json.loads(raw.splitlines()[0])
        self.assertEqual((head["source_sha"],head["run_id"],head["run_attempt"]),
                         ("765affeab68003d6686c6087ab2743acd6805d28","46976029340","1"))
        result=verify(raw)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result,json.loads((p/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(p/"independent.py"),
                            str(p/"receipt.jsonl"),str(p/"attempts.jsonl")]),(p/"audit.json").read_bytes())
