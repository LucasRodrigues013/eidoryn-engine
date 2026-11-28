"""Read-only operator handoff for real journey use; no alternate runtime or ledger."""
import argparse
import json
from eidoryn.core import require, digest
from eidoryn import engine6_operational as op
from engine7_shadow_bridge import prepared_context

def handoff(root, chapter=None):
    """Director-only bundle; no choice manufactured, no narrative generated."""
    cfg=op.config(root)
    require(cfg["mode"]=="shadow","Use legacy runtime when shadow disabled")
    before=op.authority(root)
    h,_,_,snap,menu,_=op.g.load_head(root)
    require(h["head_sha256"]==before["head_sha256"],"Mixed HEAD")
    require(menu.get("selected") is None and menu.get("free_action") is True,"Player agency")
    nxt=f"cap{op.g.chapter_num(before['chapter'])+1:03}"
    require(chapter is None or chapter==nxt,"Not next chapter")
    # Preserve the existing bridge contract, do not tune or promote its retrieval.
    advisory=None
    if chapter is not None:
        concept=prepared_context(root,chapter,"concept")
        exact=prepared_context(root,chapter,"exact_mix")
        for k in ("authority","request_sha256","preparation_sha256","required_legacy_reviews","required_candidate_reviews"):
            require(concept[k]==exact[k],"Incompatible advisory: "+k)
        require(concept["authority"]==before,"Mixed advisory HEAD")
        advisory={"concept":concept,"exact_mix":exact,"semantic_review_required":True}
    living=op.live.build(root)
    people=op.people.from_campaign(root)
    world=op.world.from_campaign(root)
    for part in (living,people,world):
        require(part["head_sha256"]==before["head_sha256"],"Mixed component HEAD")
    policies=op.g.obj(root,"config/author_policies.json")
    out={"classification":"DIRECTOR_ONLY_JOURNEY_HANDOFF_NOT_NARRATED_FACT",
         "authority":before,"next_chapter":nxt,
         "status":"AWAITING_REAL_CHOICE" if advisory is None else "REAL_PREPARATION_REVIEW_REQUIRED",
         "menu":menu,"cursor_ref":h["resume_cursor"]["continuity"],
         "travel_plan":snap["travel_plan"],"open_threads":snap["open_threads"],
         "codex_live":living,"people":people,"world":world,
         "author_policies":policies,"power_contract_ref":h["sources"]["power_contract"],
         "editorial_ref":h["sources"]["editorial"],
         "narrative_reviews":list(op.narrative.DIMENSIONS),
         "adaptation":op.adaptive.readiness(),"advisory":advisory,
         "rules":["Historical claims are not current presence, custody or actor knowledge.",
                  "Director-only evidence must not be disclosed as player knowledge.",
                  "Review conflicting values and source references before using them.",
                  "Autonomous proposals are not events; respect existing runtime and actual authorization.",
                  "Unknown is not absent; preserve all five powers and player agency.",
                  "No forced combat, romance, travel or assumed decision."],
         "choice_executed":False,"campaign_changed":False,"production_activated":op.g.obj(root,op.g.MOTOR).get("engine6_active") is True,
         "qualification":"HOLD"}
    op._same_head(root,before)
    return {**out,"handoff_sha256":digest(out)}

def safe_summary(x):
    """Only non-sensitive counts, flags and digests for public CI."""
    a=x["advisory"];v=x["codex_live"]
    return {"authority":x["authority"],"next_chapter":x["next_chapter"],"status":x["status"],
            "option_count":len(x["menu"]["options"]),"free_action":x["menu"]["free_action"],
            "character_groups":len(v["people"]),"known_slots":sum(sum(f["status"]!="UNKNOWN" for f in p["fields"].values()) for p in v["people"].values()),
            "pending":len(v["current_pending"]["value"]),"typed_knowledge_actors":len(v["current_knowledge"]["value"]),
            "world_fronts":len(x["world"]["fronts"]),"review_dimensions":len(x["narrative_reviews"]),
            "protected_powers":len(x["author_policies"]["skills"]),
            "advisory":None if a is None else {m:{"digest":a[m]["advisory_sha256"],"evidence_count":len(a[m]["evidence"]),"characters":a[m]["used_characters"]} for m in ("concept","exact_mix")},
            "handoff_sha256":x["handoff_sha256"],"choice_executed":x["choice_executed"],
            "campaign_changed":x["campaign_changed"],"production_activated":x["production_activated"],"qualification":x["qualification"]}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--root",default=".")
    p.add_argument("--chapter")
    a=p.parse_args()
    try:
        print(json.dumps(safe_summary(handoff(a.root,a.chapter)),ensure_ascii=False,sort_keys=True))
    except Exception:
        raise SystemExit("Journey handoff refused or failed; no activation or narrative.") from None
