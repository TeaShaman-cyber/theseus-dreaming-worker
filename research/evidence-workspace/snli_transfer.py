"""Matched public SNLI relation transfer; not evidence authentication."""
from functools import partial
import json
from pathlib import Path
import sys
from pilot import MAX_RECEIPT, sha, wire, transport_ok as cpu_transport_ok
from relation_specialization import case, verify_protocol, run_protocol
from insufficient import ORIGINAL, GUARDED, paired_roster, paired_summary

HEADER={
    "context": 8192,
    "duckdb": "1.4.3",
    "max_calls": 60,
    "max_output": 8,
    "max_prompt": 4096,
    "model": "phi4-mini-q4",
    "protocol": "snli-transfer-v1",
    "repo": "bartowski/microsoft_Phi-4-mini-instruct-GGUF",
    "revision": "7ff82c2aaa4dde30121698a973765f39be5288c0",
    "runtime": "b12849",
    "runtime_sha": "be7fb87c97c3319aa0736ce66cce2b42d517ae436f9fe5cd241cc6925bc3e4c7",
    "seed": 7,
    "threads": 4,
    "weight_bytes": 2491874688,
    "weight_sha": "01999f17c39cc3074afae5e9c539bc82d45f2dd7faa3917c66cbef76fce8c0c2",
    "dataset_sha": "4696deda851c4d2385f26b58f2e13f9ed9f08ea7b42a3f4c2b97a9d08448878c",
    "sample_sha": "33719dab7922855345fa90526441c1828358ce692f1d3fcd1e1a54d02857a1a2"
}
SAMPLE=(Path(__file__).parent/"snli"/"sample.json").read_bytes()
if sha(SAMPLE)!=HEADER["sample_sha"]:
    raise ValueError("frozen sample identity")
LABELS={0:"S",1:"N",2:"C"}
CASES=[case(f"snli-{r['row']}",r["hypothesis"],r["premise"],LABELS[r["label"]])
       for r in json.loads(SAMPLE)]
HEADER["fixture_sha"]="ac667ddba34df8d472c8cc99ec9523241e8b5ad98641ab5450db01a9708c46b1"
if sha(wire(CASES))!=HEADER["fixture_sha"]:
    raise ValueError("frozen fixture identity")
FRAMING=("For this textual inference task assume the evidence sentence is true. "
         "Judge whether the claim follows, contradicts it, or neither. "
         "Scope and role are synthetic metadata; do not infer real source authority. ")
def eligible(_):
    return True

def output_ok(row):
    return cpu_transport_ok(row,model=HEADER["model"]) and row["finish"]=="stop" and row["raw"] in ("S","C","N","X")

def response(row,alphabet):
    return row["raw"] if row and output_ok(row) and row["raw"] in alphabet else None

roster=partial(paired_roster,CASES,HEADER,FRAMING+ORIGINAL,FRAMING+GUARDED,eligible)
summarize=partial(paired_summary,cases=CASES,eligible=eligible,response=response,roster=roster)
verify=partial(verify_protocol,header=HEADER,roster=roster,summarize=summarize,output_ok=output_ok)
run=partial(run_protocol,header=HEADER,roster=roster,summarize=summarize,output_ok=output_ok)

if __name__=="__main__":
    if sys.argv[1:]==["run"]:raise SystemExit(run())
    if sys.argv[1:]!=["verify"]:raise SystemExit("run or verify")
    r=verify(sys.stdin.buffer.read(MAX_RECEIPT+1))
    print(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    raise SystemExit(0 if r["status"]=="COMPLETE" else 2)
