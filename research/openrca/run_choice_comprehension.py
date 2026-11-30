"""Execute fixed choice diagnostics only on the existing hosted CPU runtime."""
import argparse
import json
import os
import resource
import sys
import time
from choice_comprehension import LABELS, roster, roster_sha, summarize, validate_row, verify_receipt
from cpu_comprehension import MODEL, REVISION, ROOT, MAX_PROMPT, MAX_RECEIPT_BYTES, file_sha
from run_cpu_comprehension import load_cpu, source_sha


def encode_choices(tokenizer, messages):
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    ids = tokenizer.encode(prompt, add_special_tokens=False)
    candidates = []
    for label in LABELS:
        extended = tokenizer.encode(prompt+label, add_special_tokens=False)
        if extended[:-1] != ids or len(extended) != len(ids)+1:
            raise ValueError("choice is not one continuation token")
        candidates.append(extended[-1])
    if len(set(candidates)) != 3 or not 1 <= len(ids) <= MAX_PROMPT:
        raise ValueError("token identity/bound")
    return ids, candidates


def run():
    started = time.monotonic()
    requests = roster()
    torch, tokenizer, model, out, revision, versions, actual = load_cpu()
    inputs = [encode_choices(tokenizer, r["messages"]) for r in requests]
    rows = []
    with (out/"receipt.jsonl").open("x", encoding="utf-8") as f:
        def emit(record):
            f.write(json.dumps(record, ensure_ascii=False, allow_nan=False)+"\n")
            f.flush()

        emit(dict(kind="header", protocol="single-token-choice-v1", model=MODEL, revision=REVISION,
                  files=actual, versions=versions, source_sha=revision, device="cpu",dtype="float32",
                  seed=7,threads=4,max_prompt_tokens=MAX_PROMPT,forward_limit=144,
                  fixture_sha256=file_sha(ROOT/"comprehension-fixtures.json"), roster_sha256=roster_sha(),
                  run_id=os.environ["GITHUB_RUN_ID"],run_attempt=os.environ["GITHUB_RUN_ATTEMPT"]))
        with torch.inference_mode():
            for req,(ids,candidates) in zip(requests,inputs,strict=True):
                begin = time.monotonic()
                logits = model(input_ids=torch.tensor([ids],dtype=torch.long)).logits[0,-1,candidates].float().tolist()
                row = dict(kind="attempt",request_sha256=req["request_sha256"], prompt_tokens=len(ids),
                           candidate_tokens=candidates,logits=logits,seconds=time.monotonic()-begin)
                validate_row(req,row)
                emit(row)
                rows.append(row)
        source_sha()
        emit(dict(kind="summary",result=summarize(rows),seconds=time.monotonic()-started,
                  peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    if args.verify:
        result=verify_receipt(sys.stdin.buffer.read(MAX_RECEIPT_BYTES+1))
        print(json.dumps(result,indent=2,allow_nan=False))
        raise SystemExit(0 if result["status"]=="COMPLETE" else 2)
    run()
