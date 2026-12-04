"""Packet custody does not assert semantic support."""
import json
import unittest

import public_refresh_packet as p
import public_refresh_hosted as h


class PacketBindingTest(unittest.TestCase):
    def test_exact_input_binding_is_not_a_citation(self):
        c=p.utility.roster()[0]
        r=p.parse(c,"UPDATE | A substantive claim.","stop")
        self.assertEqual(r["claim"],"A substantive claim.")
        self.assertEqual(r["support_status"],"UNASSESSED")
        self.assertNotIn("source_refs",r)
        self.assertEqual([x["role"] for x in r["input_packet"]],["prior","incoming"])
        self.assertEqual([x["id"] for x in r["input_packet"]],[c["prior"],c["event"]])
        self.assertEqual([x["text_sha256"] for x in r["input_packet"]],
                         [c["prior_record"]["text_sha256"],c["event_record"]["text_sha256"]])
        with self.assertRaises(ValueError):
            p.parse(dict(c,event=c["prior"]),"UPDATE | A substantive claim.","stop")

    def test_no_semantic_or_format_repair(self):
        c=p.utility.roster()[0]
        for text,finish in (("UPDATE | claim","length"),("UPDATE | ","stop"),
                            ("UPDATE | claim | PI","stop"),("UPDATE | a\nRETAIN | b","stop"),
                            ("UNKNOWN | claim","stop")):
            self.assertIsNone(p.parse(c,text,finish))
        self.assertEqual(p.parse(c,"RETAIN | inconclusive.","stop")["action"],"RETAIN")

    def test_legacy_marker_remains_opaque(self):
        c=p.utility.roster()[0]
        raw="UPDATE|Some claim.|P: incoming; I: prior"
        r=p.legacy_extract(c,raw,"stop")
        self.assertEqual(r["claim"],"Some claim.")
        self.assertEqual(r["original_marker"],"P: incoming; I: prior")
        self.assertEqual(r["support_status"],"UNASSESSED")
        self.assertNotIn("source_refs",r)
        self.assertIsNone(p.legacy_extract(c,"UPDATE | A | P|I","stop"))
        self.assertIsNone(p.legacy_extract(c,raw,"length"))

    def test_only_system_message_changes(self):
        c=p.utility.roster()[0]
        for model in h.PROFILES:
            old=json.loads(h.wire(model,c))
            new=json.loads(h.wire(model,c,protocol=p.PROTOCOL))
            self.assertEqual(old["messages"][1],new["messages"][1])
            self.assertEqual({k:v for k,v in old.items() if k!="messages"},
                             {k:v for k,v in new.items() if k!="messages"})
            self.assertNotEqual(old["messages"][0],new["messages"][0])
            self.assertNotIn("and PI.",new["messages"][0]["content"])

    def test_transport_projection_keeps_legacy_and_packet_separate(self):
        c=p.utility.roster()[0]
        model=h.PROFILES["super"]["model"]
        row=dict(projection_version=2,http=200,stream_done=True,finish="stop",
                 model=model,output_chars=21)
        events=[dict(model=model,choices=[dict(index=0,
            delta={"content":"UPDATE | New result."},finish_reason="stop")])]
        self.assertIsNone(h.project(row,c,events)["candidate"])
        result=h.project(dict(row,proposal_protocol=p.PROTOCOL),c,events)
        self.assertEqual(result["candidate"]["support_status"],"UNASSESSED")
        self.assertEqual(result["candidate"]["claim"],"New result.")
        self.assertIsNone(h.project(dict(row,proposal_protocol=p.PROTOCOL,finish="length"),c,events)["candidate"])

    def test_paired_archive_replay(self):
        import subprocess
        import sys
        from pathlib import Path
        folder=Path(p.__file__).resolve().parents[1]/"runs/20261204-refresh-packet-binding"
        manifest=(folder/"SHA256SUMS").read_bytes()
        self.assertEqual(h.digest(manifest),"ab81d44740a26b87075d990190138b4a51166460af74e490e021ce9a53e223da")
        for line in manifest.decode().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(h.digest((folder/name).read_bytes()),expected)
        for script,result in (("audit.py","retrospective.json"),("compare_packet.py","comparison.json")):
            self.assertEqual(subprocess.check_output([sys.executable,"-B",str(folder/script)]),
                             (folder/result).read_bytes())
        d=json.loads((folder/"comparison.json").read_bytes())
        self.assertEqual(d["status"],"PARTIAL")
        self.assertIsNone(d["models"]["solar"]["replay"])
        self.assertEqual(d["models"]["super"]["replay"]["clef"]["useful_updates_lost"],0)
