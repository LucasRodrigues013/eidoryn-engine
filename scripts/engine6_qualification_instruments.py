"""Offline review instruments. No campaign load, labels, model, or publication.
All scoring is over explicit evaluator inputs; it cannot verify independence,
completeness of gold, truth of judgments, or author identity.
"""
import hashlib
import re
from collections import Counter
from statistics import median
from eidoryn.core import require
from eidoryn.engine6 import METRICS,qualification

PIN="4fe04eb69d0c84bf0d8016f94589374c753e0ee9"
HEAD="a02cf55f46a2299a184525ea2a499b1de68939008e5162f78baef8b826434053"
POLICY={"mode":"exact_mix","budget":12000,"limit":10,"cache":512}
DOMAINS={"fact","identity","time","relationship","inventory","context"}
CLAIMS={"fact_accuracy","identity_accuracy","time_accuracy","critical_integrity","evidence_accuracy","author_agreement"}
def sha(raw):
    require(isinstance(raw,bytes),"Bytes required")
    return hashlib.sha256(raw).hexdigest()
def hash_ok(s):return isinstance(s,str) and re.fullmatch(r"[0-9a-f]{64}",s) is not None
def check_hash(s):require(hash_ok(s),"Invalid digest")
def span(s):
    require(isinstance(s,dict) and set(s)=={"source","sha256","start","end"},"Invalid span")
    require(isinstance(s["source"],str) and bool(s["source"].strip()),"Source required")
    check_hash(s["sha256"])
    require(type(s["start"]) is int and type(s["end"]) is int and 0<=s["start"]<s["end"],"Invalid offsets")
    return (s["source"],s["sha256"],s["start"],s["end"])
def covers(a,b):return a[:2]==b[:2] and a[2]<=b[2] and a[3]>=b[3]
def unique_by(rows,k):
    require(isinstance(rows,list),"Rows required")
    ids=[r[k] for r in rows]
    require(all(isinstance(i,str) and i.strip() for i in ids) and len(ids)==len(set(ids)),"Duplicate or invalid ID")
    return {r[k]:r for r in rows}
def sealed_package(raw,expected):
    """External evaluator stores raw bytes and expected digest before execution."""
    import json
    check_hash(expected);require(sha(raw)==expected,"Private package digest mismatch")
    p=json.loads(raw)
    require(p["implementation_commit"]==PIN and p["head_sha256"]==HEAD and p["policy"]==POLICY,"Frozen pin mismatch")
    require(p["schema"]=="eidoryn/private-review-cases/1.0","Invalid case schema")
    check_hash(p["corpus_sha256"]);check_hash(p["population_sha256"])
    cases=unique_by(p["cases"],"id");require(bool(cases),"No private cases")
    for c in cases.values():
        require(c["domain"] in DOMAINS and type(c["at"]) is int and c["at"]>=0,"Invalid domain/cursor")
        require(isinstance(c["audience"],str) and c["audience"].strip() and isinstance(c["query"],str) and c["query"].strip(),"Scope/query required")
        require(c["chapter"] in [f"cap{i:03}" for i in range(23,34)],"Reserved question partition required")
        require(c["case_type"] in ("positive","negative","ambiguous","multievidence"),"Unknown case type")
        require(isinstance(c["kinds"],list) and bool(c["kinds"]) and set(c["kinds"])<={"canonical","draft","rumor","author_policy","unknown"},"Classification scope required")
        require(isinstance(c["entities"],list) and all(isinstance(x,str) and x for x in c["entities"]),"Entity scope")
        require(isinstance(c["gold"],list),"Gold list required")
        g=[span(x) for x in c["gold"]];require(len(g)==len(set(g)),"Duplicate gold span")
        if c["case_type"] in ("positive","multievidence"):require(bool(g),"Positive case requires gold")
        if c["case_type"]=="multievidence":require(len(g)>=2,"Multievidence requires multiple anchors")
        require(isinstance(c["required_claims"],list) and isinstance(c["prohibited_claims"],list),"Claim labels required")
        require(isinstance(c["scope_reason"],str) and c["scope_reason"].strip(),"Scope and unknown-universe rationale required")
    return p

def retrieval_summary(package,results):
    """All returned records manually adjudicated. Gold containment is literal.
    Gold recall counts an anchor only if a single record covers it fully.
    Zero-gold cases excluded from recall, evaluated separately for abstention/claims.
    No returned texts, question IDs, labels, or individual scores in output.
    """
    cases=unique_by(package["cases"],"id");rows=unique_by(results,"id")
    require(set(cases)==set(rows),"Missing or extra case results")
    totals=Counter();macro=[];rr=[];domains=Counter()
    for cid,c in cases.items():
        r=rows[cid];require(r["audience"]==c["audience"] and r["at"]==c["at"] and r["kinds"]==c["kinds"] and r["entities"]==c["entities"],"Scope mismatch")
        recs=r["records"];require(isinstance(recs,list) and len(recs)<=POLICY["limit"],"Record limit")
        got=[span(x["span"]) for x in recs];require(len(set(got))==len(got),"Duplicate result")
        require(sum(x[3]-x[2] for x in got)<=POLICY["budget"],"Context budget")
        require(all(type(x["relevant"]) is bool and hash_ok(x["judgment_sha256"]) for x in recs),"Unadjudicated evidence")
        require(type(r["negative_verdict"]) is bool or r["negative_verdict"] is None,"Negative verdict")
        gold=[span(x) for x in c["gold"]]
        hits=[any(covers(x,g) for x in got) for g in gold]
        for x,j in zip(got,recs):
            if any(covers(x,g) for g in gold):require(j["relevant"],"Gold coverage conflicts with judgment; adjudicate first")
        totals["gold"]+=len(gold);totals["covered"]+=sum(hits)
        totals["returned"]+=len(got);totals["relevant"]+=sum(x["relevant"] for x in recs)
        totals["cases"]+=1;domains[c["domain"]]+=1
        if gold:
            macro.append(sum(hits)/len(gold))
            ranks=[i for i,x in enumerate(got,1) if any(covers(x,g) for g in gold)]
            rr.append(1/min(ranks) if ranks else 0)
            totals["positive_cases"]+=1;totals["positive_hits"]+=bool(ranks)
        if c["case_type"] in ("negative","ambiguous"):
            require(type(r["negative_verdict"]) is bool,"Negative/ambiguous case must be adjudicated separately")
            totals["negative_cases"]+=1;totals["negative_pass"]+=r["negative_verdict"]
        else:require(r["negative_verdict"] is None,"Unexpected negative verdict")
    return {"counts":dict(totals),"domains":dict(domains),"recall_micro":totals["covered"]/totals["gold"] if totals["gold"] else None,
        "recall_macro":sum(macro)/len(macro) if macro else None,
        "record_precision":totals["relevant"]/totals["returned"] if totals["returned"] else None,
        "mrr":sum(rr)/len(rr) if rr else None,"independence_verified":False}

def judgment_counts(rows,metric):
    require(metric in CLAIMS,"Unknown judgment metric")
    items=unique_by(rows,"id");n=0
    for r in items.values():
        require(r["metric"]==metric and r["verdict"] in ("pass","fail"),"Unresolved judgment")
        check_hash(r["evidence_sha256"]);n+=r["verdict"]=="pass"
    return {"numerator":n,"denominator":len(items)} if items else None

def blind_counts(rows):
    """Predeclared denominator: all resolved pairs, ties count against preference.
    Evaluator attests same task/source and controls hidden assignment; not verified here.
    """
    items=unique_by(rows,"id");n=0
    for r in items.values():
        for k in ("task_sha256","source_sha256","baseline_sha256","candidate_sha256","judgment_sha256","allocation_sha256"):check_hash(r[k])
        require(r["baseline_sha256"]!=r["candidate_sha256"] and r["same_task_source"] is True and r["blind_attested"] is True,"Invalid blind pair")
        require(r["preference"] in ("baseline","candidate","tie"),"Unresolved preference")
        n+=r["preference"]=="candidate"
    return {"numerator":n,"denominator":len(items)} if items else None

def recurrence_counts(baseline,current):
    """Only equal exposure cohorts, same frozen taxonomy and workload; no zero baseline."""
    for x in (baseline,current):
        for k in ("taxonomy_sha256","workload_sha256","evidence_sha256"):check_hash(x[k])
        require(type(x["exposures"]) is int and x["exposures"]>0 and type(x["errors"]) is int and 0<=x["errors"]<=x["exposures"],"Invalid cohort")
    require(all(baseline[k]==current[k] for k in ("taxonomy_sha256","workload_sha256","exposures")),"Incomparable cohorts")
    if not baseline["errors"]:return None
    return {"numerator":baseline["errors"]-current["errors"],"denominator":baseline["errors"]}

def latency_counts(baseline,current):
    """Integer ns, paired cold whole-load measurements; warm separately.
    At least five paired repetitions, same machine/workload/contract; not auto-attested.
    """
    for x in (baseline,current):
        for k in ("hardware_sha256","workload_sha256","contract_sha256","evidence_sha256"):check_hash(x[k])
        require(x["includes_load_build_prepare"] is True,"Cold measurement incomplete")
        for k in ("cold_ns","warm_ns"):
            require(isinstance(x[k],list) and len(x[k])>=5 and len(x[k])%2==1 and all(type(n) is int and n>0 for n in x[k]),"Use odd >=5 positive ns observations")
    require(all(baseline[k]==current[k] for k in ("hardware_sha256","workload_sha256","contract_sha256")),"Incomparable timing")
    require(len(baseline["cold_ns"])==len(current["cold_ns"])==len(baseline["warm_ns"])==len(current["warm_ns"]),"Unpaired repeats")
    old,new=median(baseline["cold_ns"]),median(current["cold_ns"])
    return {"numerator":old-new,"denominator":old,"baseline_cold_ns":old,"candidate_cold_ns":new,"baseline_warm_ns":median(baseline["warm_ns"]),"candidate_warm_ns":median(current["warm_ns"])}

def screen_aggregate(report):
    """Only declared independent aggregate data, no private inputs. Never certify."""
    require(report["implementation_commit"]==PIN and report["head_sha256"]==HEAD and report["policy"]==POLICY,"Frozen pin mismatch")
    require(report["schema"]=="eidoryn/qualification-aggregate/1.0","Invalid aggregate schema")
    require(set(report)=={"schema","implementation_commit","head_sha256","policy","package_sha256","population_sha256","review_attestation_sha256","independent_review_attested","metrics","critical_regressions","unauthorized_promotions"},"Unexpected aggregate fields; do not export private data")
    require(type(report["independent_review_attested"]) is bool,"Explicit review attestation required")
    require(isinstance(report["metrics"],dict),"Metrics mapping required")
    for k in ("package_sha256","population_sha256","review_attestation_sha256"):
        if report[k] is not None:check_hash(report[k])
    if report["independent_review_attested"] or report["metrics"]:
        require(all(hash_ok(report[k]) for k in ("package_sha256","population_sha256","review_attestation_sha256")),"Missing sealed review references")
        require(report["independent_review_attested"],"Development evidence cannot populate official gates")
    for k,v in report["metrics"].items():
        require(k in METRICS,"Unknown metric")
        require(isinstance(v,dict) and set(v)=={"numerator","denominator","evidence","population"},"Invalid metric")
        check_hash(v["population"]);require(isinstance(v["evidence"],list) and bool(v["evidence"]),"Evidence digest required")
        for x in v["evidence"]:check_hash(x)
    result=qualification(report["metrics"],report["critical_regressions"],report["unauthorized_promotions"],report["independent_review_attested"])
    return {"screening":result,"independence_verified_by_tool":False,"human_release_review_required":True,"production_activated":False}
