import hashlib
import io
from unittest.mock import patch
import unittest

from tools.agent import prepare_history_public_packet as packet

ROOT = "https://github.com/TeaShaman-cyber/"
REPO = "theseus-research"
URL = ROOT + REPO + "/issues/1"


def issue(url=URL, title="Research: a bounded observation", body="Observed result", number=1):
    return {"html_url": url, "number": number, "title": title, "body": body,
            "created_at": "2026-01-01T00:00:00Z", "updated_at": "2026-01-02T00:00:00Z",
            "comments": 0}


class PublicPacketTest(unittest.TestCase):
    def test_public_api_does_not_send_operator_credentials(self):
        with patch("urllib.request.urlopen", return_value=io.BytesIO(b'{"private": false}')) as fetch:
            self.assertEqual(packet.public_api("repos/TeaShaman-cyber/theseus-research"), {"private": False})
        req = fetch.call_args.args[0]
        self.assertEqual(req.full_url, "https://api.github.com/repos/TeaShaman-cyber/theseus-research")
        self.assertFalse(any(k.lower() == "authorization" for k, _ in req.header_items()))
        self.assertEqual(fetch.call_args.kwargs["timeout"], 25)

    def test_private_repo_rejected_before_issue_read(self):
        calls = []
        def api(path):
            calls.append(path)
            return {"private": True}
        result, manifest = packet.prepare([URL], api)
        self.assertFalse(result["packet"]["acceptedNewEvidence"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(manifest["omissions"]["nonpublic"], 1)

    def test_canonical_source_and_exact_hash(self):
        def api(path):
            return {"private": False} if path.endswith(REPO) else issue()
        result, _ = packet.prepare([URL], api)
        evidence = result["packet"]["evidence"]
        self.assertFalse(result["packet"]["acceptedNewEvidence"])
        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0]["text"], "Observed result")
        self.assertEqual(evidence[0]["evidenceHash"],
                         "sha256:" + hashlib.sha256(b"Observed result").hexdigest())
        self.assertEqual(result, packet.prepare([URL], api)[0])

    def test_noncanonical_rejected_and_mismatched_response(self):
        with self.assertRaises(ValueError):
            packet.prepare([URL + "/comments"], lambda _: {})
        def api(path):
            return {"private": False} if path.endswith(REPO) else issue(URL + "2")
        with self.assertRaisesRegex(ValueError, "ISSUE_IDENTITY_MISMATCH"):
            packet.prepare([URL], api)

    def test_research_selection_and_bound(self):
        rows = {i: issue(URL[:-1] + str(i), body="x" * 2500, number=i)
                for i in range(1, 5)}
        rows[2]["title"] = "QA: not research"
        def api(path):
            return {"private": False} if path.endswith(REPO) else rows[int(path.split("/")[-1])]
        result, _ = packet.prepare([x["html_url"] for x in rows.values()], api)
        refs = [x["sourceRef"] for x in result["packet"]["evidence"]]
        self.assertEqual(refs, [URL, URL[:-1] + "4"])
        self.assertTrue(all(len(x["text"]) == 2400 for x in result["packet"]["evidence"]))
