"""Integrated advisory entry point, never an alternate campaign writer.
Legacy runtime remains the authority for preparation, validation and persistence.
"""
from pathlib import Path
import json
from .core import require, digest, exact_keys, nonempty
from .engine6 import text_hash, METRICS, qualification
from .engine6_ai import rank, context_pack
from . import github_store as g, runtime, engine6_context as memory
from . import engine6_people as people, engine6_world as world
from . import engine6_narrative as narrative, engine6_design as design
from . import engine6_adaptive as adaptive, engine6_codex as codex, engine6_codex_live as live

CONFIG="config/ENGINE_6_CANDIDATE.json"
BASE="48cd6ccefa86c38d4f74c11c2a30f1e8e9c8ddbf"

def config(root):
    c=g.obj(root,CONFIG)
    exact_keys(c,("schema","name","mode","qualification","production_activated","baseline_commit",
                  "rollback_runtime","runtime_authority","retrieval","learned_model_activated",
                  "character_budget","request_preparation_required","canon_promotion","chat_hook"))
    require(c["schema"]=="eidoryn/engine6-candidate/1.0" and c["name"]=="EIDORYN ENGINE 6","Invalid candidate config")
    require(c["mode"] in ("shadow","legacy") and c["qualification"]=="HOLD","Unqualified activation forbidden")
    require(c["baseline_commit"]==BASE and c["rollback_runtime"]=="eidoryn.runtime" and c["runtime_authority"]==g.MOTOR,"Authority mismatch")
    require(c["retrieval"] in ("lexical","concept") and type(c["character_budget"]) is int and 1<=c["character_budget"]<=50000,"Invalid retrieval policy")
    for k in ("production_activated","learned_model_activated","canon_promotion","chat_hook"):require(c[k] is False,"Forbidden activation")
    require(c["request_preparation_required"] is True,"Preparation required")
    return c

def authority(root):
    v=g.verify(root);h,_,_,_,menu,prose=g.load_head(root)
    return {"head_sha256":v["head_sha256"],"revision":h["revision"],"chapter":h["resume_cursor"]["chapter"],
            "checkpoint_sha256":h["checkpoint_sha256"],"cursor_sha256":digest(h["resume_cursor"]),
            "source_manifest_sha256":digest(h["sources"]),"menu_sha256":digest(menu),
            "prose_sha256":text_hash(prose.decode("utf-8")),"motor_sha256":text_hash(g.read(root,g.MOTOR).decode("utf-8")),
            "resume_sha256":text_hash(g.read(root,g.RESUME).decode("utf-8")),
            "canon_advanced":False}

def match_preparation(request,stored,recomputed,head_sha256):
    require(stored==recomputed,"Preparation readback differs from authoritative runtime")
    require(stored["head_sha256"]==head_sha256 and stored["request_sha256"]==digest(request),"Request/head mismatch")
    require(stored["preparation_sha256"]==digest({k:v for k,v in stored.items() if k!="preparation_sha256"}),"Preparation digest mismatch")
    return stored["preparation_sha256"]

def _same_head(root,before):
    require(authority(root)==before,"Campaign changed during advisory operation")

def resume(root):
    """No choice is inferred; only a compact verified recovery receipt is emitted."""
    c=config(root);before=authority(root)
    out={"authority":before,"mode":c["mode"],"production_runtime":"eidoryn.runtime",
         "choice_executed":False,"campaign_changed":False,"qualification":"HOLD"}
    if c["mode"]=="shadow":
        ctx=memory.from_campaign(root)
        out["memory"]={"source_count":len(ctx.provenance),"head_sha256":ctx.head_sha256}
        out["people"]=people.summary(root)
        out["world"]=world.summary(root)
        out["narrative"]=narrative.from_campaign(root)
        out["design"]=design.summary(root)
        out["adaptation"]=adaptive.readiness()
        out["codex"]=codex.summary(root)
        out["codex_live"]={k:v for k,v in live.summary(root).items() if k!="profiles"}
        for key in ("memory","people","world","narrative","codex","codex_live"):
            require(out[key]["head_sha256"]==before["head_sha256"],"Mixed HEAD")
    _same_head(root,before)
    return out

def prepared_context(root,chapter):
    """Requires a real, already persisted request and preparation, never creates either.
    Returns director-only advisory evidence; not for direct public/player display.
    """
    c=config(root);require(c["mode"]=="shadow","Advisory disabled; use existing runtime")
    before=authority(root);h,_,_,_,menu,_=g.load_head(root)
    require(chapter==f"cap{g.chapter_num(before['chapter'])+1:03}","Not next chapter")
    req=g.obj(root,runtime.REQUEST+chapter+".json")
    stored=g.obj(root,runtime.PREP+chapter+".json")
    pin=match_preparation(req,stored,runtime.build_preparation(root,req),before["head_sha256"])
    intent=runtime.choice_intent(menu,req["choice"])
    ctx=memory.from_campaign(root);require(ctx.head_sha256==before["head_sha256"],"Mixed HEAD")
    records=rank(ctx.index,intent,"director",ctx.at,limit=100,mode=c["retrieval"])
    pack=context_pack(records,c["character_budget"])
    codex_view=codex.summary(root)
    require(codex_view["head_sha256"]==before["head_sha256"],"Mixed Codex HEAD")
    payload={"classification":"DIRECTOR_ONLY_ADVISORY_NOT_NARRATED_FACT",
             "codex_summary":codex_view,
             "authority":before,"preparation_sha256":pin,"request_sha256":digest(req),
             "retrieval":c["retrieval"],"used_characters":pack["used_characters"],
             "omitted":list(pack["omitted"]),
             "evidence":[{"id":r.id,"text":r.text,"classification":r.kind,"layer":r.layer,
                          "source":r.source,"source_sha256":r.source_sha256,"span":[r.start,r.end],
                          "provenance":ctx.provenance[r.source]} for r in pack["records"]],
             "required_legacy_reviews":stored["brief"]["required_review_modules"],
             "required_candidate_reviews":list(narrative.DIMENSIONS),
             "choice_executed":False,"campaign_changed":False,"model_activated":False}
    _same_head(root,before)
    return {**payload,"advisory_sha256":digest(payload)}

def assessment():
    return {"status":"HOLD","qualification":qualification({},None,None,False),
            "requirements":{k:{"target":v,"population":"independent representative cases","status":"UNMEASURED"} for k,v in METRICS.items()},
            "release_authorized":False,"production_activated":False}

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("command",choices=["authority","resume","assessment","prepared-summary"])
    p.add_argument("--root",default=".");p.add_argument("--chapter")
    a=p.parse_args()
    if a.command=="authority":out=authority(a.root)
    elif a.command=="resume":out=resume(a.root)
    elif a.command=="assessment":out=assessment()
    else:
        x=prepared_context(a.root,nonempty(a.chapter))
        out={k:x[k] for k in ("classification","authority","preparation_sha256","request_sha256","retrieval","used_characters","advisory_sha256","choice_executed","campaign_changed")}
        out["evidence_count"]=len(x["evidence"])
    print(json.dumps(out,ensure_ascii=False,sort_keys=True))

if __name__=="__main__":main()
