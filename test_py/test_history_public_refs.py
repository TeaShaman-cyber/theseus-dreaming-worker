import importlib.util
import pathlib
import unittest

PATH = pathlib.Path(__file__).resolve().parents[1] / "tools/agent/select_history_public_refs.py"
spec = importlib.util.spec_from_file_location("history_selection", PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def message(text, complete=True, ordinal=1):
    return {
        "text": text, "complete_message": complete, "ordinal": ordinal,
        "message_id": "m", "text_offset": 0, "search_class": "dialogue",
    }


def page(messages):
    return {
        "messages": messages, "session_coverage": "partial",
        "projection_stamp": "stamp", "has_more": False,
    }


def url(number, repo="theseus-research"):
    return f"https://github.com/TeaShaman-cyber/{repo}/issues/{number}"


class HistoryPublicRefsTest(unittest.TestCase):
    def test_allowed_canonical_links_only(self):
        items = module.message_references(message(
            url(1) + " https://evil.example/TeaShaman-cyber/theseus-research/issues/2 "
            + url(3, "unrelated-private-project") + " " + url(4) + "/comments"
        ))
        self.assertEqual([x["public_ref"] for x in items], [url(1)])

    def test_incomplete_terminal_url_not_selected(self):
        self.assertEqual(module.message_references(message(url(12), False)), [])
        self.assertEqual(
            [x["public_ref"] for x in module.message_references(message(url(12) + " ", False))],
            [url(12)],
        )

    def test_non_dialogue_is_not_examined(self):
        self.assertEqual(module.message_references({**message(url(1)), "search_class": "trace"}), [])

    def test_branch_diversity_and_per_session_cap(self):
        rows = [{"session_id": x, "last_message_time": i} for i, x in enumerate(
            ["a", "a~branch-other", "b", "c"]
        )]
        by_session = {
            "a": page([message(url(1) + " " + url(2) + " " + url(3))]),
            "b": page([message(url(2) + " " + url(4))]),
            "c": page([message(url(5))]),
        }
        result = module.select_references(rows, by_session.__getitem__)
        self.assertEqual([x["public_ref"] for x in result["references"]],
                         [url(2), url(3), url(4), url(5)])
        self.assertEqual(result["sessions_inspected"], 3)
        self.assertNotIn("text", result["references"][0])
        self.assertNotIn("messages", result["sessions"][0])

    def test_bound_and_stable_projection(self):
        rows = [{"session_id": str(i), "last_message_time": i} for i in range(40)]
        result = module.select_references(rows, lambda sid: page([message(url(int(sid)+1))]))
        self.assertEqual(len(result["references"]), 18)
        self.assertEqual(result["sessions_inspected"], 18)
        with self.assertRaisesRegex(ValueError, "PROJECTION_CHANGED"):
            module.select_references(rows[:2], lambda sid: {
                **page([message(url(1))]), "projection_stamp": sid
            })

    def test_snapshot_identity_must_match(self):
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_MISMATCH"):
            module.verify_snapshot(pathlib.Path("corpus.sqlite3"),
                                   {"artifacts": {"projection_transport": {}}},
                                   lambda path, descriptor: pathlib.Path("other.sqlite3"))


class IndexedHistoryTest(unittest.TestCase):
    def test_stratified_index_bounds_and_exclusion(self):
        repo = "theseus-research"
        rows = [
            {"session_id": "a", "ordinal": 0, "month": "2026-01", "create_time": 1},
            {"session_id": "a~branch-b", "ordinal": 2, "month": "2026-01", "create_time": 2},
            {"session_id": "b", "ordinal": 1, "month": "2026-02", "create_time": 3},
        ]
        pages = {
            "a": page([message(url(1))]),
            "b": page([message(url(2))]),
        }
        result = module.select_indexed_references(
            [repo], lambda name: rows,
            lambda row: pages[row["session_id"]], {url(1)},
        )
        self.assertEqual([x["public_ref"] for x in result["references"]], [url(2)])
        self.assertEqual(result["pages_read"], 2)
        self.assertNotIn("text", result["references"][0])

    def test_indexed_stamp_change_fails_closed(self):
        rows = [{"session_id": str(i), "ordinal": 0, "month": str(i),
                 "create_time": i} for i in range(2)]
        with self.assertRaisesRegex(ValueError, "PROJECTION_CHANGED"):
            module.select_indexed_references(
                ["theseus-research"], lambda repo: rows,
                lambda row: {**page([]), "projection_stamp": row["session_id"]},
            )

if __name__ == "__main__":
    unittest.main()
