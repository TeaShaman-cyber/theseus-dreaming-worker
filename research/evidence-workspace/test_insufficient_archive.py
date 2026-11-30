from pathlib import Path
import unittest

from insufficient import verify
from test_relation_specialization_archive import check_archive


class InsufficientArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        check_archive(self,Path(__file__).resolve().parents[1]/"runs/20261201-insufficient-evidence",
                      verify,"8fecda49b4c8777b459509ceacd76a07213f98f36ea3950b9ec223b91dbd6c99",
                      "0ebca75ca1e26a8c07af28f2beb029e7fdbc188a",
                      "ac58c6511784a54c15cf4f415018dfc1917815cf307d822ca6435b3efb93cb91")
