"""Living-character review, derived from the verified legendary history.
Director-only, read-only; no new state, invented traits, or NPC action.
"""
from copy import deepcopy
import json
from .core import require, nonempty, ident
from .guardian import norm, evidence
from .legendary import FIELDS
from .engine6 import text_hash

IDENTITY = {"age_years","adult","species","origin"}
DIMENSIONS = {
    "appearance": {"height","build","hair","eyes","skin","face","distinctive_marks","attire","bearing"},
    "identity": IDENTITY,
    "voice": {"voice"},
    "psychology": {"personality","boundaries"},
    "autonomy": {"goals","skills"},
}

def living_profiles(history, expected, documents):
    """Rebuild per-field provenance; an omitted field is unknown, not a blank trait."""
    profiles, seen = {}, set()
    for row in history:
        if row.get("kind") != "profile":
            continue
        rid = ident(row["id"])
        require(rid not in seen, "Duplicate profile record")
        seen.add(rid)
        chapter = row["chapter"]
        require(chapter in documents, "Missing profile chapter")
        doc = documents[chapter]
        require(text_hash(doc["text"]) == doc["sha256"], "Profile source hash mismatch")
        quote = evidence(doc["text"],row["evidence"])
        key = norm(row["person"])
        profile = profiles.setdefault(key,{"name":row["person"],"fields":{},"evidence":{}})
        require(norm(profile["name"]) == key, "Identity mismatch")
        fields = row["fields"]
        require(isinstance(fields,dict) and fields and set(fields)<=FIELDS, "Invalid profile fields")
        for field,value in fields.items():
            prior = profile["fields"].get(field)
            if field in IDENTITY and prior is not None and prior != value:
                require(row.get("correction") is True and isinstance(row.get("authorization"),str) and row["authorization"].strip(), "Unapproved identity change")
            if field=="age_years":
                require(value is None or (type(value) is int and value>=0), "Invalid age")
            elif field=="adult":
                require(value is None or type(value) is bool, "Invalid adulthood")
            elif field in ("goals","skills","boundaries"):
                require(isinstance(value,list) and all(isinstance(x,str) and x.strip() for x in value), "Invalid profile list")
            else:
                require(value is None or isinstance(value,str) and value.strip(), "Invalid profile text")
            profile["fields"][field]=deepcopy(value)
            start=doc["text"].find(quote)
            profile["evidence"][field]={"record":rid,"chapter":chapter,"path":doc["path"],"sha256":doc["sha256"],"span":[start,start+len(quote)],"quote":quote,"classification":"DRAFT_NON_CANON"}
        age,adult=profile["fields"].get("age_years"),profile["fields"].get("adult")
        require(age is None or adult is None or adult==(age>=18), "Inconsistent adulthood")
    require(set(profiles)==set(expected), "Profile history coverage mismatch")
    for key,p in profiles.items():
        require(p["fields"]==expected[key]["fields"] and norm(expected[key]["name"])==key, "Profile projection mismatch")
        p["name"]=expected[key]["name"]
        p["unknown_fields"]=sorted(k for k in FIELDS if p["fields"].get(k) is None)
        p["dimensions"]={d:{"recorded":sorted(k for k in fields if p["fields"].get(k) is not None),
                             "unknown":sorted(k for k in fields if p["fields"].get(k) is None)}
                         for d,fields in DIMENSIONS.items()}
        p["romance_eligibility_established"]=type(p["fields"].get("age_years")) is int and p["fields"]["age_years"]>=18 and p["fields"].get("adult") is True
        p["presence"]="NOT_INFERRED"
    return profiles

def directed_relationships(relations, at):
    require(type(at) is int and at>=0,"Invalid cursor")
    out=[]
    for source,targets in sorted(relations.items()):
        ident(source)
        for target,rows in sorted(targets.items()):
            ident(target); require(source!=target and isinstance(rows,list),"Invalid relation")
            previous=-1
            for row in rows:
                require(row["from"]==source and row["to"]==target,"Direction mismatch")
                t=row["at"]
                require(type(t) is int and previous<=t<=at,"Relation time mismatch")
                previous=t
                nonempty(row["change"]);nonempty(row["reason"]);ident(row["source"])
                out.append(deepcopy(row))
    return out

def from_campaign(root):
    from . import github_store as g, runtime, guardian, legendary
    g.verify(root)
    h,_,idx,snap,_,_=g.load_head(root)
    st=legendary.state(snap)
    docs={}
    needed={r["chapter"] for r in st["history"] if r.get("kind")=="profile"}
    for d in idx["drafts"]:
        if d["id"] in needed:
            path=g.DRAFT+d["file_name"]
            docs[d["id"]]={"path":path,"sha256":d["sha256"],"text":g.read(root,path,d["sha256"]).decode("utf-8")}
    profiles=living_profiles(st["history"],st["profiles"],docs)
    at=guardian.scene_minute(snap["last_scene"])
    relations=directed_relationships(runtime.fresh_state(snap)["relations"],at)
    # Existing company/romance state is authoritative; profile eligibility is not consent.
    return {"classification":"DIRECTOR_ONLY_NOT_PLAYER_KNOWLEDGE","head_sha256":h["head_sha256"],
            "profiles":profiles,"directed_relationships":relations,
            "company":deepcopy(st["company"]),"romance":deepcopy(st["romance"]),
            "snapshot_ref":deepcopy(h["resume_cursor"]["continuity"]),
            "new_events":False,"semantic_review_required":True}

def summary(root):
    p=from_campaign(root)
    return {"status":"LIVING_PROFILES_SHADOW_READY","head_sha256":p["head_sha256"],
            "profiles":len(p["profiles"]),"directed_relationships":len(p["directed_relationships"]),
            "unknown_fields":sum(len(x["unknown_fields"]) for x in p["profiles"].values()),
            "campaign_changed":False,"semantic_review_required":True}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--root",default=".")
    print(json.dumps(summary(p.parse_args().root),ensure_ascii=False))
