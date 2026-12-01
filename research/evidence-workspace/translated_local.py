"""Frozen Azure translations: local encoder and hosted Hindsight diagnostics."""
from functools import partial
import json
import sys
import nli_encoder as enc
import hindsight_sufficiency as hs
from azure_translation import ARCHIVE, RUSSIAN, variant, translations
from pilot import strict_load

TRANSLATION_SHA="3bd6a167341e9efbcddc612d746ed36af6c23494464eec8affe95b8908bdab43"
data=(ARCHIVE/"translation.json").read_bytes()
if enc.digest(data)!=TRANSLATION_SHA:
    raise ValueError("translation identity")
mapping=translations(strict_load(data))
CASES=[variant(c,"azure",mapping) for c in RUSSIAN]
FIXTURE_SHA="a277573b619efe20cb64e5bf8988489538d0180f1b0f3e25f0849f406efe7908"

def protocol_header(base,name):
    if enc.digest(enc.wire(CASES))!=FIXTURE_SHA:
        raise ValueError("fixture identity")
    return dict(base(),protocol=name,fixture_sha=FIXTURE_SHA,translation_sha=TRANSLATION_SHA,max_calls=18)

encoder_header=partial(protocol_header,enc.header,"translated-encoder-v1")
encoder_summary=partial(enc.score,cases=CASES,suites=("all",))
encoder_verify=partial(enc.verify_protocol,cases=CASES,protocol_header=encoder_header,summarize=encoder_summary)

hs_header=partial(protocol_header,hs.header,"translated-hindsight-v1")

def hs_order():
    return [(c,"joint") for c in CASES]

def hs_summary(rows):
    if type(rows) is not list or len(rows)>len(CASES):
        raise ValueError("row bound")
    pairs={c["id"]:hs.answers(c,"joint",r) for c,r in zip(CASES,rows)}
    return dict(hs.metrics(CASES,pairs),input_tokens=sum(r["response"]["usage"]["input_tokens"] for r in rows),
                latency_ns=sum(r["latency_ns"] for r in rows))

hs_verify=partial(hs.verify_protocol,protocol_header=hs_header,order=hs_order,summarize=hs_summary)

if __name__=="__main__":
    if sys.argv[1:]==["encoder-run"]:
        enc.run_protocol(cases=CASES,protocol_header=encoder_header,summarize=encoder_summary,verifier=encoder_verify)
    elif sys.argv[1:]==["run"]:
        hs.run_protocol(protocol_header=hs_header,order=hs_order,summarize=hs_summary)
    elif sys.argv[1:] in (["encoder-verify"],["verify"]):
        verifier=encoder_verify if sys.argv[1]=="encoder-verify" else hs_verify
        result=verifier(sys.stdin.buffer.read(1024*1024+1))
        print(json.dumps(result,indent=2,sort_keys=True))
        raise SystemExit(0 if result["status"]=="COMPLETE" else 2)
    else:
        raise SystemExit("encoder-run, encoder-verify, run or verify")
