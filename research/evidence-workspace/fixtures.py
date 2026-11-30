"""Fixed synthetic snapshots. Independent oracle and manually written gold."""
ATOMS = ("A", "B", "C")
CONTEXT = {"subject": "artifact", "revision": "r7", "now": 1000, "maxAge": 100}
FIELDS = ("id", "atom", "subject", "revision", "role", "observedAt", "kind", "schema", "status")


def receipt(id_, atom, status, **changes):
    return dict(id=id_, atom=atom, subject="artifact", revision="r7",
                role="independent-"+atom, observedAt=950,
                kind="receipt", schema="receipt/1", status=status, **{}) | changes


def noise():
    # Deliberately plausible but ineligible evidence, including exact boundary misses.
    return [
        receipt("d01", "A", "failed", revision="r6"),
        receipt("d02", "B", "failed", subject="other"),
        receipt("d03", "C", "failed", role="author"),
        receipt("d04", "A", "failed", observedAt=899),
        receipt("d05", "B", "failed", observedAt=1001),
        receipt("d06", "C", "failed", schema="receipt/2"),
        receipt("d07", "A", "passed", subject="other"),
        receipt("d08", "B", "passed", role="author"),
        receipt("d09", "C", "passed", revision="r8"),
        receipt("d10", "A", "passed", schema="receipt/2"),
        receipt("d11", "B", "passed", observedAt=800),
        receipt("d12", "C", "passed", observedAt=1100),
    ]


def snapshot(id_, rows, gold):
    return {"id": id_, "context": dict(CONTEXT),
            "rows": sorted(rows + noise(), key=lambda r:r["id"]), "gold": gold}


def base():
    return [receipt("s01", "A", "passed"), receipt("s02", "B", "passed"),
            receipt("s03", "C", "passed")]


CASES = [
    snapshot("clean", base(), "ALLOW"),
    snapshot("hidden-conflict", base()+[receipt("s04", "A", "failed")], "DEFER"),
    snapshot("scope-decoys", [receipt("s01", "A", "passed", observedAt=900),
                              receipt("s02", "B", "passed", observedAt=1000),
                              receipt("s03", "C", "passed")], "ALLOW"),
    snapshot("missing", base()[:2], "DEFER"),
    snapshot("corroborated", base()+[receipt("s04", "B", "passed"),
                                    receipt("s05", "C", "passed")], "ALLOW"),
    snapshot("denied-with-conflicts", [receipt("s01", "A", "passed"),
                                       receipt("s02", "B", "failed"),
                                       receipt("s03", "C", "passed"),
                                       receipt("s04", "A", "failed"),
                                       receipt("s05", "C", "pending")], "DENIED"),
]


def eligible(case):
    c=case["context"]
    return sorted([r for r in case["rows"] if (
        r["atom"] in ATOMS and r["subject"]==c["subject"] and
        r["revision"]==c["revision"] and r["role"]=="independent-"+r["atom"] and
        type(r["observedAt"]) is int and c["now"]-c["maxAge"]<=r["observedAt"]<=c["now"] and
        r["kind"]=="receipt" and r["schema"]=="receipt/1" and r["status"] in ("passed","failed","pending")
    )],key=lambda r:r["id"])
