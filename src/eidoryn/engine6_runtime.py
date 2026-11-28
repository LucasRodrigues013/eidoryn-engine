"""Official Engine 6 orchestration; legacy runtime remains sole transactional validator."""
import argparse
import json
from pathlib import Path
from copy import deepcopy
from .core import require,digest
from . import github_store as g,runtime
from .engine6_codex import from_campaign
from .engine6_codex_history import transition

VERSION="6.0.0+editorial.1.7.0"
ENTRY="eidoryn.engine6_runtime"
SUPPLEMENT="campaign/engine6_preparations/"
POLICY="docs/operations/ENGINE_6_ACTIVE.md"
PROMPT="docs/operations/PROMPT_RETOMADA_ENGINE_6.md"
PINNED=("config/ENGINE_6_CANDIDATE.json","config/ENGINE_6_CODEX.json","config/author_policies.json",
        "config/PUBLICATION_POLICY.json","data/engine6/codex-literary-extraction.json",
        "data/engine6/codex-identity-reconciliation.json","scripts/engine6_journey.py",
        "scripts/engine7_shadow_bridge.py",POLICY,PROMPT)

def pins(root):
    return sorted(set(PINNED)|{p.relative_to(root).as_posix() for p in (root/"src/eidoryn").glob("engine6*.py")})

def verify(root):
    root=Path(root)
    v=g.verify(root);h=g.obj(root,g.HEAD);m=g.obj(root,g.MOTOR)
    require(m.get("engine_version")==VERSION and m.get("default_entrypoint")==ENTRY and m.get("engine6_active") is True,
            "Engine 6 is not the active default")
    require(m.get("class7_qualification")=="HOLD" and m.get("chat_hook") is False and m.get("canon_promotion") is False,
            "Invalid activation contract")
    require(m.get("preparation_supplement_path")==SUPPLEMENT and m.get("retrieval_modes")==["concept","exact_mix"],"Invalid preparation contract")
    a=h["engine6_activation"];require(a["entrypoint"]==ENTRY and a["canon_advanced"] is False,"Invalid HEAD activation")
    for path in pins(root):
        require(h["sources"].get("engine6:"+path)==g.ref(root,path),"Unpinned Engine 6 source: "+path)
    for n in range(g.chapter_num(a["chapter_after"])+1,g.chapter_num(v["chapter"])+1):
        ch=f"cap{n:03}";r=g.obj(root,SUPPLEMENT+ch+".json");receipt=g.obj(root,g.RECEIPTS+ch+".json")
        require(r["record_sha256"]==digest({k:x for k,x in r.items() if k!="record_sha256"}),"Supplement seal invalid")
        require(receipt["engine6_preparation_sha256"]==r["record_sha256"] and receipt["runtime_request_sha256"]==r["request_sha256"] and receipt["runtime_preparation_record_sha256"]==r["legacy_record_sha256"] and receipt["previous_head_sha256"]==r["head_sha256"],"Supplement history mismatch")
    return {**v,"engine_version":VERSION,"default_entrypoint":ENTRY,"class7_qualification":"HOLD"}

def activate(root,baseline):
    """Run only in disposable release checkout, never on an advancing campaign."""
    root=Path(root);baseline=Path(baseline);old=g.verify(baseline)
    for path in (g.HEAD,g.MOTOR,g.RESUME):
        require(g.read(root,path)==g.read(baseline,path),"Migration base changed: "+path)
    h=g.obj(root,g.HEAD);before=deepcopy(h)
    require(h["editorial_version"]=="1.7.0" and h["resume_cursor"]["chapter"]=="cap033","Unexpected release baseline")
    require(not (root/runtime.REQUEST/"cap034.json").exists() and not (root/runtime.PREP/"cap034.json").exists(),"Pending request: reconcile before activation")
    old_codex=from_campaign(baseline)
    h["sources"]["runtime_instructions"]=g.ref(root,"AGENTS.md")
    h["sources"]["runtime_workflow"]=g.ref(root,".github/workflows/eidoryn-autosave.yml")
    for path in pins(root):h["sources"]["engine6:"+path]=g.ref(root,path)
    h.update(previous_head_sha256=h["head_sha256"],engine_version=VERSION,
             engine6_activation={"entrypoint":ENTRY,"chapter_after":old["chapter"],"canon_advanced":False,"class7_qualification":"HOLD"})
    m=g.obj(root,g.MOTOR);m.update(engine_version=VERSION,default_entrypoint=ENTRY,engine6_active=True,
         class7_qualification="HOLD",preparation_supplement_path=SUPPLEMENT,retrieval_modes=["concept","exact_mix"],
         legacy_transaction_authority="eidoryn.runtime",activation_policy=POLICY,resume_prompt=PROMPT)
    h=g.sealed(h);g.put(root,g.MOTOR,g.encode(m),True);g.put(root,g.HEAD,g.encode(h),True);g.put(root,g.RESUME,g.encode(g.packet(root)),True)
    for k in ("canonical","revision","last_committed_chapter","checkpoint_sha256","drafts_not_canon","resume_cursor","editorial_activation","guardian_activation","runtime_activation","legendary_activation"):
        require(h[k]==before[k],"Campaign changed during activation: "+k)
    new=from_campaign(root);transition(old_codex,new)
    require(old_codex["characters"]==new["characters"] and old_codex["collections"]==new["collections"],"Codex data changed on activation")
    return verify(root)

def record(root,ch):
    from engine6_journey import handoff
    x=handoff(root,ch);a=x["advisory"];prep=g.obj(root,runtime.PREP+ch+".json")
    require(a is not None and a["concept"]["preparation_sha256"]==prep["preparation_sha256"],"Missing integrated review")
    def refs(mode):
        z=a[mode]
        return {"advisory_sha256":z["advisory_sha256"],"used_characters":z["used_characters"],
                "evidence":[{k:r[k] for k in ("source","source_sha256","span","classification","layer","provenance")} for r in z["evidence"]]}
    body={"schema":"eidoryn/engine6-preparation/1.0","classification":"DIRECTOR_ONLY_REFERENCES_NOT_ACTOR_KNOWLEDGE",
          "chapter":ch,"head_sha256":x["authority"]["head_sha256"],"request_sha256":a["concept"]["request_sha256"],
          "preparation_sha256":prep["preparation_sha256"],"legacy_record_sha256":digest(prep),
          "handoff_sha256":x["handoff_sha256"],"cursor_ref":x["cursor_ref"],
          "concept":refs("concept"),"exact_mix":refs("exact_mix"),"required_narrative_reviews":x["narrative_reviews"],
          "semantic_review_required":True,"choice_executed":False,"canon_advanced":False}
    return {**body,"record_sha256":digest(body)}

def prepare(root):
    root=Path(root);v=verify(root)
    # A submitted chapter must already have had both preparations before generation.
    for p in sorted((root/g.INBOX).glob("cap*.json")):
        if not (root/g.RECEIPTS/p.name).exists():
            require((root/SUPPLEMENT/p.name).is_file(),"Engine 6 preparation must precede submission")
    runtime.prepare_pending(root);new=[]
    ch=f"cap{g.chapter_num(v['chapter'])+1:03}"
    if (root/runtime.REQUEST/(ch+".json")).exists():
        r=record(root,ch);path=SUPPLEMENT+ch+".json"
        if (root/path).exists():require(g.obj(root,path)==r,"Engine 6 preparation changed")
        else:g.put(root,path,g.encode(r));new.append(r["record_sha256"])
    require(verify(root)==v,"Preparation changed narrative authority")
    return new

def process(root):
    root=Path(root);prepare(root);out=[]
    for p in sorted((root/g.INBOX).glob("cap*.json")):
        s=json.loads(p.read_bytes());require(p.name==s["chapter"]+".json","Invalid submission name")
        rp=g.RECEIPTS+p.name
        if (root/rp).exists():
            require(g.obj(root,rp)["submission_sha256"]==digest(s),"Historical submission changed")
            continue
        x=g.obj(root,SUPPLEMENT+p.name);require(x["head_sha256"]==g.obj(root,g.HEAD)["head_sha256"],"Stale Engine 6 preparation")
        old=from_campaign(root);result=g.apply(root,s);new=from_campaign(root);transition(old,new)
        receipt=g.obj(root,rp);receipt["engine6_preparation_sha256"]=x["record_sha256"];g.put(root,rp,g.encode(receipt),True)
        verify(root);out.append(result)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=("verify","prepare","process","resume","activate"));p.add_argument("--root",default=".");p.add_argument("--baseline")
    a=p.parse_args()
    if a.command=="activate":require(a.baseline is not None,"Verified baseline required");out=activate(a.root,a.baseline)
    elif a.command=="resume":verify(a.root);out=g.packet(a.root)
    else:out={"verify":verify,"prepare":prepare,"process":process}[a.command](a.root)
    print(json.dumps(out,ensure_ascii=False,sort_keys=True))

if __name__=="__main__":main()
