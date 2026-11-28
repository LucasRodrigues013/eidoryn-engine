"""Evidence-based adaptation proposals. No policy/canon writes or autonomous training."""
from collections import Counter
from copy import deepcopy
from math import isfinite
from statistics import median
from time import perf_counter
import re
from .core import require, ident, nonempty, exact_keys, digest
from .engine6 import feedback_record, text_hash, qualification
from .engine6_ai import rank, train, _validate_cases

CATEGORIES=("continuity","agency","literary","memory","presentation","world","performance","engineering")
SEVERITIES=("critical","major","minor","positive")
SCHEMA="eidoryn/adaptation/1.0"

def _sha(value):
    require(isinstance(value,str) and re.fullmatch(r"[0-9a-f]{64}",value) is not None,"Invalid SHA-256")
    return value

def feedback(source,raw,start,end,scope,kind,category,severity,case_id,issue,cause=None):
    """Source is trusted by caller; actual literal and exact span are independently checked."""
    exact_keys(source,("path","sha256"));nonempty(source["path"]);_sha(source["sha256"])
    require(text_hash(raw)==source["sha256"],"Feedback source mismatch")
    require(type(start) is int and type(end) is int and 0<=start<end<=len(raw),"Invalid feedback span")
    literal=nonempty(raw[start:end]);ident(case_id);ident(issue)
    require(category in CATEGORIES and severity in SEVERITIES,"Invalid feedback classification")
    require((kind=="praise")==(severity=="positive"),"Praise is not an incident")
    if cause is not None:
        exact_keys(cause,("status","description","evidence"))
        require(cause["status"] in ("hypothesis","supported"),"Invalid cause state")
        nonempty(cause["description"])
        require(isinstance(cause["evidence"],list),"Cause evidence required")
        for ref in cause["evidence"]:nonempty(ref)
        if cause["status"]=="supported":require(bool(cause["evidence"]),"Unsupported cause")
    base=feedback_record(literal,scope,[source["path"]+":"+str(start)+":"+str(end)],source["sha256"],kind)
    body={"schema":SCHEMA,"feedback":base,"source":deepcopy(source),"span":[start,end],
          "case_id":case_id,"issue":issue,"category":category,"severity":severity,
          "cause":deepcopy(cause),"classification":"OPERATOR_CLASSIFICATION_NOT_AUTHOR_DECISION"}
    return {**body,"sha256":digest(body)}

def _verified(record):
    require(isinstance(record,dict) and "sha256" in record,"Invalid feedback record")
    body={k:v for k,v in record.items() if k!="sha256"}
    require(record["sha256"]==digest(body) and body["schema"]==SCHEMA,"Feedback integrity mismatch")
    f=body["feedback"]
    require(isinstance(f,dict) and "record_sha256" in f and f["record_sha256"]==digest({k:v for k,v in f.items() if k!="record_sha256"}),"Nested feedback digest mismatch")
    require(f["policy_changed"] is False and f["status"]=="PROPOSAL_ONLY","Policy mutation forbidden")
    require(f["kind"] in ("praise","criticism","correction","suggestion") and (f["kind"]=="praise")==(body["severity"]=="positive"),"Invalid feedback classification")
    return body

def learning_summary(records):
    """Deduplicate by literal origin, then count DISTINCT cases per issue, not repetitions."""
    origins={};incidents={};praise=[];suggestions=[]
    for r in records:
        b=_verified(r);f=b["feedback"]
        key=(b["source"]["path"],b["source"]["sha256"],tuple(b["span"]))
        if key in origins:
            require(origins[key]==r["sha256"],"Conflicting classification of same feedback origin")
            continue
        origins[key]=r["sha256"]
        if f["kind"]=="praise":praise.append(r["sha256"]);continue
        if f["kind"]=="suggestion":suggestions.append(r["sha256"]);continue
        i=(f["scope"],b["category"],b["issue"]);entry=incidents.setdefault(i,{"cases":set(),"records":[],"severity":set()})
        entry["cases"].add(b["case_id"]);entry["records"].append(r["sha256"]);entry["severity"].add(b["severity"])
    rows=[{"scope":k[0],"category":k[1],"issue":k[2],"distinct_cases":len(v["cases"]),
           "recurring":len(v["cases"])>=2,"records":sorted(v["records"]),"severity":sorted(v["severity"])}
          for k,v in incidents.items()]
    rows.sort(key=lambda x:("critical" not in x["severity"],-x["distinct_cases"],x["scope"],x["issue"]))
    return {"unique_feedback":len(origins),"duplicates":len(records)-len(origins),"praise":sorted(praise),"suggestions":sorted(suggestions),
            "issues":rows,"policy_changed":False,"canon_changed":False}

def experiment_plan(id,baseline_sha256,candidate_sha256,workload_sha256,feedback_refs,hypothesis,metric,min_gain):
    ident(id);nonempty(hypothesis);nonempty(metric)
    for x in (baseline_sha256,candidate_sha256,workload_sha256):_sha(x)
    require(baseline_sha256!=candidate_sha256,"Identical experiment versions")
    require(isinstance(feedback_refs,list) and bool(feedback_refs),"Feedback refs required")
    for x in feedback_refs:_sha(x)
    require(type(min_gain) in (int,float) and isfinite(min_gain) and min_gain>=0,"Invalid threshold")
    p={"id":id,"baseline_sha256":baseline_sha256,"candidate_sha256":candidate_sha256,
       "workload_sha256":workload_sha256,"feedback_refs":sorted(set(feedback_refs)),
       "hypothesis":hypothesis,"metric":metric,"min_gain":min_gain,
       "classification":"PROPOSAL_ONLY","automatic_activation":False}
    return {**p,"sha256":digest(p)}

def compare(plan,baseline,candidate):
    p={k:v for k,v in plan.items() if k!="sha256"}
    require(plan["sha256"]==digest(p),"Experiment plan mismatch")
    for obs,version in ((baseline,p["baseline_sha256"]),(candidate,p["candidate_sha256"])):
        exact_keys(obs,("version_sha256","workload_sha256","case_results","critical_regressions","unauthorized_promotions"))
        require(obs["version_sha256"]==version and obs["workload_sha256"]==p["workload_sha256"],"Unequal experiment workload/version")
        require(isinstance(obs["case_results"],dict) and bool(obs["case_results"]),"Missing cases")
        for i,v in obs["case_results"].items():
            ident(i);require(type(v) in (int,float) and isfinite(v) and 0<=v<=1,"Invalid normalized metric")
        for k in ("critical_regressions","unauthorized_promotions"):
            require(type(obs[k]) is int and obs[k]>=0,"Invalid incident count")
    a,b=baseline["case_results"],candidate["case_results"]
    require(set(a)==set(b),"Unequal cases")
    gains={i:b[i]-a[i] for i in sorted(a)}
    mean=sum(gains.values())/len(gains)
    failures=[i for i,x in gains.items() if x<0]
    blocked=bool(failures or candidate["critical_regressions"] or candidate["unauthorized_promotions"] or mean<p["min_gain"])
    return {"plan_sha256":plan["sha256"],"gain":mean,"regressed_cases":failures,
            "case_count":len(gains),"status":"HOLD" if blocked else "REVIEW_READY",
            "independent_review_verified":False,"policy_changed":False,"activated":False,"certified":False}

def decision_memory(records,decisions):
    """Read-only projection of explicit decision receipts. No self-approval or activation."""
    known={r["sha256"] for r in records if _verified(r)}
    seen=set();out=[]
    for d in decisions:
        exact_keys(d,("id","feedback_sha256","decision","authorization","source_sha256","supersedes"))
        i=ident(d["id"]);require(i not in seen,"Duplicate decision")
        require(d["feedback_sha256"] in known,"Unknown feedback reference")
        require(d["decision"] in ("approve","reject","defer"),"Invalid decision")
        nonempty(d["authorization"]);_sha(d["source_sha256"])
        prior=d["supersedes"]
        require(prior is None or prior in seen,"Unknown prior decision")
        seen.add(i);out.append({**deepcopy(d),"authority_verified":False,"applied":False,"sha256":digest(d)})
    return {"decisions":out,"policy_changed":False,"canon_changed":False}

def measured_retrieval(cases,repeats=9):
    """Repeated paired public workload, real timings, no latency guarantee."""
    require(type(repeats) is int and 3<=repeats<=100,"Invalid repeat count")
    _validate_cases(cases)
    dev=[c for c in cases if c["partition"]=="development"]
    val=[c for c in cases if c["partition"]=="validation"]
    require(bool(dev) and bool(val),"Missing partitions")
    model=train(dev);modes=("lexical","bm25","concept","learned")
    samples={m:[] for m in modes};outcomes={}
    for r in range(repeats):
        # Rotate measurement order to reduce warmup bias.
        for mode in modes[r%len(modes):]+modes[:r%len(modes)]:
            t=perf_counter();result={}
            for c in val:
                rows=rank(c["index"],c["query"],c["audience"],c["at"],1,mode,model)
                result[c["id"]]=float(bool(rows and rows[0].id in c["relevant"]))
            samples[mode].append(perf_counter()-t)
            if mode in outcomes:require(outcomes[mode]==result,"Non-deterministic outcome")
            outcomes[mode]=result
    return {"classification":"PUBLIC_SYNTHETIC_NOT_BLIND","repeats":repeats,"cases":len(val),
            "training_sha256":model.training_sha256,
            "results":{m:{"correct":sum(outcomes[m].values()),"recall_at_1":sum(outcomes[m].values())/len(val),
                          "median_seconds":median(samples[m]),"samples_seconds":samples[m]} for m in modes},
            "certified":False,"activated":False}

def readiness(evidence=None):
    # Unknown is not zero; public benchmarks cannot fill independent qualification.
    return {"qualification":qualification({},None,None,False),"public_evidence":evidence,
            "status":"HOLD","release_authorized":False,"missing":["independent_semantic_review","unseen_evaluation","author_acceptance","longitudinal_literary_review","controlled_activation_and_rollback"]}
