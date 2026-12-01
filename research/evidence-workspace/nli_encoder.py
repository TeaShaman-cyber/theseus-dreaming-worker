"""Research-only local three-class NLI encoder; scores are not source truth."""
from collections import Counter
import hashlib
import json
import math
import os
import stat
from pathlib import Path
import subprocess
import sys
import time

from pilot import strict_load
from relation_specialization import CASES as RELATION
from insufficient import CASES as INSUFFICIENT
from snli_transfer import CASES as SNLI

ROOT=Path(__file__).resolve().parent
LABELS=("C","S","N")
REVISION="a150876415327c80daeff35ca6f68f5ed8cf5c24"
MODEL="cross-encoder/nli-deberta-v3-xsmall"
FILES={
    "model.onnx":"21b14751a95520953bfcc607ceeb617de7cbeaeb6d60f4c8966716c743985337",
    "config.json":"8d9f07bf7ba54a6fc3b1962483056f94c39dcf188db4cf61843e1c88f94b2342",
    "tokenizer.json":"5124ef2ead1a10a717703bc436de7f353da76d6340e4587719b42b1693707964",
    "tokenizer_config.json":"f3eecd07c370ef0bf7dd3780d3cd68cf9c8b00c267e21a208ddcd8f82bfec1a6",
    "special_tokens_map.json":"ed7c099c988dbb414b18a6980d20cb57b91b7cd119f6f6941eb364b0e892e712",
}
MAX_LENGTH=512
VOCAB=128100


def wire(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def cases():
    result=[]
    for suite,items in (("snli",SNLI),("relation",RELATION),("insufficient",INSUFFICIENT)):
        for c in items:
            result.append(dict(id=suite+"/"+c["id"],suite=suite,
                               premise=c["evidence"],hypothesis=c["claim"],gold=c["gold"],
                               eligible=(suite=="snli" or (c["claim_scope"]==c["evidence_scope"]
                                         and c["role"]=="independent"))))
    return result


CASES=cases()


def pair_digest(c):
    return digest(wire([c["premise"],c["hypothesis"]]))


def classify(logits):
    if (type(logits) is not list or len(logits)!=3 or
            any(type(x) not in (int,float) or not math.isfinite(x) for x in logits)):
        raise ValueError("invalid logits")
    best=max(logits)
    return LABELS[logits.index(best)] if logits.count(best)==1 else None


def overlay(c,prediction):
    return prediction if c["eligible"] else "N"


def validate_tokens(row):
    ids,mask,types=(row[k] for k in ("ids","mask","types"))
    if (any(type(x) is not list for x in (ids,mask,types)) or
            not 5<=len(ids)<=MAX_LENGTH or len(ids)!=len(mask) or len(ids)!=len(types)):
        raise ValueError("token shape")
    if any(type(x) is not int or not 0<=x<VOCAB for x in ids):
        raise ValueError("token identity")
    if any(type(x) is not int or x!=1 for x in mask):
        raise ValueError("attention mask")
    if any(type(x) is not int or x not in (0,1) for x in types):
        raise ValueError("type ids")
    if ids[0]!=1 or ids[-1]!=2 or ids.count(1)!=1 or ids.count(2)!=2:
        raise ValueError("pair template")
    boundary=ids.index(2)
    if not 2<=boundary<len(ids)-2 or types!=[0]*(boundary+1)+[1]*(len(ids)-boundary-1):
        raise ValueError("pair direction")


def validate_rows(rows, cases=None):
    cases=CASES if cases is None else cases
    if type(rows) is not list or len(rows)>len(cases):
        raise ValueError("row bound")
    for row,c in zip(rows,cases):
        if set(row)!={"case","pair_sha","logits","ids","mask","types","latency_ns"}:
            raise ValueError("row shape")
        if row["case"]!=c["id"] or row["pair_sha"]!=pair_digest(c):
            raise ValueError("pair identity")
        classify(row["logits"])
        validate_tokens(row)
        if type(row["latency_ns"]) is not int or row["latency_ns"]<0:
            raise ValueError("latency")
    return len(rows)==len(cases)


def score(rows, cases=None, suites=("all","snli","relation","insufficient")):
    cases=CASES if cases is None else cases
    validate_rows(rows,cases)
    indexed={r["case"]:r for r in rows}
    out={}
    for suite in suites:
        selected=[c for c in cases if suite=="all" or c["suite"]==suite]
        result={}
        for arm in ("raw","eligible"):
            counts=Counter()
            for c in selected:
                if c["id"] not in indexed:
                    pred=None
                else:
                    pred=classify(indexed[c["id"]]["logits"])
                    if arm=="eligible":
                        pred=overlay(c,pred)
                counts[c["gold"],pred or "X"]+=1
            result[arm]=dict(correct=sum(counts[g,g] for g in LABELS),
                             cases=len(selected),unresolved=sum(counts[g,"X"] for g in LABELS),
                             contradiction_recall_count=counts["C","C"],
                             false_nonneutral=counts["N","S"]+counts["N","C"],
                             confusion={g:{p:counts[g,p] for p in (*LABELS,"X")} for g in LABELS})
        result["observed"]=sum(c["id"] in indexed for c in selected)
        result["tokens"]=sum(len(indexed[c["id"]]["ids"]) for c in selected if c["id"] in indexed)
        result["latency_ns"]=sum(indexed[c["id"]]["latency_ns"] for c in selected if c["id"] in indexed)
        out[suite]=result
    return out


FIXTURE_SHA="d2a5fe8055d38aeb1108fe8f27a7fd888bd63344fb736662b5ed9ca84c3c3141"
REQUIREMENTS_SHA="73e8ef7935af7ae522d5ecb77df0c422d161b8a3d9d8c6ff6c3613b5af897da8"


def header():
    if digest(wire(CASES))!=FIXTURE_SHA or digest((ROOT/"nli-encoder-requirements.txt").read_bytes())!=REQUIREMENTS_SHA:
        raise ValueError("frozen fixture or requirements identity")
    return dict(kind="header",protocol="nli-encoder-v1",model=MODEL,revision=REVISION,
                files=FILES,fixture_sha=FIXTURE_SHA,labels=list(LABELS),
                requirements_sha=REQUIREMENTS_SHA,
                threads=2,max_length=MAX_LENGTH,max_calls=54)


def verify_protocol(data, *, cases, protocol_header, summarize):
    if len(data)>1024*1024:
        raise ValueError("receipt bound")
    h,*lines=[strict_load(line) for line in data.splitlines()]
    source=h.pop("source_sha",None)
    init=h.pop("init_ns",None)
    rss=h.pop("peak_rss_kib",None)
    if (wire(h)!=wire(protocol_header()) or type(source) is not str or len(source)!=40 or
            any(c not in "0123456789abcdef" for c in source) or
            type(init) is not int or init<0 or type(rss) is not int or rss<=0):
        raise ValueError("header identity")
    final=lines.pop() if lines and lines[-1].get("kind")=="summary" else None
    complete=validate_rows(lines,cases)
    result=summarize(lines)
    if final is not None and wire(final)!=wire({"kind":"summary","result":result}):
        raise ValueError("summary mismatch")
    return dict(status="COMPLETE" if complete and final else "PARTIAL",source_sha=source,
                init_ns=init,peak_rss_kib=rss,result=result)


def verify(data):
    return verify_protocol(data,cases=CASES,protocol_header=header,summarize=score)

def scratch():
    root=Path.cwd().resolve()
    mode=root.stat()
    home=Path.home().resolve()
    owner=home.stat()
    if owner.st_uid!=os.getuid() or stat.S_IMODE(owner.st_mode)&0o022:
        raise ValueError("private parent required")
    if (root.parent!=home or not root.name.startswith(".dw166-")
            or mode.st_uid!=os.getuid() or stat.S_IMODE(mode.st_mode)!=0o700):
        raise ValueError("private research scratch required")
    model=root/"model"
    if model.is_symlink() or not model.is_dir():
        raise ValueError("model directory")
    for path in [*(model/name for name in FILES),root/"receipt.jsonl",root/"receipt.jsonl.partial"]:
        if path.is_symlink():
            raise ValueError("symlink not allowed")
    return root


def run_protocol(*, cases, protocol_header, summarize, verifier):
    import resource
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    start=time.perf_counter_ns()
    scratch()
    model_dir=Path('model')
    output=Path('receipt.jsonl')
    for name,expected in FILES.items():
        p=model_dir/name
        if not p.is_file() or p.stat().st_size>100_000_000 or digest(p.read_bytes())!=expected:
            raise ValueError("model file identity: "+name)
    if (model_dir/"model.onnx").stat().st_size!=87377068:
        raise ValueError("model size")
    config=json.loads((model_dir/"config.json").read_bytes())
    if config["id2label"]!={"0":"contradiction","1":"entailment","2":"neutral"}:
        raise ValueError("output label map")
    tok=Tokenizer.from_file(str(model_dir/"tokenizer.json"))
    tok.no_truncation()
    tok.no_padding()
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=2
    opts.inter_op_num_threads=1
    opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    session=ort.InferenceSession(str(model_dir/"model.onnx"),sess_options=opts,
                                 providers=["CPUExecutionProvider"])
    session.disable_fallback()
    inputs={i.name:i.type for i in session.get_inputs()}
    if inputs not in ({"input_ids":"tensor(int64)","attention_mask":"tensor(int64)"},
                      {"input_ids":"tensor(int64)","attention_mask":"tensor(int64)","token_type_ids":"tensor(int64)"}):
        raise ValueError("model input signature")
    if session.get_providers()!=["CPUExecutionProvider"] or len(session.get_outputs())!=1:
        raise ValueError("model execution signature")
    init=time.perf_counter_ns()-start
    source=subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()
    if subprocess.check_output(["git","-C",str(ROOT),"status","--porcelain"],text=True):
        raise ValueError("dirty research source")
    rows=[]
    # Write each completed forward pass as a recoverable partial journal.
    journal=Path(str(output)+".partial")
    with journal.open("xb") as f:
        f.write(wire(dict(**protocol_header(),source_sha=source,init_ns=init,
                          peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))+b"\n")
        for c in cases:
            t=time.perf_counter_ns()
            encoded=tok.encode(c["premise"],c["hypothesis"])
            left=tok.encode(c["premise"],add_special_tokens=False).ids
            right=tok.encode(c["hypothesis"],add_special_tokens=False).ids
            if encoded.ids!=[1]+left+[2]+right+[2]:
                raise ValueError("pair tokenization parity")
            row=dict(case=c["id"],pair_sha=pair_digest(c),ids=encoded.ids,
                     mask=encoded.attention_mask,types=encoded.type_ids)
            validate_tokens(row)
            values={"input_ids":encoded.ids,"attention_mask":encoded.attention_mask,
                    "token_type_ids":encoded.type_ids}
            logits=session.run(None,{k:np.asarray([values[k]],dtype=np.int64) for k in inputs})[0]
            if logits.shape!=(1,3):
                raise ValueError("logit shape")
            row.update(logits=logits[0].tolist(),latency_ns=time.perf_counter_ns()-t)
            classify(row["logits"])
            rows.append(row)
            f.write(wire(row)+b"\n")
            f.flush()
    h=dict(**protocol_header(),source_sha=source,init_ns=init,
           peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    with Path(output).open("xb") as f:
        for record in [h,*rows,dict(kind="summary",result=summarize(rows))]:
            f.write(wire(record)+b"\n")
    verified=verifier(Path(output).read_bytes())
    if verified["status"]!="COMPLETE":
        raise ValueError("incomplete result")


def run():
    run_protocol(cases=CASES,protocol_header=header,summarize=score,verifier=verify)


if __name__=="__main__":
    if sys.argv[1:]==["run"]:
        run()
    elif sys.argv[1:]==["verify"]:
        result=verify(sys.stdin.buffer.read(1024*1024+1))
        print(json.dumps(result,indent=2,sort_keys=True))
        raise SystemExit(0 if result["status"]=="COMPLETE" else 2)
    else:
        raise SystemExit("run (private scratch cwd) or verify")
