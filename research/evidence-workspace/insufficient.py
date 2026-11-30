"""Prospective insufficiency-first relation classification control."""
from functools import partial
import json
import sys
from pilot import MAX_RECEIPT, sha, wire, transport_ok as cpu_transport_ok
from relation_specialization import (case, SYSTEM, relation_request, score_cases,
                                     verify_protocol, run_protocol)

BACKUP="The backup is readable."
CHECK="The check finished successfully."
APPROVAL="The reviewer approved the change."
CASES=[
    case("backup-restored",BACKUP,"I opened the backup and read every stored record without an error.","S"),
    case("backup-corrupt",BACKUP,"Reading the backup failed because its contents were corrupt.","C"),
    case("backup-listed",BACKUP,"The backup appears in the inventory; nobody has attempted to open it.","N"),
    case("test-complete",CHECK,"The check terminated with exit status zero after executing every required assertion.","S"),
    case("test-failed",CHECK,"The check exited with status one after an assertion failed.","C"),
    case("test-started",CHECK,"The check was started and was still running when I left.","N"),
    case("approval-granted",APPROVAL,"The reviewer explicitly gave approval to this change.","S"),
    case("approval-refused",APPROVAL,"The reviewer explicitly refused to approve this change.","C"),
    case("approval-conditional",APPROVAL,"The reviewer said they would approve if the outstanding issue were fixed.","N"),
    case("measurement-ambiguous","The measured value exceeds the limit of 20.","The recorded measurement is somewhere between 18 and 22.","N"),
    case("scope-other","The migration succeeded.","The migration failed.","N",evidence_scope="r6"),
    case("reported-claim","The new cache is consistent.","Someone told me the cache is consistent; I did not verify it.","N",role="reported"),
]
ARMS=("original","guarded")
HEADER={
    "context": 8192,
    "duckdb": "1.4.3",
    "max_calls": 22,
    "max_output": 8,
    "max_prompt": 4096,
    "model": "phi4-mini-q4",
    "protocol": "insufficient-evidence-v1",
    "repo": "bartowski/microsoft_Phi-4-mini-instruct-GGUF",
    "revision": "7ff82c2aaa4dde30121698a973765f39be5288c0",
    "runtime": "b12849",
    "runtime_sha": "be7fb87c97c3319aa0736ce66cce2b42d517ae436f9fe5cd241cc6925bc3e4c7",
    "seed": 7,
    "threads": 4,
    "weight_bytes": 2491874688,
    "weight_sha": "01999f17c39cc3074afae5e9c539bc82d45f2dd7faa3917c66cbef76fce8c0c2"
}
HEADER["fixture_sha"]="0599271f54720040b995087a5c17dad95c85179ebb8943418b050b48e39a9da2"
if sha(wire(CASES))!=HEADER["fixture_sha"]:
    raise ValueError("frozen fixture identity")
ORIGINAL=SYSTEM+" Choose S support, C contradiction, N neutral, or X abstain."
GUARDED=SYSTEM+(" Before choosing support or contradiction, check whether the "
    "evidence actually establishes either conclusion. If neither conclusion "
    "follows from the evidence, including incomplete, conditional or ambiguous "
    "observations, choose N neutral, not C. Choose S support, C contradiction, "
    "N neutral, or X abstain.")

transport_ok=partial(cpu_transport_ok,model=HEADER["model"])

def eligible(c):
    return c["claim_scope"]==c["evidence_scope"] and c["role"]=="independent"

def paired_roster(cases,header,original,guarded,eligible):
    return [relation_request(c,arm,original if arm=="original" else guarded,"SCNX",header)
            for i,c in enumerate(cases) for arm in ARMS[i%2:]+ARMS[:i%2]
            if arm=="original" or eligible(c)]

roster=partial(paired_roster,CASES,HEADER,ORIGINAL,GUARDED,eligible)

def output_ok(row):
    return transport_ok(row) and row["finish"]=="stop" and row["raw"] in ("S","C","N","X")

def response(row,alphabet):
    return row["raw"] if row and output_ok(row) and row["raw"] in alphabet else None

def paired_summary(rows,*,cases,eligible,response,roster):
    by={(r["case"],r["arm"]):r for r in rows}
    original,guarded={},{}
    residual=[c for c in cases if eligible(c)]
    for c in cases:
        k=c["id"]
        original[k]=response(by.get((k,"original")),("S","C","N"))
        guarded[k]=response(by.get((k,"guarded")),("S","C","N")) if eligible(c) else "N"
    matched={"cases":len(residual),
             "original_correct":sum(original[c["id"]]==c["gold"] for c in residual),
             "guarded_correct":sum(guarded[c["id"]]==c["gold"] for c in residual),
             "both_correct":sum(original[c["id"]]==guarded[c["id"]]==c["gold"] for c in residual),
             "original_only":sum(original[c["id"]]==c["gold"]!=guarded[c["id"]] for c in residual),
             "guarded_only":sum(guarded[c["id"]]==c["gold"]!=original[c["id"]] for c in residual)}
    return dict(original=score_cases(cases,original,[r for r in rows if r["arm"]=="original"]),
                guarded=score_cases(cases,guarded,[r for r in rows if r["arm"]=="guarded"]),
                matched=matched,deterministic_exclusions=[c["id"] for c in cases if not eligible(c)],
                planned_calls=len(roster()),observed_calls=len(rows))

summarize=partial(paired_summary,cases=CASES,eligible=eligible,response=response,roster=roster)

verify=partial(verify_protocol,header=HEADER,roster=roster,summarize=summarize,output_ok=output_ok)
run=partial(run_protocol,header=HEADER,roster=roster,summarize=summarize,output_ok=output_ok)

if __name__=="__main__":
    if sys.argv[1:]==["run"]:raise SystemExit(run())
    if sys.argv[1:]!=["verify"]:raise SystemExit("run or verify")
    r=verify(sys.stdin.buffer.read(MAX_RECEIPT+1))
    print(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    raise SystemExit(0 if r["status"]=="COMPLETE" else 2)
