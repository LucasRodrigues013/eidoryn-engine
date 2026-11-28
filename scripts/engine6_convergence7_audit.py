"""Compare existing audited Codex projection and verified feedback, without exporting prose."""
import json,os,sys,subprocess
from pathlib import Path
from time import perf_counter_ns
from eidoryn.core import require,digest
from eidoryn import github_store as g
from eidoryn.engine6_codex_provenance import audit
from eidoryn.engine6_adaptive import feedback,learning_summary
ROOT=Path(__file__).resolve().parents[1]
BASE="0609ae2b0bff52b971058d4c41e4308ae0d1922a"
def observe(root):
    before=g.verify(root);h,_,_,_,_,_=g.load_head(root)
    t=perf_counter_ns();a=audit(root);elapsed=perf_counter_ns()-t
    ref=h["sources"]["editorial"];raw=g.read_ref(root,ref).decode("utf-8")
    literal=json.loads(raw)["author_feedback_literal"];i=raw.find(literal)
    require(i>=0 and raw.count(literal)==1,"Unverified feedback origin")
    f=feedback(ref,raw,i,i+len(literal),"editorial","criticism","literary","major","editorial_1_7","pacing_design")
    result=learning_summary([f])
    # Verify author receipts bind immutable packets and exact decision population, not new judgments.
    ids=set();approved=0;receipts=[]
    for n in (1,2):
        path=f"evidence/engine6/qualification-author-review-0{n}-receipt-01.json"
        r=g.obj(root,path);p=r["packet"]
        packet=g.obj(root,p["path"])
        blob=subprocess.check_output(["git","-C",str(root),"hash-object",p["path"]],text=True).strip()
        require(blob==p["git_blob_sha"] and r["head_sha256"]==h["head_sha256"],"Author receipt binding")
        require(r["authorization"]["public_github_recording"] is True and not any(r["effects"].values()),"Author receipt effects")
        require({x["id"] for x in packet["items"]}=={x["id"] for x in r["decisions"]} and len(r["decisions"])==len(packet["items"]),"Author population mismatch")
        for x in r["decisions"]:
            require(x["id"] not in ids and x["verdict"]=="approve","Unapproved or duplicate receipt")
            ids.add(x["id"]);approved+=1
        require(r["counts"]["approved"]==len(r["decisions"]) and r["counts"]["pending"]==0,"Receipt count mismatch")
        receipts.append({"path":path,"packet_blob":blob,"approved":len(r["decisions"])})
    require(approved==20 and g.verify(root)==before,"Changed authority/author population")
    agg={k:a[k] for k in ("status","head_sha256","groups","slots","unknown_slots","field_claim_labels","source_private_motives","collections","sources_checked")}
    # Exact full result digest verifies no losses; do not print profiles.
    return {"codex":agg,"codex_digest":digest(a),"audit_ns":elapsed,"feedback":{"unique":result["unique_feedback"],"issues":len(result["issues"]),"recurring":sum(x["recurring"] for x in result["issues"]),"praise":len(result["praise"]),"suggestions":len(result.get("suggestions",[])),"record_sha256":f["sha256"]},"author_approvals":approved,"receipts":receipts,"campaign_changed":False}
if __name__=="__main__":
    if len(sys.argv)>1:print(json.dumps(observe(Path(sys.argv[1])),sort_keys=True));sys.exit(0)
    target=Path(os.environ["RUNNER_TEMP"])/"eidoryn-convergence-baseline"
    require(not target.exists(),"Disposable baseline already exists")
    subprocess.run(["git","worktree","add","--detach",str(target),BASE],cwd=ROOT,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        env={**os.environ,"PYTHONPATH":str(target/"src"),"PYTHONDONTWRITEBYTECODE":"1"}
        old=json.loads(subprocess.check_output([sys.executable,"-B",__file__,str(target)],cwd=target,env=env,text=True))
        new=observe(ROOT)
        require(old["codex_digest"]==new["codex_digest"] and old["feedback"]==new["feedback"] and old["receipts"]==new["receipts"],"Existing source projection regression")
        print("CONVERGENCE7_AUDIT "+json.dumps({"status":"PASS","baseline":old,"candidate":new,"identical_codex_projection":True,"identical_existing_feedback":True,"single_audit_timing_only":True,"independent":False,"certified":False,"campaign_changed":False},sort_keys=True))
    finally:subprocess.run(["git","worktree","remove","--force",str(target)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
