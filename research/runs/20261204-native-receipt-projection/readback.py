"""Fixed public source readback; no mutation or model calls."""
import base64
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "evidence-workspace"))
import native_receipts as n

REPO = "TeaShaman-cyber/theseus-public-observatory"
CASES = (
    ("R04", 87, "4112ae82e253703f78d00090f4f12c10b25228d4",
     "8ad1074f860c79a0f5484c076126356a1a13a098",
     ["r04.py", "test_r04.py", "requirements.lock", "result.json"],
     dict(case="str", descriptive_gate="bool", filter_sos="list", h5py="str",
          inference="str", numpy="str", python="str", pywavelets="str",
          rows="list", scipy="str", summaries="list")),
    ("C15", 92, "021389aca5c0fdeb6b7737ea4a72f2614862a235",
     "500721fc658289fa527bf8209b2606edb2137867",
     ["c15.py", "test_c15.py", "requirements.lock", "result.json", "unpaired-diagnostic.json.gz"],
     dict(B="int", N="int", base="int", case="str", inference="str",
          numpy="str", python="str", rows="list")),
)


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", path], timeout=30))


def git_blob_id(data):
    # Git object identity, not a cryptographic trust boundary.
    # SHA-256 manifest verification remains separate.
    return subprocess.check_output(
        ["git", "-C", str(HERE), "hash-object", "--no-filters", "--stdin"],
        input=data, timeout=15).decode("ascii").strip()


def blob(directory, name, revision):
    r = api(f"repos/{REPO}/contents/{directory}/{name}?ref={revision}")
    if r["type"] != "file" or not 0 <= r["size"] <= 1_000_000 or r["encoding"] != "base64":
        raise ValueError("file type/size")
    data = base64.b64decode(r["content"])
    if len(data) != r["size"] or git_blob_id(data) != r["sha"]:
        raise ValueError("Git blob identity")
    return data, dict(name=name, blob=r["sha"], bytes=len(data), sha256=n.sha(data))


def read_scope(scope, revision):
    manifest, receipt = blob(scope["directory"], "SHA256SUMS", revision)
    files = {}
    witnesses = [receipt]
    for name in scope["members"]:
        files[name], witness = blob(scope["directory"], name, revision)
        witnesses.append(witness)
    observation = n.project_bundle(scope, revision, manifest, files, "COMPLETE")
    if not n.valid(observation):
        raise ValueError("bundle projection failed")
    return observation, witnesses


def collect():
    if api(f"repos/{REPO}")["visibility"] != "public":
        raise ValueError("public source required")
    rows = []
    for case, number, head, merge, members, shape in CASES:
        scope = dict(repository=REPO, directory=f"experiments/historical/tid-recovery/{case}",
                     case=case, role="experiment-result", schema=f"{case}-top-level-v1",
                     members=members, shape=shape)
        pr = api(f"repos/{REPO}/pulls/{number}")
        if (pr["number"] != number or pr["head"]["sha"] != head
                or pr["merge_commit_sha"] != merge or pr["merged"] is not True):
            raise ValueError("PR identity")
        event = dict(repository=REPO, number=number, head=head, merge=merge, merged=True)
        a, aw = read_scope(scope, head)
        b, bw = read_scope(scope, merge)
        rows.append(dict(case=case, packet=n.prepare(a,b,event), prior_blobs=aw, incoming_blobs=bw))
    return dict(status="COMPLETE", source="GITHUB_EXACT_REVISION_READBACK",
                cases=rows, external_model_calls=0)


if __name__ == "__main__":
    print(json.dumps(collect(), sort_keys=True, indent=2))
