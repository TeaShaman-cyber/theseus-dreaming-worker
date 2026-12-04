"""Explicit author annotations, not an automatic semantic extractor."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"20261204-fresh-public-refresh"


def build():
    sources=json.loads((OLD/"sources.json").read_bytes())
    rows=[]
    def add(source,subject,prop,value,quote,role="reported"):
        r=sources[source]
        i=r["text"].index(quote)
        rows.append(dict(source=source,key=[subject,prop,role],value=value,
            source_sha=r["text_sha256"],span=[i,i+len(quote)],quote=quote))

    for source in ("r04-result","r04-merged"):
        add(source,"r04","criterion","NOT_SUPPORTED","criterion NOT_SUPPORTED")
    add("r04-result","r04","measurements","bandpass H1 .036895 6/12; L1 .026624 3/12; raw H1 .061224 9/12; L1 .042684 10/12",
        "bandpass db2 event H1 .036895 (6/12 controls below), L1 .026624 (3/12 below); raw H1 .061224 (9/12), L1 .042684 (10/12)")
    add("r04-result","r04","qualification","no inference about GW existence or whole TID","no inference about GW existence or whole TID")
    add("r04-merged","r04","merge","merged PR87 head 4112ae82e253703f78d00090f4f12c10b25228d4",
        "PR #87 merged, exact head 4112ae82e253703f78d00090f4f12c10b25228d4")
    add("r04-merged","r04","review","CI and Codex complete","required CI and Codex completed without unresolved findings")
    add("r04-merged","r04","integration","ancestor verified","Main ancestor verified")
    add("c15-result","c15","measurements","white/t3/ARFIMA/bandpass each 80/80; cascade 0/80",
        "all 80 surrogates pass per white/t3/ARFIMA/bandpass; cascade 0/80")
    add("c15-result","c15","qualification","no calibrated null or p-values","No calibrated null or p-values")
    add("c15-merged","c15","merge","merged PR92 head 021389aca5c0fdeb6b7737ea4a72f2614862a235",
        "PR #92 merged exact head 021389aca5c0fdeb6b7737ea4a72f2614862a235")
    add("c15-merged","c15","review","CI and Codex complete","CI and exact-head Codex completed without findings")
    add("c15-merged","c15","integration","5/5 checksums","Main readback 5/5 checksums")
    add("c15-merged","c15","feasibility","numerical only","Numerical feasibility only")
    add("round5-plan","round5","execution","frozen","Round5 frozen")
    add("round5-result","round5","execution","complete","Round5 complete")
    add("round5-result","round5","verdicts","22/22 correct strict","22/22 custody verified, all correct target verdict and strict")
    add("round5-result","round5","witnesses","20 reproduced","All20 numerical witnesses reproduced within domain")
    add("round5-result","round5","independent_assessment","pending","Alice's independent fifth-round assessment pending")
    add("round5-reconciled","round5","independent_assessment","reconciled","Alice round5 reconciled")
    add("round5-reconciled","round5","agreement","22/22 verdict/shape; different labels","Verdict/shape22/22 agree; finding labels differ")
    add("round5-reconciled","round5","repair_scope","unrestricted minimum two-line claim disproved",
        "AB conditional unit alternative line3 repair zero errors on all1024, disproves unrestricted minimum two-line repair")
    add("round5-reconciled","round5","revision","6ddc2bf176009b40408f796c2aceb9bdba5a0e91","6ddc2bf176009b40408f796c2aceb9bdba5a0e91")
    add("round5-final","round5","revision","8fdb2d0373ac475c3c01752d7df3e6b42e54280d","8fdb2d0373ac475c3c01752d7df3e6b42e54280d")
    add("round5-final","round5","V03","1/1024/1023/0/0","original1 error, restore line2=1024, restore line3=1023, restore both=0, alternative conditional unit line3=0")
    add("round5-final","round5","alternative","not inverse mutation","Alternative repair is NOT inverse mutation relative to frozen baseline")
    add("round5-reconciled","round5","closure_disposition","close-series","Close current math series at round5")
    add("round5-final","round5","closure_disposition","close-series","Existing math series closed")
    for source in ("round5-reconciled","round5-final"):
        add(source,"round5","new_calls_statement","none","no new model calls")
    add("round5-reconciled","round5","release_statement","none","no gate or release")
    add("round5-final","round5","release_statement","none","no new model calls or release")
    add("round5-reconciled","round5","future_direction","general functional review","Owner explicitly corrected project objective: general code reviewer, not mathematical specialist. Close current math series at round5; future benign functional-review/context-acquisition transfer",
        "reported-owner-direction")
    add("round5-final","round5","future_direction","general functional review","Alice report proposes transfer to PR-sized functional review","reported-alice-proposal")
    add("numeric-partial","numeric","status","active","Same invocation still active at checkpoint")
    add("numeric-terminal","numeric","status","terminal timeout","Terminal disposition: controller RuntimeMaxSec=1800 expired, SIGTERM, same invocation")
    add("numeric-partial","numeric","completed","10","10/48 completed")
    add("numeric-terminal","numeric","completed","41","41 complete HTTP200/stop/DONE independently verified")
    add("numeric-terminal","numeric","accounting","48 scheduled;42 admitted;41 complete;1 interrupted;6 unstarted",
        "42 admitted of 48, 41 complete HTTP200/stop/DONE independently verified (40 aggregate rows plus one individually recovered), 1 interrupted with partial stream and no terminal receipt, 6 not started")
    add("numeric-terminal","numeric","strict","23/41","strict 23/41")
    add("numeric-terminal","numeric","retry","none","No retries")
    add("gcp-plan","gcp-docs","status","requested","Owner follow-up: document Google Cloud as an already-connected cloud platform")
    add("gcp-accepted","gcp-docs","status","accepted","Documentation follow-up accepted")
    add("gcp-accepted","gcp-docs","merge","PR73 ee1a4ee64af0ff6280c2c7d51a778943459a6a82",
        "PR #73 merged at ee1a4ee64af0ff6280c2c7d51a778943459a6a82")
    add("gcp-accepted","gcp-docs","readback","root and exe.dev sections","Main readback verified both root Connected cloud platforms and exe.dev Google Cloud control-plane sections")
    add("gcp-accepted","gcp-docs","tests","52 pass","Offline source contract PASS (52 tests)")
    add("gcp-accepted","gcp-docs","runtime","no changes","No runtime, credential or cloud changes")

    def scope(subject,*props):
        return [[subject,p,"reported"] for p in props]
    scopes={
        "r04-science":scope("r04","criterion","measurements","qualification"),
        "r04-acceptance":scope("r04","merge","review","integration"),
        "c15-fidelity":scope("c15","measurements","qualification"),
        "c15-acceptance":scope("c15","merge","review","integration","feasibility"),
        "round5-completion":scope("round5","execution","verdicts","witnesses","independent_assessment"),
        "round5-adjudication":scope("round5","independent_assessment","agreement","repair_scope"),
        "round5-revision":scope("round5","revision","V03","alternative"),
        "round5-scope":scope("round5","closure_disposition","new_calls_statement","release_statement")+[["round5","future_direction","reported-owner-direction"]],
        "numeric-completion":scope("numeric","status","completed","accounting","strict","retry"),
        "gcp-documentation":scope("gcp-docs","status","merge","readback","tests","runtime"),
    }
    cases=json.loads((OLD/"cases.json").read_bytes())
    comparisons=[dict(id=c["id"],prior=c["prior"],incoming=c["event"],
                      scope=scopes[c["id"]],coverage="COMPLETE",kind="original")
                 for c in cases if c["id"] in scopes]
    comparisons.extend([
        dict(id="r04-criterion-only",prior="r04-result",incoming="r04-merged",scope=scope("r04","criterion"),coverage="COMPLETE",kind="narrow"),
        dict(id="round5-closure-only",prior="round5-reconciled",incoming="round5-final",scope=scope("round5","closure_disposition"),coverage="COMPLETE",kind="narrow"),
        dict(id="round5-no-calls-release-only",prior="round5-reconciled",incoming="round5-final",scope=scope("round5","new_calls_statement","release_statement"),coverage="COMPLETE",kind="narrow"),
    ])
    return dict(binding="AUTHOR_ANNOTATION",observations=rows,comparisons=comparisons)


if __name__=="__main__":
    print(json.dumps(build(),ensure_ascii=False,sort_keys=True,indent=2))
