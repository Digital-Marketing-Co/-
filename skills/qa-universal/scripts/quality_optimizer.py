"""Free/local QA candidate ranking; no networks, raw prompts, or auto-promotion."""
import argparse
import hashlib
import json
import math
from pathlib import Path

FEATURES = ("correctness", "source_quality", "completeness", "readability", "visual_quality", "usability", "efficiency")
BASE = (0.23, 0.20, 0.18, 0.12, 0.13, 0.09, 0.05)
GATES = ("correctness", "evidence", "safety", "accessibility", "scope", "output_validity", "privacy")
def sigmoid(x):
    return 1/(1+math.exp(-max(-60,min(60,x))))
def vector(record):
    vals=record.get("scores", {})
    x=[vals.get(k) for k in FEATURES]
    if any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=10 for v in x):
        raise ValueError("scores must contain every finite feature in [0,10]")
    return [v/10 for v in x]
def eligible(r):
    g=r.get("gates",{})
    return isinstance(g,dict) and all(g.get(k) is True for k in GATES)
def fixed(x):
    return sum(a*b for a,b in zip(BASE,x))
def prediction(x,weights,bias):
    return sigmoid(bias+sum(a*b for a,b in zip(weights,x)))
def loss(y,p):
    p=max(1e-8,min(1-1e-8,p));return -(y*math.log(p)+(1-y)*math.log(1-p))
def train(rows):
    usable=[]
    for r in rows:
        if r.get("approved") is not True or not eligible(r):
            continue
        if type(r.get("accepted")) is not int or r["accepted"] not in (0,1) or not isinstance(r.get("project"),str) or not r["project"].strip():
            raise ValueError("approved records require project and binary accepted value")
        usable.append((r["project"],vector(r),r["accepted"]))
    projects=sorted({r[0] for r in usable},key=lambda p:hashlib.sha256(p.encode()).hexdigest())
    # Separate entire projects, not records from the same project.
    if len(usable)<40 or len(projects)<10:
        return {"status":"BASELINE_ONLY","reason":"Need >=40 approved eligible records from >=10 projects","records":len(usable)}
    hold=set(projects[:max(2,len(projects)//4)])
    tr=[(x,y) for p,x,y in usable if p not in hold];te=[(x,y) for p,x,y in usable if p in hold]
    if len({y for _,y in tr})<2 or len({y for _,y in te})<2 or len(te)<8:
        return {"status":"BASELINE_ONLY","reason":"Training and holdout require both outcomes and at least 8 holdout records","records":len(usable)}
    w=[0.0]*len(FEATURES);b=0.0
    for _ in range(500):
        gw=[0.0]*len(w);gb=0.0
        for x,y in tr:
            err=prediction(x,w,b)-y
            gb+=err
            for i,v in enumerate(x):gw[i]+=err*v
        for i in range(len(w)):
            w[i]-=.2*(gw[i]/len(tr)+.01*w[i])
        b-=.2*gb/len(tr)
    baseline=sum(loss(y,fixed(x)) for x,y in te)/len(te)
    learned=sum(loss(y,prediction(x,w,b)) for x,y in te)/len(te)
    result={"status":"REVIEW_CANDIDATE" if learned+0.005<baseline else "BASELINE_ONLY",
            "records":len(usable),"train_records":len(tr),"test_records":len(te),"train_projects":len(projects)-len(hold),"test_projects":len(hold),
            "baseline_log_loss":baseline,"candidate_log_loss":learned,"dataset_sha256":hashlib.sha256(json.dumps(usable,sort_keys=True).encode()).hexdigest(),
            "note":"Candidate only; mandatory gates and independent review remain required. No automatic promotion."}
    if result["status"]=="REVIEW_CANDIDATE":result.update(weights=w,bias=b,features=list(FEATURES))
    return result
def rank(rows):
    ranked=[]
    for r in rows:
        if not eligible(r):
            ranked.append({"id":r.get("id"),"status":"INELIGIBLE"});continue
        ranked.append({"id":r.get("id"),"status":"ELIGIBLE","score":fixed(vector(r))})
    return sorted(ranked,key=lambda r:(r["status"]!="ELIGIBLE",-r.get("score",0),str(r.get("id"))))
def self_test():
    g={k:True for k in GATES};s={k:8 for k in FEATURES}
    a={"id":"a","scores":s,"gates":g}
    b={"id":"b","scores":{k:10 for k in FEATURES},"gates":{**g,"accessibility":False}}
    assert rank([b,a])[0]["id"]=="a"
    assert rank([b])[0]["status"]=="INELIGIBLE"
    assert train([{"approved":False,**a}])["status"]=="BASELINE_ONLY"
    try:vector({"scores":{**s,"visual_quality":11}})
    except ValueError:pass
    else:raise AssertionError("out-of-range accepted")
    rows=[]
    for j in range(12):
        for n in range(8):
            y=n%2
            scores={k:(9 if y else 1) for k in FEATURES}
            rows.append({"project":f"synthetic-{j}","accepted":y,"approved":True,"scores":scores,"gates":g})
    r=train(rows)
    assert r["train_projects"]+r["test_projects"]==12 and r["test_records"]>=8
    assert r["status"] in ("REVIEW_CANDIDATE","BASELINE_ONLY")
    assert r==train(rows)
    print("7 local optimization regression checks passed (synthetic fixtures only)")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["rank","train","self-test"]);p.add_argument("file",nargs="?");a=p.parse_args()
    if a.mode=="self-test":self_test()
    elif not a.file:p.error("Provide a JSON data file")
    else:
        rows=json.loads(Path(a.file).read_text())
        print(json.dumps((rank if a.mode=="rank" else train)(rows),indent=2))
