"""Director-only field inventory and present-cursor view. No inferred state changes."""
from collections import Counter
from copy import deepcopy
from .core import require, digest
from .guardian import norm
from . import github_store as g
from .engine6_codex import FIELDS, from_campaign, validate_profile

# These are fields whose distinct values can indicate a possible identity discrepancy.
# Even here, different source descriptions do not necessarily contradict.
IDENTITY_FIELDS={"name","age_years","adult","species","origin","height","eyes"}

def field_review(profile,chapter_by_path,current_path):
    validate_profile(profile)
    result={}
    for f in FIELDS:
        claims=profile["fields"][f]
        dated=[(chapter_by_path[c["source"]["path"]],c) for c in claims if c["source"]["path"] in chapter_by_path]
        latest=max((n for n,_ in dated),default=None)
        distinct={c["value_sha256"] for c in claims}
        status="UNKNOWN" if not claims else "EVIDENCE_PRESENT_NOT_CURRENT_CERTAINTY"
        if len(distinct)>1 and f in IDENTITY_FIELDS:status="MULTIPLE_VALUES_REVIEW"
        result[f]={"status":status,"claims":len(claims),"distinct_values":len(distinct),
                   "last_dated_chapter":latest,"cursor_snapshot_claims":sum(c["source"]["path"]==current_path for c in claims),
                   "claim_refs":[{"source":deepcopy(c["source"]),"pointer":c["pointer"],"value_sha256":c["value_sha256"],
                                  "classification":c["classification"]} for c in claims]}
    return {"name":profile["name"],"identity_status":profile["identity_status"],"presence":"NOT_INFERRED",
            "fields":result,"unknown_count":sum(x["status"]=="UNKNOWN" for x in result.values()),
            "inventory_complete":False,"semantic_review":"OPERATOR_EVIDENCE_NOT_INDEPENDENT"}

def inventory_view(base,delta,baseline_ref,cursor_ref):
    """Preserve exact labels. Never infer identity from fuzzy matching or a count from a delta."""
    entries={}
    for i,row in enumerate(base["items"]):
        id=row["id"];require(id not in entries,"Duplicate baseline item ID")
        entries[id]={"name":row["name"],"historical_status":row["status"],"last_recorded_location":row["last_known_location"],
                     "source":deepcopy(baseline_ref),"pointer":"/items/"+str(i),"current_status":"NOT_RECONFIRMED_AT_CURSOR",
                     "quantity":None}
    for id in delta.get("reviewed_confirmed",[]):
        require(id in entries,"Unknown reviewed baseline item")
        entries[id]["current_status"]="REVIEWED_RETAINED_NOT_EXACT_QUANTITY"
    for id in delta.get("pending_location",[]):
        require(id in entries,"Unknown pending baseline item")
        entries[id]["current_status"]="LOCATION_UNKNOWN_NOT_LOSS"
    def group(k):
        return {"source":deepcopy(cursor_ref),"pointer":"/inventory_and_economy/current_delta/"+k,"value":deepcopy(delta.get(k))}
    return {"baseline_entries":entries,"wearing":group("wearing"),"carrying":group("carrying"),
            "new_owned_items":group("new_owned_items"),"removed_items":group("removed_items"),
            "third_party_documents":group("third_party_documents"),"pending_location":group("pending_location"),
            "reviewed_confirmed":group("reviewed_confirmed"),"exclusions":{"source":deepcopy(baseline_ref),"pointer":"/exclusions","value":deepcopy(base["exclusions"])},
            "total_balance":None,"stock_complete":False,"absence_not_inferred":True}

def build(root):
    h,_,idx,snap,_,_=g.load_head(root);c=from_campaign(root)
    require(h["head_sha256"]==c["head_sha256"],"Mixed HEAD")
    ref=h["resume_cursor"]["continuity"]
    chapters={h["canonical"]["state"]["path"]:"cap001",h["canonical"]["confirmed_prose"]["path"]:"cap001"}
    for d in idx["drafts"]:
        chapters[g.DRAFT+d["file_name"]]=d["id"]
        if d.get("continuity_file_name"):chapters[g.DRAFT+d["continuity_file_name"]]=d["id"]
    people={k:field_review(p,chapters,ref["path"]) for k,p in sorted(c["characters"].items())}
    invref=h["sources"]["inventory_baseline"];base=g.json_ref(root,invref)
    inventory=inventory_view(base,snap["inventory_and_economy"]["current_delta"],invref,ref)
    def current(parts,value):
        return {"source":deepcopy(ref),"pointer":parts,"value":deepcopy(value),"classification":"CURSOR_RECORD_NOT_CANON_PROMOTION"}
    rt=snap["runtime_state"];leg=rt["legendary"]
    result={"classification":"DIRECTOR_ONLY_CODEX_LIVE","head_sha256":h["head_sha256"],
            "chapter":h["resume_cursor"]["chapter"],"people":people,"inventory":inventory,
            "current_cursor":current("/last_scene",snap["last_scene"]),
            "current_locations":current("/discovered_locations",snap["discovered_locations"]),
            "current_pending":current("/pending",snap["pending"]),
            "current_knowledge":current("/runtime_state/knowledge",rt["knowledge"]),
            "typed_relations":current("/runtime_state/relations",rt["relations"]),
            "company":current("/runtime_state/legendary/company",leg["company"]),
            "romance":current("/runtime_state/legendary/romance",leg["romance"]),
            "known_item_deltas":current("/runtime_state/known_item_deltas",rt["known_item_deltas"]),
            "inventions":current("/runtime_state/legendary/inventions",leg["inventions"]),
            "historical_collection_counts":{k:len(v) for k,v in c["collections"].items()},
            "unknown_is_not_absent":True,"campaign_changed":False,"certified":False}
    require(g.verify(root)["head_sha256"]==h["head_sha256"],"Mixed HEAD")
    return result

def summary(root):
    x=build(root);p=x["people"];stats=Counter(v["status"] for row in p.values() for v in row["fields"].values())
    return {"status":"CODEX_LIVE_AUDIT_READY","head_sha256":x["head_sha256"],"chapter":x["chapter"],
            "groups":len(p),"slots":sum(len(row["fields"]) for row in p.values()),"field_status":dict(stats),
            "profiles":[{"name":row["name"],"unknown_slots":row["unknown_count"],"identity_status":row["identity_status"]} for row in p.values()],
            "baseline_items":len(x["inventory"]["baseline_entries"]),
            "pending_baseline_items":sum(v["current_status"]=="LOCATION_UNKNOWN_NOT_LOSS" for v in x["inventory"]["baseline_entries"].values()),
            "typed_knowledge_actors":len(x["current_knowledge"]["value"]),
            "typed_relations":len(x["typed_relations"]["value"]),
            "current_location_records":len(x["current_locations"]["value"]),
            "current_pending_records":len(x["current_pending"]["value"]),
            "historical_collection_counts":x["historical_collection_counts"],
            "independent_semantic_review":False,"campaign_changed":False,"certified":False}

if __name__=="__main__":
    import argparse,json
    p=argparse.ArgumentParser();p.add_argument("--root",default=".")
    print(json.dumps(summary(p.parse_args().root),ensure_ascii=False,sort_keys=True))
