"""Convert the exact combined quality receipt to Sonar-compatible evidence."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

RULE = "crap-over-30"

def require(condition, message):
    if not condition:
        raise ValueError(message)

def source_path(value, root, tracked):
    p = Path(value)
    if p.is_absolute():
        p = p.relative_to(root)
    name = p.as_posix()
    require(".." not in p.parts and name in tracked and name.startswith("src/")
            and name.endswith(".ts") and not name.endswith(".d.ts"), "unexpected coverage source")
    return name

def build(root, tracked, sha, coverage, lcov, report):
    require(re.fullmatch("[0-9a-f]{40}", sha), "invalid source SHA")
    require(report["sourceCommit"] == sha and report["mode"] == "combined"
            and report["schema"] == "theseus.dw.crap-report.v1"
            and report["disposition"] == "ADVISORY", "wrong quality receipt")
    require(hashlib.sha256(coverage).hexdigest() == report["coverageSha256"], "coverage digest mismatch")
    expected = {p for p in tracked if p.startswith("src/") and p.endswith(".ts") and not p.endswith(".d.ts")}
    require(bool(expected) and set(report["files"]) == expected
            and len(report["files"]) == len(expected), "CRAP source inventory mismatch")
    inventory = json.loads(coverage)
    paths = [source_path(p, root, tracked) for p in inventory]
    require(set(paths) == expected and len(paths) == len(expected), "coverage JSON inventory mismatch")
    normalized = normalize_lcov(root, tracked, expected, lcov)
    issues = crap_findings(root, tracked, report)
    return normalized, {"rules": [{
        "id": RULE, "name": "Advisory CRAP score exceeds 30",
        "description": "Measured cyclomatic complexity and coverage indicate elevated change risk. Unknown coverage is not scored.",
        "engineId": "theseus-crap", "cleanCodeAttribute": "TESTED",
        "impacts": [{"softwareQuality": "MAINTAINABILITY", "severity": "INFO"}]}], "issues": issues}

def normalize_lcov(root, tracked, expected, lcov):
    records = lcov.split("end_of_record\n")
    require(not records[-1].strip(), "unterminated LCOV")
    seen, normalized = set(), []
    for record in records[:-1]:
        fields = record.splitlines()
        names = [line[3:] for line in fields if line.startswith("SF:")]
        require(len(names) == 1, "invalid LCOV record")
        path = source_path(names[0], root, tracked)
        require(path not in seen, "duplicate LCOV file")
        seen.add(path)
        normalized.extend("SF:" + path if line.startswith("SF:") else line for line in fields)
        normalized.append("end_of_record")
    require(seen == expected, "LCOV source inventory mismatch")
    return "\n".join(normalized) + "\n"

def crap_findings(root, tracked, report):
    issues, unknown = [], 0
    for m in report["methods"]:
        path = source_path(m["file"], root, tracked)
        start, end = m["start"], m["end"]
        lines = len((root / path).read_text().splitlines())
        require(type(start) is int and type(end) is int and 1 <= start <= end <= lines, "invalid method location")
        cc, cov, crap = m["complexity"], m["coverage"], m["crap"]
        require(type(cc) is int and cc >= 1, "invalid complexity")
        if m["coverageStatus"] != "measured":
            require(cov is None and crap is None, "unmeasured CRAP must remain unknown")
            unknown += 1
            continue
        require(type(cov) in (int, float) and math.isfinite(cov) and 0 <= cov <= 100
                and type(crap) in (int, float) and math.isfinite(crap), "invalid measured CRAP")
        expected_crap = cc**2 * (1 - cov / 100)**3 + cc
        require(abs(crap - expected_crap) < 1e-8, "inconsistent CRAP score")
        require(m["coverageKind"] in ("stmt", "branch"), "unknown measured coverage kind")
        if crap <= 30:
            continue
        issues.append({"ruleId": RULE, "primaryLocation": {
            "message": f"Advisory CRAP {crap:.2f}: {m['name']} (cyclomatic {cc}, {m['coverageKind']} coverage {cov:.2f}%). Inspect change risk; not a merge gate.",
            "filePath": path, "textRange": {"startLine": start, "endLine": end}}})
    require(report["total"] == len(report["methods"]) and report["unknown"] == unknown
            and report["above30"] == len(issues), "CRAP totals mismatch")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--expected-sha", required=True)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == args.expected_sha,
            "scan checkout differs from measured SHA")
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], check=True, cwd=root)
    tracked = set(subprocess.check_output(["git", "ls-files", "-z"], text=True, cwd=root).rstrip("\0").split("\0"))
    dirs = list(args.directory.glob("combined.*"))
    require(len(dirs) == 1, "expected one combined measurement")
    d = dirs[0]
    lcov, external = build(root, tracked, args.expected_sha, (d/"coverage-final.json").read_bytes(),
                           (d/"lcov.info").read_text(), json.loads((d/"crap.json").read_text()))
    for path, content in ((d/"sonar-lcov.info", lcov), (d/"sonar-crap.json", json.dumps(external, indent=2)+"\n")):
        if args.verify:
            require(path.read_text() == content, "derived Sonar artifact differs")
        else:
            with path.open("x") as f:
                f.write(content)
    print(f"SONAR_EXPORT_VERIFIED source={args.expected_sha} issues={len(external['issues'])}")

if __name__ == "__main__":
    main()
