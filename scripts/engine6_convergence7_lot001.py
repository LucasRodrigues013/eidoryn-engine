"""One bounded curation lot; existing native Codex, no secondary ledger."""
import json,os,sys,subprocess
from pathlib import Path
from time import perf_counter_ns
from eidoryn import github_store as g
from eidoryn.core import require,digest
from eidoryn.engine6_codex import from_campaign,FIELDS
from eidoryn.engine6_codex_history import transition,ANNOTATIONS
from eidoryn.engine6_codex_provenance import audit,verify_claim
ROOT=Path(__file__).resolve().parents[1]
BASE="f5da2edf68b0266984cddf4c7eadfd22835c2bf3"
BATCH="evidence/engine6/convergence7-historical-lot-001.json"
def read(root):
    t=perf_counter_ns();c=from_campaign(root);p=audit(root)
    return c,p,perf_counter_ns()-t
def baseline(root):
    c,p,t=read(root);return {"codex":c,"audit":p,"elapsed_ns":t}
def run():
    target=Path(os.environ["RUNNER_TEMP"])/"eidoryn-convergence-lot-001"
    require(not target.exists(),"Fresh worktree required")
    before_authority=g.verify(ROOT)
    subprocess.run(["git","worktree","add","--detach",str(target),BASE],cwd=ROOT,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        env={**os.environ,"PYTHONPATH":str(target/"src"),"PYTHONDONTWRITEBYTECODE":"1"}
        b=json.loads(subprocess.check_output([sys.executable,"-B",__file__,str(target)],cwd=target,env=env,text=True))
        old=b["codex"];new,pa,t=read(ROOT);a0=b["audit"]
        lot=g.obj(ROOT,BATCH);orig=g.obj(target,ANNOTATIONS);cur=g.obj(ROOT,ANNOTATIONS)
        require(cur["annotations"][:len(orig["annotations"])]==orig["annotations"] and cur["held"]==orig["held"],"Original annotations changed")
        require(len(cur["annotations"])-len(orig["annotations"])==lot["added"] and len(lot["review"])==lot["added"],"Lot coverage mismatch")
        require(old["head_sha256"]==new["head_sha256"]==lot["basis_head"],"Mixed HEAD")
        require(set(old["characters"])==set(new["characters"]) and old["identity_reconciliations"]==new["identity_reconciliations"] and old["identity_collisions"]==new["identity_collisions"],"Identity changed")
        require(old["unresolved_anonymous_candidates"]==new["unresolved_anonymous_candidates"],"Anonymous identity changed")
        # Same HEAD, changed evidence projection; distinct derived projection IDs only.
        transition({**old,"projection_id":digest(old)},{**new,"projection_id":digest(new)})
        require(old["collections"]==new["collections"],"Unrelated collection change")
        old_count=sum(len(p["unknown_fields"]) for p in old["characters"].values())
        new_count=sum(len(p["unknown_fields"]) for p in new["characters"].values())
        gained=[];enriched=[];conflicts=[];cache={}
        for k,p in new["characters"].items():
            q=old["characters"][k]
            require(p["presence"]==q["presence"]=="NOT_INFERRED" and p["identifiers"]==q["identifiers"],"Presence or identity changed")
            for f in FIELDS:
                a=q["fields"][f];claims=p["fields"][f];added=[x for x in claims if digest(x) not in {digest(y) for y in a}]
                if not added:continue
                for x in added:
                    require(x["chapter"] in ("cap002","cap003") and x["visibility"]=="DIRECTOR_ONLY" and x["classification"]=="DRAFT_NON_CANON_OPERATOR_EXTRACTION","Incorrect authority or time")
                    verify_claim(ROOT,x,cache)
                row={"person":p["name"],"field":f,"added_claims":len(added)}
                (enriched if a else gained).append(row)
                if a and f in ("species","height","eyes","name","age_years","adult","origin") and len({x["value_sha256"] for x in claims})>1:conflicts.append({**row,"status":"MULTIPLE_VALUES_REVIEW_NOT_AUTOMATIC_CONTRADICTION"})
        require(old_count-new_count==len(gained)>0,"No measurable coverage gain")
        require(sum(x["added_claims"] for x in gained+enriched)==lot["added"],"Claim count mismatch")
        refs={s["chapter"]:s for s in lot["sources"]}
        for r in lot["review"]:
            s=refs[r["chapter"]];raw=g.read(ROOT,s["path"],s["sha256"]).decode("utf-8");start,end=r["span"]
            require(raw[start:end]==r["quote"] and raw.count(r["quote"])==1,"Lot literal mismatch")
        for r in lot["held"]:
            s=refs[r["chapter"]];raw=g.read(ROOT,s["path"],s["sha256"]).decode("utf-8")
            require(r["source_sha256"]==s["sha256"] and raw.count(r["quote"])==1,"Held quote mismatch")
        require(g.verify(ROOT)==before_authority,"Authority changed")
        print("CONVERGENCE7_LOT "+json.dumps({"status":"PASS","before_unknown":old_count,"after_unknown":new_count,"slots":len(new["characters"])*len(FIELDS),"before_annotations":old["curated_extractions"],"after_annotations":new["curated_extractions"],"before_audit_ns":b["elapsed_ns"],"after_audit_ns":t,"gained":gained,"enriched":enriched,"conflicts":conflicts,"held":len(lot["held"]),"source_count":pa["sources_checked"],"field_claim_labels":pa["field_claim_labels"],"identity_reconciliations":len(new["identity_reconciliations"]),"history_preserved":True,"canon_changed":False,"certified":False},sort_keys=True))
    finally:subprocess.run(["git","worktree","remove","--force",str(target)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
if __name__=="__main__":
    if len(sys.argv)>1:print(json.dumps(baseline(Path(sys.argv[1])),sort_keys=True))
    else:run()
