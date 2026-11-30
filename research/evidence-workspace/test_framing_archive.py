from pathlib import Path
import unittest

from snli_framing import verify
from test_relation_specialization_archive import check_archive


class FramingArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        check_archive(self,Path(__file__).resolve().parents[1]/"runs/20261201-snli-framing",
                      verify,"ce973c266ffe4c869ad4e2540c9316b801a2ca35babee0ba1c767410aaa959bf",
                      "81dfb3281cfedd4134a63cf91979ba7755f362e9",
                      "a063c4096ef1f19fdd9bb4eec770395cf93bc9b9467415d3e16789c227a1a926")
