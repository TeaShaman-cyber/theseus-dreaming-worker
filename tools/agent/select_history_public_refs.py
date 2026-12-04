"""Bounded local history selection; no network or private evidence egress."""
import argparse
import hashlib
import json
import pathlib
import re
import sqlite3
import sys

ALLOWED_REPOS = frozenset({
    "theseus-research", "theseus-model-usage-lab", "theseus-session-search-lab",
    "theseus-public-observatory", "theseus-dreaming-worker",
    "theseus-repo-search-lab", "theseus-math-research-lab",
})
LINK = re.compile(
    r"https://github\.com/TeaShaman-cyber/([a-z0-9-]+)/issues/([1-9][0-9]{0,5})"
    r"(?=$|[\s)\]}>#.,;:!?])", re.IGNORECASE,
)
MAX_ROWS = 120
MAX_SESSIONS = 20
MAX_REFS = 18


def message_references(message):
    if message["search_class"] != "dialogue":
        return []
    text = message["text"]
    result = []
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    for match in LINK.finditer(text):
        repo = match[1].lower()
        if repo not in ALLOWED_REPOS:
            continue
        if match.end() == len(text) and not message["complete_message"]:
            continue
        result.append({
            "public_ref": f"https://github.com/TeaShaman-cyber/{repo}/issues/{match[2]}",
            "message_id": message["message_id"],
            "ordinal": message["ordinal"],
            "segment_offset": message["text_offset"],
            "segment_sha256": digest,
            "link_offset": match.start(),
        })
    return result


def select_references(rows, read_page):
    seen_sessions = set()
    refs = {}
    sessions = []
    stamp = None
    chars = 0
    for row in rows[:MAX_ROWS]:
        session_id = row["session_id"]
        branch_root = session_id.split("~branch-", 1)[0]
        if branch_root in seen_sessions:
            continue
        if len(sessions) >= MAX_SESSIONS or len(refs) >= MAX_REFS:
            break
        seen_sessions.add(branch_root)
        page = read_page(session_id)
        if stamp is None:
            stamp = page["projection_stamp"]
        if page["projection_stamp"] != stamp:
            raise ValueError("PROJECTION_CHANGED")
        local = {}
        for msg in page["messages"]:
            chars += len(msg["text"])
            for candidate in message_references(msg):
                ref = candidate["public_ref"]
                if ref in refs or ref in local:
                    continue
                local[ref] = {
                    **candidate,
                    "session_id": session_id,
                    "session_coverage": page["session_coverage"],
                    "projection_stamp": stamp,
                }
        chosen = list(local.values())[-2:][:MAX_REFS - len(refs)]
        for candidate in chosen:
            refs[candidate["public_ref"]] = candidate
        sessions.append({
            "session_id": session_id,
            "last_message_time": row["last_message_time"],
            "coverage": page["session_coverage"],
            "bounded_page_has_more": page["has_more"],
            "selected_refs": len(chosen),
        })
    return {
        "sessions_inspected": len(sessions),
        "characters_read_locally": chars,
        "sessions": sessions,
        "references": list(refs.values()),
    }


def verify_snapshot(db, receipt, verify_projection):
    verified = verify_projection(db, receipt["artifacts"]["projection_transport"])
    if verified.resolve() != db.resolve():
        raise ValueError("SNAPSHOT_MISMATCH")
    return verified


def read_selection(db, read_session):
    connection = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        rows = connection.execute(
            "SELECT session_id, last_message_time FROM sessions "
            "WHERE last_message_time IS NOT NULL "
            "ORDER BY last_message_time DESC, session_id LIMIT ?",
            (MAX_ROWS,),
        ).fetchall()

        def read_page(session_id):
            end = connection.execute(
                "SELECT max(ordinal) FROM messages WHERE session_id=?", (session_id,)
            ).fetchone()[0]
            return read_session(
                db.parent, session_id, start_ordinal=max(0, (end or 0) - 25),
                limit=26, max_chars=24000,
            )

        return select_references(rows, read_page)
    finally:
        connection.close()


def write_private_json(path, value):
    import os
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
                   "w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-search-repo", required=True, type=pathlib.Path)
    parser.add_argument("--corpus", required=True, type=pathlib.Path)
    parser.add_argument("--receipt", required=True, type=pathlib.Path)
    parser.add_argument("--output-dir", required=True, type=pathlib.Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.session_search_repo.resolve()))
    from session_search.recovery_handoff import validate_receipt, verify_decoded_projection
    from session_search.session_read import read_session

    if args.output_dir.exists():
        raise ValueError("OUTPUT_ALREADY_EXISTS")
    receipt = validate_receipt(json.loads(args.receipt.read_text(encoding="utf-8")))
    db = (args.corpus / "corpus.sqlite3").resolve()
    verify_snapshot(db, receipt, verify_decoded_projection)
    result = read_selection(db, read_session)
    verify_snapshot(db, receipt, verify_decoded_projection)
    args.output_dir.mkdir(mode=0o700)
    private = {
        "schema": "dw134-private-history-public-reference-selection-v1",
        "source_receipt_verified": True,
        "source_currentness": "UNKNOWN_WITHOUT_FRESH_LOCATOR_READBACK",
        "accepted_set_sha256": receipt["accepted_set_sha256"],
        "snapshot_db_sha256": receipt["artifacts"]["projection_transport"]["decoded_sha256"],
        **result,
    }
    refs = [item["public_ref"] for item in result["references"]]
    write_private_json(args.output_dir / "private-selection.json", private)
    write_private_json(args.output_dir / "public-refs.json", refs)
    print(json.dumps({
        "status": "SELECTED" if refs else "NO_PUBLIC_REFS_IN_BOUNDED_SAMPLE",
        "sessions_inspected": result["sessions_inspected"],
        "characters_read_locally": result["characters_read_locally"],
        "unique_public_refs": len(refs),
        "distinct_public_repositories": len({ref.split("/")[4] for ref in refs}),
        "source_currentness": "UNKNOWN",
        "private_text_egress": False,
        "external_model_calls": 0,
    }))


if __name__ == "__main__":
    main()
