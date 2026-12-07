"""Bounded local history selection; no network or private evidence egress."""
import argparse
from collections import defaultdict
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
MAX_INDEX_ROWS = 600
MAX_INDEX_PAGES = 12
MAX_REFS_PER_REPO = 4


def canonical_issue_ref(value):
    if not isinstance(value, str):
        raise ValueError("ISSUE_REF_INVALID")
    match = LINK.fullmatch(value)
    if not match or match[1] not in ALLOWED_REPOS or value != (
        f"https://github.com/TeaShaman-cyber/{match[1]}/issues/{match[2]}"
    ):
        raise ValueError("ISSUE_REF_INVALID")
    return value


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


def select_indexed_references(repositories, candidates_for, read_page, exclude_refs=()):
    excluded = {canonical_issue_ref(ref) for ref in exclude_refs}
    references = {}
    inspected = set()
    sessions = []
    stamp = None
    chars = 0
    counts = {}
    for repo in sorted(set(repositories)):
        if repo not in ALLOWED_REPOS:
            raise ValueError("REPOSITORY_NOT_ALLOWED")
        rows = list(candidates_for(repo))[:MAX_INDEX_ROWS]
        buckets = defaultdict(list)
        roots = set()
        for row in rows:
            root = row["session_id"].split("~branch-", 1)[0]
            if root in roots:
                continue
            roots.add(root)
            buckets[row["month"]].append(row)
        selected = []
        for month, group in sorted(buckets.items()):
            selected.extend(sorted(group, key=lambda row: hashlib.sha256(
                (row["session_id"] + ":dw134-fts-v1").encode()
            ).hexdigest())[:2])
        added = 0
        pages = 0
        for row in selected[:MAX_INDEX_PAGES]:
            page = read_page(row)
            pages += 1
            if stamp is None:
                stamp = page["projection_stamp"]
            if page["projection_stamp"] != stamp:
                raise ValueError("PROJECTION_CHANGED")
            sid = row["session_id"]
            inspected.add(sid.split("~branch-", 1)[0])
            selected_ref = None
            for message in page["messages"]:
                chars += len(message["text"])
                if selected_ref is not None:
                    continue
                for item in message_references(message):
                    ref = item["public_ref"]
                    if ref.split("/")[4] != repo or ref in excluded or ref in references:
                        continue
                    references[ref] = {
                        **item, "session_id": sid, "month": row["month"],
                        "session_coverage": page["session_coverage"],
                        "projection_stamp": stamp,
                    }
                    selected_ref = ref
                    added += 1
                    break
            sessions.append({
                "session_id": sid, "last_message_time": row["create_time"],
                "coverage": page["session_coverage"],
                "bounded_page_has_more": page["has_more"],
                "selected_refs": int(selected_ref is not None),
            })
            if added >= MAX_REFS_PER_REPO:
                break
        counts[repo] = {
            "fts_rows_bounded": len(rows), "distinct_roots": len(roots),
            "pages_read": pages, "new_refs": added,
        }
    return {
        "sessions_inspected": len(inspected), "pages_read": len(sessions),
        "characters_read_locally": chars, "sessions": sessions,
        "references": list(references.values()), "repository_counts": counts,
    }


def read_indexed_selection(db, read_session, fts_query, exclude_refs=()):
    connection = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        def candidates_for(repo):
            prefix = f"https://github.com/TeaShaman-cyber/{repo}/issues/"
            return connection.execute(
                """SELECT m.session_id,m.ordinal,m.create_time,
                   strftime('%Y-%m',m.create_time,'unixepoch') AS month
                   FROM messages_fts JOIN messages m ON m.row_id=messages_fts.rowid
                   WHERE messages_fts MATCH ? AND m.search_class='dialogue'
                   AND instr(m.text,?)>0 AND m.create_time IS NOT NULL
                   ORDER BY m.create_time DESC,m.session_id,m.ordinal LIMIT ?""",
                (fts_query(f"github.com/TeaShaman-cyber/{repo}"), prefix, MAX_INDEX_ROWS),
            ).fetchall()

        def read_page(row):
            return read_session(
                db.parent, row["session_id"], start_ordinal=row["ordinal"],
                limit=1, max_chars=24000,
            )

        return select_indexed_references(
            ALLOWED_REPOS, candidates_for, read_page, exclude_refs
        )
    finally:
        connection.close()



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
    parser.add_argument("--strategy", choices=("recent", "indexed"), default="recent")
    parser.add_argument("--exclude-public-refs", type=pathlib.Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.session_search_repo.resolve()))
    from session_search.recovery_handoff import validate_receipt, verify_decoded_projection
    from session_search.session_read import read_session

    if args.output_dir.exists():
        raise ValueError("OUTPUT_ALREADY_EXISTS")
    receipt = validate_receipt(json.loads(args.receipt.read_text(encoding="utf-8")))
    db = (args.corpus / "corpus.sqlite3").resolve()
    verify_snapshot(db, receipt, verify_decoded_projection)
    excluded = []
    if args.exclude_public_refs:
        if args.strategy != "indexed":
            raise ValueError("EXCLUSION_REQUIRES_INDEXED_STRATEGY")
        excluded = json.loads(args.exclude_public_refs.read_text(encoding="utf-8"))
        if not isinstance(excluded, list) or len(excluded) > 500:
            raise ValueError("EXCLUSION_LIST_INVALID")
    if args.strategy == "indexed":
        from session_search.search import fts_query
        result = read_indexed_selection(db, read_session, fts_query, excluded)
    else:
        result = read_selection(db, read_session)
    verify_snapshot(db, receipt, verify_decoded_projection)
    args.output_dir.mkdir(mode=0o700)
    private = {
        "schema": "dw134-private-history-public-reference-selection-v1",
        "strategy": args.strategy,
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
