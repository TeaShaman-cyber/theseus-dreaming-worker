"""Exploratory same-evaluator wall time, separate from deterministic replay."""
import copy
import json
import platform
import statistics
import subprocess
import time

import duckdb
from incremental import Refresh, evaluate, validate
from incremental_probe import transitions


def full(cases):
    results=[]
    for _,s in cases:
        s=copy.deepcopy(s)
        validate(s)
        results.append(copy.deepcopy({k:evaluate(s,p) for k,p in s["policies"].items()}))
    return results


def incremental(cases,method):
    r=Refresh(method)
    return [r.apply(s)["results"] for _,s in cases]


def timing():
    cases=list(transitions())
    arms={"full":lambda:full(cases),"sql":lambda:incremental(cases,"sql"),
          "memory":lambda:incremental(cases,"memory")}
    names=list(arms)
    expected=full(cases)
    # Untimed warmup and parity check; then rotate execution order.
    for run in arms.values():
        if run()!=expected:
            raise ValueError("timing arms differ")
    samples={name:[] for name in names}
    orders=[]
    for i in range(6):
        order=names[i%3:]+names[:i%3]
        orders.append(order)
        for name in order:
            start=time.perf_counter_ns()
            result=arms[name]()
            elapsed=time.perf_counter_ns()-start
            if result!=expected:
                raise ValueError("timing arms differ")
            samples[name].append(elapsed)
    return {"kind":"EXPLORATORY_WALL_TIME","source_sha":subprocess.check_output(
        ["git","rev-parse","HEAD"],text=True).strip(),
        "python":platform.python_version(),"machine":platform.machine(),
        "duckdb":duckdb.__version__,"orders":orders,"samples_ns":samples,
        "median_ns":{n:statistics.median(v) for n,v in samples.items()}}


if __name__=="__main__":
    print(json.dumps(timing(),indent=2,sort_keys=True))
