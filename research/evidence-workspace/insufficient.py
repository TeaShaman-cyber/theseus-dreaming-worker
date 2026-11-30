"""Prospective insufficiency-first relation classification control."""
import json
import os
from pathlib import Path
import sys
from pilot import (MAX_RECEIPT, call_model, local_request,
                   sha, source_sha, strict_load, transport_ok, validate_attempt, wire)

from relation_specialization import case, SYSTEM

CASES=[
    case("backup-restored","The backup is readable.","I opened the backup and read every stored record without an error.","S"),
    case("backup-corrupt","The backup is readable.","Reading the backup failed because its contents were corrupt.","C"),
    case("backup-listed","The backup is readable.","The backup appears in the inventory; nobody has attempted to open it.","N"),
    case("test-complete","The check finished successfully.","The check terminated with exit status zero after executing every required assertion.","S"),
    case("test-failed","The check finished successfully.","The check exited with status one after an assertion failed.","C"),
    case("test-started","The check finished successfully.","The check was started and was still running when I left.","N"),
    case("approval-granted","The reviewer approved the change.","The reviewer explicitly gave approval to this change.","S"),
    case("approval-refused","The reviewer approved the change.","The reviewer explicitly refused to approve this change.","C"),
    case("approval-conditional","The reviewer approved the change.","The reviewer said they would approve if the outstanding issue were fixed.","N"),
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
HEADER["fixture_sha"]=sha(wire(CASES))
ORIGINAL=SYSTEM+" Choose S support, C contradiction, N neutral, or X abstain."
GUARDED=SYSTEM+(" Before choosing support or contradiction, check whether the "
    "evidence actually establishes either conclusion. If neither conclusion "
    "follows from the evidence, including incomplete, conditional or ambiguous "
    "observations, choose N neutral, not C. Choose S support, C contradiction, "
    "N neutral, or X abstain.")

def eligible(c):
    return c["claim_scope"]==c["evidence_scope"] and c["role"]=="independent"

def roster():
    requests=[]
    for i,c in enumerate(CASES):
        for arm in ARMS[i%2:]+ARMS[:i%2]:
            if arm=="guarded" and not eligible(c):
                continue
            packet={k:v for k,v in c.items() if k not in ("id","gold")}
            payload=dict(model=HEADER["model"],messages=[
                dict(role="system",content=ORIGINAL if arm=="original" else GUARDED),
                dict(role="user",content=wire(packet).decode())],
                temperature=0,seed=7,max_tokens=8,stream=False,cache_prompt=False,
                grammar="root ::= [SCNX]")
            requests.append(dict(case=c["id"],arm=arm,step=0,payload=payload))
    return requests

def output_ok(row):
    return transport_ok(row) and row["finish"]=="stop" and row["raw"] in ("S","C","N","X")

def response(row,alphabet):
    if row and transport_ok(row) and row["finish"]=="stop" and row["raw"] in alphabet:
        return row["raw"]
    return None

def score(predictions,rows,conflicts=0):
    gold={c["id"]:c["gold"] for c in CASES}
    out=dict(calls=len(rows),correct=0,unresolved=0,contradiction_recall_count=0,
             false_nonneutral=0,conflicts=conflicts,predictions=predictions)
    for k,g in gold.items():
        p=predictions.get(k)
        out["correct"]+=p==g
        out["unresolved"]+=p is None
        out["contradiction_recall_count"]+=g=="C" and p=="C"
        out["false_nonneutral"]+=g=="N" and p in ("S","C")
    for field in ("prompt_tokens","output_tokens","total_tokens"):
        out[field]=sum(r[field] for r in rows) if all(r[field] is not None for r in rows) else None
    out["latency_ms"]=sum(r["latency_ms"] for r in rows)
    return out

def summarize(rows):
    by={(r["case"],r["arm"]):r for r in rows}
    original,guarded={},{}
    residual=[c for c in CASES if eligible(c)]
    for c in CASES:
        k=c["id"]
        original[k]=response(by.get((k,"original")),("S","C","N"))
        guarded[k]=response(by.get((k,"guarded")),("S","C","N")) if eligible(c) else "N"
    matched={"cases":len(residual),
             "original_correct":sum(original[c["id"]]==c["gold"] for c in residual),
             "guarded_correct":sum(guarded[c["id"]]==c["gold"] for c in residual),
             "both_correct":sum(original[c["id"]]==guarded[c["id"]]==c["gold"] for c in residual),
             "original_only":sum(original[c["id"]]==c["gold"]!=guarded[c["id"]] for c in residual),
             "guarded_only":sum(guarded[c["id"]]==c["gold"]!=original[c["id"]] for c in residual)}
    return dict(original=score(original,[r for r in rows if r["arm"]=="original"]),
                guarded=score(guarded,[r for r in rows if r["arm"]=="guarded"]),
                matched=matched,deterministic_exclusions=[c["id"] for c in CASES if not eligible(c)],
                planned_calls=len(roster()),observed_calls=len(rows))

def verify(data):
    if len(data)>MAX_RECEIPT:raise ValueError("receipt bound")
    lines=[strict_load(x) for x in data.splitlines()]
    if not lines or lines[0].get("kind")!="header":raise ValueError("header")
    h=lines.pop(0)
    if any(wire(h.get(k))!=wire(v) for k,v in HEADER.items()):raise ValueError("header pins")
    source=h.get("source_sha")
    if not isinstance(source,str) or len(source)!=40 or any(c not in "0123456789abcdef" for c in source):raise ValueError("source sha")
    for k in ("run_id","run_attempt"):
        if not isinstance(h.get(k),str) or not h[k].isascii() or not h[k].isdigit():raise ValueError(k)
    final=lines.pop() if lines and lines[-1].get("kind")=="summary" else None
    requests=roster()
    if len(lines)>len(requests):raise ValueError("extra attempts")
    for i,(req,row) in enumerate(zip(requests,lines)):
        validate_attempt(req,row)
        if not transport_ok(row) and i!=len(lines)-1:raise ValueError("attempt after failure")
    result=summarize(lines)
    if final is not None and wire(final["result"])!=wire(result):raise ValueError("summary mismatch")
    complete=final is not None and len(lines)==len(requests) and all(output_ok(r) for r in lines)
    return dict(status="COMPLETE" if complete else "PARTIAL",source_sha=source,result=result)

def run():
    if (os.environ.get("GITHUB_ACTIONS"),os.environ.get("RUNNER_ENVIRONMENT"))!=("true","github-hosted"):
        raise ValueError("hosted-only")
    out=Path(os.environ["RECEIPT_DIR"]).resolve()
    if not out.is_relative_to(Path(os.environ["RUNNER_TEMP"]).resolve()) or out!=Path.cwd().resolve():
        raise ValueError("receipt isolation")
    h=source_sha()
    status,models=local_request("/v1/models")
    if status!=200 or not any(m["id"]==HEADER["model"] for m in models["data"]):raise ValueError("model identity")
    rows=[]
    with Path("receipt.jsonl").open("xb") as f:
        def emit(obj):
            f.write(wire(obj)+b"\n")
            f.flush()
        emit(dict(kind="header",**HEADER,source_sha=h,run_id=os.environ["GITHUB_RUN_ID"],
                  run_attempt=os.environ["GITHUB_RUN_ATTEMPT"]))
        for req in roster():
            if source_sha()!=h:raise ValueError("source changed")
            row=call_model(req)
            validate_attempt(req,row)
            emit(row)
            rows.append(row)
            print(req["case"],req["arm"],row["raw"],row["error"],flush=True)
            if not transport_ok(row):break
        source_sha()
        emit(dict(kind="summary",result=summarize(rows)))
    return 0 if len(rows)==len(roster()) and all(output_ok(r) for r in rows) else 2

if __name__=="__main__":
    if sys.argv[1:]==["run"]:raise SystemExit(run())
    if sys.argv[1:]!=["verify"]:raise SystemExit("run or verify")
    r=verify(sys.stdin.buffer.read(MAX_RECEIPT+1))
    print(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    raise SystemExit(0 if r["status"]=="COMPLETE" else 2)
