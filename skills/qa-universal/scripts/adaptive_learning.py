#!/usr/bin/env python3
"""Optional, offline neural candidate for structured QA scores; no live promotion."""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import quality_optimizer as baseline

MAX_RECORDS = 5000
HIDDEN = 4
EPOCHS = 100
MARGIN = 0.005

def _candidate(rows):
    # Fixed schema and numeric features only. Reject raw prompts and private fields.
    if not isinstance(rows, list) or len(rows) > MAX_RECORDS:
        raise ValueError("approved dataset must be a list of at most 5000 records")
    clean = []
    for row in rows:
        if not isinstance(row, dict) or row.get("approved") is not True:
            continue
        if set(row) - {"project","accepted","approved","scores","gates"}:
            raise ValueError("approved learning records must contain only the structured schema")
        if not baseline.eligible(row):
            continue
        label = row.get("accepted")
        project = row.get("project")
        # Require opaque group IDs: no free-form project names or user identifiers.
        if type(label) is not int or label not in (0,1) or not isinstance(project,str) or len(project)!=64 or any(c not in "0123456789abcdef" for c in project):
            raise ValueError("use opaque SHA-256 project group IDs and binary labels")
        if set(row.get("scores", {})) != set(baseline.FEATURES) or set(row.get("gates", {})) != set(baseline.GATES):
            raise ValueError("exact feature and gate schema required")
        clean.append((project,baseline.vector(row),label))
    return sorted(clean, key=lambda row: (row[0],row[1],row[2]))

def _forward(x,w,b,v,c):
    hidden = [math.tanh(sum(a*z for a,z in zip(weights,x))+offset) for weights,offset in zip(w,b)]
    return hidden, baseline.sigmoid(sum(a*z for a,z in zip(v,hidden))+c)

def evaluate(rows):
    dataset = _candidate(rows)
    result = {"status":"BASELINE_ONLY","records":len(dataset),"architecture":"7-4-1",
              "auto_promote":False,"runtime_enabled":False}
    groups = sorted({row[0] for row in dataset}, key=lambda p:hashlib.sha256(p.encode()).hexdigest())
    if len(dataset) < 40 or len(groups) < 10:
        return dict(result,reason="Need at least 40 approved eligible records across 10 opaque project groups")
    held = set(groups[:max(2,len(groups)//4)])
    train = [(x,y) for group,x,y in dataset if group not in held]
    test = [(x,y) for group,x,y in dataset if group in held]
    if len(test)<8 or len({y for _,y in train})<2 or len({y for _,y in test})<2:
        return dict(result,reason="Both outcomes required in training and held-out groups")
    # Fixed seed and bounded, small network; evaluate only untouched project groups.
    rng=random.Random(73)
    w=[[rng.uniform(-.2,.2) for _ in baseline.FEATURES] for _ in range(HIDDEN)]
    b=[0.0]*HIDDEN;v=[rng.uniform(-.2,.2) for _ in range(HIDDEN)];c=0.0
    for _ in range(EPOCHS):
        gw=[[0.0]*len(baseline.FEATURES) for _ in range(HIDDEN)]
        gb=[0.0]*HIDDEN;gv=[0.0]*HIDDEN;gc=0.0
        for x,y in train:
            h,p=_forward(x,w,b,v,c);err=p-y;gc+=err
            for j in range(HIDDEN):
                gv[j]+=err*h[j]
                d=err*v[j]*(1-h[j]*h[j]);gb[j]+=d
                for i,z in enumerate(x):gw[j][i]+=d*z
        n=len(train);rate=.4
        for j in range(HIDDEN):
            v[j]-=rate*(gv[j]/n+.01*v[j]);b[j]-=rate*gb[j]/n
            for i in range(len(baseline.FEATURES)):w[j][i]-=rate*(gw[j][i]/n+.01*w[j][i])
        c-=rate*gc/n
    fixed=sum(baseline.loss(y,baseline.fixed(x)) for x,y in test)/len(test)
    neural=sum(baseline.loss(y,_forward(x,w,b,v,c)[1]) for x,y in test)/len(test)
    # Compare with the simpler existing local learner on the same grouped split.
    old=baseline.train([{"project":g,"accepted":y,"approved":True,
                         "scores":dict(zip(baseline.FEATURES,[z*10 for z in x])),
                         "gates":{k:True for k in baseline.GATES}} for g,x,y in dataset])
    simple=old.get("candidate_log_loss",fixed)
    result.update(train_records=len(train),test_records=len(test),train_projects=len(groups)-len(held),
                  test_projects=len(held),fixed_log_loss=fixed,simple_log_loss=simple,
                  neural_log_loss=neural,dataset_sha256=hashlib.sha256(json.dumps(dataset,separators=(",",":")).encode()).hexdigest())
    if neural+MARGIN < min(fixed,simple):
        result.update(status="REVIEW_CANDIDATE",weights={"hidden":w,"hidden_bias":b,"output":v,"output_bias":c},
                      reason="Held-out log loss beat both baselines; independent review and authorization required")
    else:
        result["reason"]="Neural candidate did not beat both baselines; retain simpler approach"
    return result

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved_dataset",type=Path)
    a=p.parse_args(); print(json.dumps(evaluate(json.loads(a.approved_dataset.read_text(encoding="utf-8"))),indent=2))
