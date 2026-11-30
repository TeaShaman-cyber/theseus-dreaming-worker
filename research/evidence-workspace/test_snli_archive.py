from pathlib import Path
import unittest

from snli_transfer import verify
from test_relation_specialization_archive import check_archive


class SnliArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        check_archive(self,Path(__file__).resolve().parents[1]/"runs/20261201-snli-transfer",
                      verify,"3490f6495f44756185f4d4a98c5d9e43feb6c1f5f4eece9fe112df3ba91937b2",
                      "d56ae49472dfbe62bd1f12bb103755ccb02f9618",
                      "34ce49520bcf25f815209a689d27f6fc23af9113a9bdc880b9a13413ca8beef4")
