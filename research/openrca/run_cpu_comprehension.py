"""Hosted CPU-only generation, independently replayable JSONL receipt."""
import argparse
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time
from importlib.metadata import version

from cpu_comprehension import (
    MODEL, REVISION, MODEL_FILES, VERSIONS, MAX_NEW, MAX_PROMPT, MAX_RECEIPT_BYTES, ROOT,
    file_sha, fixtures, requests, summarize, validate_row, verify_receipt,
)


def source_sha():
    repo = ROOT.parent.parent
    actual = subprocess.check_output(["/usr/bin/git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    if actual != os.environ["GITHUB_SHA"]:
        raise ValueError("wrong source checkout")
    if subprocess.check_output(["/usr/bin/git", "-C", str(repo), "status", "--porcelain"], text=True):
        raise ValueError("dirty source checkout")
    return actual


def load_cpu():
    if (os.environ.get("GITHUB_ACTIONS"), os.environ.get("RUNNER_ENVIRONMENT")) != ("true", "github-hosted"):
        raise ValueError("hosted GitHub runner only; no persistent model cache")
    temp = Path(os.environ["RUNNER_TEMP"]).resolve()
    out = Path(os.environ["RECEIPT_DIR"]).resolve()
    hf = Path(os.environ["HF_HOME"]).resolve()
    if not out.is_relative_to(temp) or not hf.is_relative_to(temp) or out == hf or out.is_relative_to(hf) or hf.is_relative_to(out):
        raise ValueError("runner-temp isolation")
    revision = source_sha()
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer

    versions = {n: version(n) for n in VERSIONS}
    if versions != VERSIONS:
        raise ValueError("unexpected runtime versions")
    torch.set_num_threads(4)
    torch.manual_seed(7)
    snapshot = Path(snapshot_download(MODEL, revision=REVISION, allow_patterns=list(MODEL_FILES)))
    if snapshot.name != REVISION or not snapshot.resolve().is_relative_to(hf):
        raise ValueError("model snapshot identity")
    actual = {name: file_sha(snapshot / name) for name in MODEL_FILES}
    if actual != MODEL_FILES:
        raise ValueError("model file digest mismatch")
    tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(snapshot, local_files_only=True, trust_remote_code=False,
                                                use_safetensors=True, dtype=torch.float32).eval()
    return torch, tokenizer, model, out, revision, versions, actual


def run():
    started = time.monotonic()
    torch, tokenizer, model, out, revision, versions, actual = load_cpu()
    cases = fixtures()
    roster = requests(cases)
    eos = model.generation_config.eos_token_id
    eos = set(eos if isinstance(eos, list) else [eos])
    # Preflight the complete roster before the first forward pass.
    inputs = []
    for req in roster:
        text = tokenizer.apply_chat_template(req["messages"], tokenize=False, add_generation_prompt=True)
        ids = tokenizer.encode(text, add_special_tokens=False)
        if not 1 <= len(ids) <= MAX_PROMPT:
            raise ValueError("prompt token bound")
        inputs.append(ids)
    rows = []
    with (out / "receipt.jsonl").open("x", encoding="utf-8") as f:
        def emit(record):
            f.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
            f.flush()

        emit(dict(kind="header", model=MODEL, revision=REVISION, files=actual,
                  source_sha=revision, fixture_sha256=file_sha(ROOT / "comprehension-fixtures.json"),
                  system_sha256=file_sha(ROOT / "comprehension-system.txt"),
                  max_new_tokens=MAX_NEW, max_prompt_tokens=MAX_PROMPT,
                  versions=versions,
                  device="cpu", dtype="float32", seed=7, threads=4,
                  run_id=os.environ["GITHUB_RUN_ID"], run_attempt=os.environ["GITHUB_RUN_ATTEMPT"]))
        with torch.inference_mode():
            for req, ids in zip(roster, inputs, strict=True):
                begin = time.monotonic()
                generated = model.generate(input_ids=torch.tensor([ids], dtype=torch.long),
                                           attention_mask=torch.ones((1, len(ids)), dtype=torch.long),
                                           max_new_tokens=MAX_NEW, do_sample=False,
                                           temperature=None, top_p=None, top_k=None)
                new = generated[0, len(ids):].tolist()
                finish = "stop" if new and new[-1] in eos else "length"
                row = dict(kind="attempt", id=req["id"], arm=req["arm"],
                           request_sha256=req["request_sha256"], prompt_tokens=len(ids),
                           completion_tokens=len(new), finish=finish,
                           raw=tokenizer.decode(new, skip_special_tokens=True),
                           seconds=time.monotonic()-begin)
                validate_row(req, row)
                emit(row)
                rows.append(row)
                print(req["id"], req["arm"], finish, len(new), flush=True)
        source_sha()
        emit(dict(kind="summary", result=summarize(cases, rows), seconds=time.monotonic()-started,
                  peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true", help="read bounded receipt bytes from stdin")
    args = parser.parse_args()
    if args.verify:
        result = verify_receipt(sys.stdin.buffer.read(MAX_RECEIPT_BYTES + 1))
        print(json.dumps(result, indent=2, allow_nan=False))
        raise SystemExit(0 if result["status"] == "COMPLETE" else 2)
    run()
