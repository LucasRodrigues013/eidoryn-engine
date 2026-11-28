"""Unified, read-only historical Codex. Claims are source-bound; no invented values.
A name group is a retrieval aid, not proof that every record denotes one identity.
"""
from copy import deepcopy
from collections import defaultdict
import json
from .core import require, digest, nonempty
from .guardian import norm
from . import github_store as g

FIELDS=tuple(["name","aliases","identifiers","age_years","adult","species","origin","appearance","height","build","hair","eyes","skin","face","distinctive_marks","attire","bearing","role","personality","temperament","values","beliefs","goals","ambitions","fears","vulnerabilities","desires","contradictions","history","mannerisms","vocabulary","voice","competencies","abilities","boundaries","knowledge","relationships","inventory_resources","location_agenda","physical_emotional"])
RECOVERY_FRAGMENTS={"Laira Senn":{"role":"cartógrafa","species":"elyriana","height":"alta","build":"esguia","hair":"cabelo claro em trança com couro verde","appearance":"orelhas alongadas","skin":"pele dourada","distinctive_marks":"cicatriz sobrancelha esquerda","eyes":"olhos verdes","attire":"botas com barro","voice":"voz clara","competencies":"trabalha com medições e fontes datadas","relationships":"conhece Dami"},"Selka Nár":{"role":"transportadora","species":"ferina","height":"alta","build":"forte","eyes":"olhos dourados","appearance":"orelhas felinas com tufos, pelagem escura junto rosto, cauda curta","attire":"colete de couro camisa verde","distinctive_marks":"cicatriz antebraço","voice":"voz grave","personality":"pragmática","relationships":"grata pelo resgate","knowledge":"não conhece origem CREATION"},"Barek Dol":{"species":"dhorin","height":"baixo","build":"largo","appearance":"barba castanho-avermelhada rente","distinctive_marks":"marca nariz","attire":"avental couro camisa azul","role":"responsável Terceiro Moinho","competencies":"explica condução, retorno, desgaste"},"Tarvek":{"species":"dhorin","location_agenda":"na biblioteca"}}
CONFIG="config/ENGINE_6_CODEX.json"
CATEGORIES=("characters","locations","objects","environment","points","relationships","knowledge",
            "events","inventory","routes","institutions","chronology","pending")
DIRECT={"name":"name","aliases":"aliases","id":"identifiers","npc_id":"identifiers",
        "age":"age_years","age_years":"age_years","adult":"adult","species":"species","origin":"origin",
        "appearance":"appearance","description":"appearance","height":"height","height_m":"height",
        "build":"build","hair":"hair","eyes":"eyes","skin":"skin","face":"face",
        "distinctive_marks":"distinctive_marks","attire":"attire","bearing":"bearing","role":"role",
        "importance":"role","personality":"personality","temperament":"temperament","values":"values",
        "beliefs":"beliefs","goals":"goals","determinations":"goals","ambitions":"ambitions","fears":"fears",
        "vulnerabilities":"vulnerabilities","desires":"desires","contradictions":"contradictions",
        "history":"history","notable_change":"history","relationship_history":"relationships",
        "mannerisms":"mannerisms","vocabulary":"vocabulary","voice":"voice","voice_baseline":"voice",
        "competencies":"competencies","experience":"competencies","skills":"abilities","abilities":"abilities",
        "selected_skill":"abilities","boundaries":"boundaries","personal_boundaries":"boundaries",
        "knowledge":"knowledge","secrets":"knowledge","private_motives":"knowledge","relationship_to_elion":"relationships",
        "inventory":"inventory_resources","resources":"inventory_resources","location":"location_agenda",
        "location_context":"location_agenda","agenda":"location_agenda","physical":"physical_emotional",
        "emotional":"physical_emotional","conflicts":"history","loyalties":"relationships"}

def pointer(parts):
    return "".join("/"+str(x).replace("~","~0").replace("/","~1") for x in parts)

def at(doc,parts):
    for x in parts:doc=doc[x]
    return doc

def empty_profile(name):
    return {"name":nonempty(name),"fields":{f:[] for f in FIELDS},"records":[],
            "identity_status":"NAME_GROUP_NOT_IDENTITY_PROOF","presence":"NOT_INFERRED"}

class Codex:
    def __init__(self):
        self.sources={};self.people={};self.collections={k:[] for k in CATEGORIES if k!="characters"}
    def source(self,ref,doc):
        require(ref["path"] not in self.sources or self.sources[ref["path"]][0]==ref,"Conflicting source reference")
        self.sources[ref["path"]]=(deepcopy(ref),doc)
        return ref["path"]
    def claim(self,path,parts,classification):
        ref,doc=self.sources[path];v=deepcopy(at(doc,parts))
        return {"source":deepcopy(ref),"pointer":pointer(parts),"classification":classification,
                "value_sha256":digest(v),"value":v,"visibility":"DIRECTOR_ONLY"}
    def person(self,name,path,parts,classification,fields=True):
        k=norm(name);p=self.people.setdefault(k,empty_profile(name))
        c=self.claim(path,parts,classification)
        p["records"].append(c)
        row=c["value"]
        if isinstance(row,dict) and fields:
            for key in row:
                f=DIRECT.get(key)
                if f and row[key] is not None and row[key]!=[] and row[key]!="":
                    self.add_field(p,f,path,parts+[key],classification)
        return p
    def add_field(self,p,field,path,parts,classification):
        require(field in FIELDS,"Unknown Codex field")
        c=self.claim(path,parts,classification)
        if c["value"] is not None and c["value"]!=[] and c["value"]!="":
            p["fields"][field].append(c)
    def record(self,category,path,parts,classification):
        require(category in self.collections,"Unknown category")
        self.collections[category].append(self.claim(path,parts,classification))
    def records(self,category,path,parts,classification):
        value=at(self.sources[path][1],parts)
        if isinstance(value,list):
            for i in range(len(value)):self.record(category,path,parts+[i],classification)
        elif isinstance(value,dict):
            for k in sorted(value):self.record(category,path,parts+[k],classification)
        else:self.record(category,path,parts,classification)
    def finish(self):
        ids=defaultdict(set)
        for k,p in self.people.items():
            p["identifiers"]=sorted({c["value"] for c in p["fields"]["identifiers"] if isinstance(c["value"],str)})
            for i in p["identifiers"]:ids[i].add(k)
            p["unknown_fields"]=[f for f in FIELDS if not p["fields"][f]]
            p["conflicting_identifier_candidates"]=len(p["identifiers"])>1
        collisions={i:sorted(k) for i,k in ids.items() if len(k)>1}
        for k,p in self.people.items():
            if p["conflicting_identifier_candidates"] or any(i in collisions for i in p["identifiers"]):
                p["identity_status"]="REVIEW_REQUIRED"
            validate_profile(p)
        return collisions

def validate_profile(p):
    require(set(p["fields"])==set(FIELDS),"All 40 slots required")
    require(bool(p["records"]),"No source for character")
    require(p["presence"]=="NOT_INFERRED","Presence cannot be inferred")
    for f,claims in p["fields"].items():
        require(isinstance(claims,list),"Claims must be a list")
        for c in claims:
            require(c["visibility"]=="DIRECTOR_ONLY" and c["value_sha256"]==digest(c["value"]),"Claim integrity")
            require(bool(c["source"]["path"]) and len(c["source"]["sha256"])==64,"Source required")
    require(p["unknown_fields"]==[f for f in FIELDS if not p["fields"][f]],"Unknown fields mismatch")
    return True

def claim_keys(p):
    return {digest(c) for c in p["records"]}|{digest(c) for rows in p["fields"].values() for c in rows}

def validate_transition(old,new):
    """Candidate acceptance check for reprojected snapshots; never changes state."""
    require(set(old)<=set(new),"Historical character disappeared")
    for key,p in new.items():
        validate_profile(p)
        if key in old:
            require({digest(c) for c in old[key]["records"]}<={digest(c) for c in p["records"]},"Historical source record removed")
            for field in FIELDS:
                require({digest(c) for c in old[key]["fields"][field]}<={digest(c) for c in p["fields"][field]},"Historical field claim removed or moved")
    return True

def from_campaign(root):
    g.verify(root);h,cp,idx,snap,_,_=g.load_head(root)
    policy=g.obj(root,CONFIG);require(tuple(policy["character_fields"])==FIELDS and policy["production_activated"] is False,"Codex config mismatch")
    c=Codex()
    def load(ref):return c.source(ref,g.json_ref(root,ref))
    canon=load(h["canonical"]["state"]);base=cp["state"]
    hero=base["protagonist"];p=c.person(hero["name"],canon,["protagonist"],"CONFIRMED_CHECKPOINT")
    for i,row in enumerate(base["player_relationships"]):
        person=c.person(row["name"],canon,["player_relationships",i],"CONFIRMED_CHECKPOINT",False)
        if row.get("npc_id"):c.add_field(person,"identifiers",canon,["player_relationships",i,"npc_id"],"CONFIRMED_CHECKPOINT")
        c.add_field(person,"name",canon,["player_relationships",i,"name"],"CONFIRMED_CHECKPOINT")
        c.add_field(person,"relationships",canon,["player_relationships",i],"CONFIRMED_CHECKPOINT")
        c.record("relationships",canon,["player_relationships",i],"CONFIRMED_CHECKPOINT")
    for field,cat in (("discovered_locations","locations"),("player_knowledge","knowledge"),("inventory","inventory"),
                      ("consequences","events"),("active_campaign_arcs","points")):
        if field in base:c.records(cat,canon,[field],"CONFIRMED_CHECKPOINT")
    historical=0;missing=[]
    for d in idx["drafts"]:
        if not d.get("continuity_file_name"):
            missing.append(d["id"]);continue
        ref={"path":g.DRAFT+d["continuity_file_name"],"sha256":d["continuity_sha256"]}
        path=load(ref);s=c.sources[path][1];historical+=1
        # Status stays stable between runs; latest cursor is separately indicated.
        cls="DRAFT_NON_CANON"
        for i,row in enumerate(s.get("characters",[])):
            if isinstance(row,dict) and row.get("name"):c.person(row["name"],path,["characters",i],cls)
        for field,cat in (("discovered_locations","locations"),("new_knowledge","knowledge"),("events","events"),
                          ("pending","pending"),("open_threads","points"),("scene_sequence","chronology")):
            if field in s:c.records(cat,path,[field],cls)
        if "last_scene" in s:c.record("chronology",path,["last_scene"],cls)
        # Preserve every earlier structured source, including facts that are no longer current.
        # Do not label an old current snapshot as a new fact on the next chapter.
        hero_group=c.people[norm(hero["name"])]
        if "inventory_and_economy" in s:
            c.add_field(hero_group,"inventory_resources",path,["inventory_and_economy"],cls)
            c.records("inventory",path,["inventory_and_economy"],cls)
            delta=s["inventory_and_economy"].get("current_delta",{})
            if "new_owned_items" in delta:
                c.records("objects",path,["inventory_and_economy","current_delta","new_owned_items"],cls)
        if isinstance(s.get("last_scene"),dict):
            for k,f in (("location","location_agenda"),("protagonist_state","physical_emotional")):
                if k in s["last_scene"]:c.add_field(hero_group,f,path,["last_scene",k],cls)
        rt=s.get("runtime_state",{});leg=rt.get("legendary",{})
        # The runtime explicitly reserves actor 'player' for the protagonist.
        # Preserve all typed individual records at each historical snapshot.
        for fid in sorted(rt.get("knowledge",{}).get("player",{})):
            row=rt["knowledge"]["player"][fid]
            require(row["knower"]=="player" and row["fact"]==fid,"Player knowledge identity mismatch")
            c.add_field(hero_group,"knowledge",path,["runtime_state","knowledge","player",fid],cls)
        for key in ("wearing","carrying","new_owned_items","removed_items","third_party_documents","pending_location"):
            delta=s.get("inventory_and_economy",{}).get("current_delta",{})
            if key in delta:c.records("inventory",path,["inventory_and_economy","current_delta",key],cls)

        for key,profile in sorted(leg.get("profiles",{}).items()):
            p=c.person(profile["name"],path,["runtime_state","legendary","profiles",key],cls,False)
            c.add_field(p,"name",path,["runtime_state","legendary","profiles",key,"name"],cls)
            for field in profile["fields"]:
                if field in DIRECT:c.add_field(p,DIRECT[field],path,["runtime_state","legendary","profiles",key,"fields",field],cls)
        for key,cat in (("relations","relationships"),("facts","knowledge"),("knowledge","knowledge"),("agenda","points"),
                        ("world_history","events"),("routes","routes"),("known_item_deltas","inventory"),("expeditions","points")):
            if key in rt:c.records(cat,path,["runtime_state",key],cls)
        for key in ("company","romance","reputation"):
            if key in leg:c.records("relationships",path,["runtime_state","legendary",key],cls)
        for key in ("inventions","setups","expeditions"):
            if key in leg:c.records("objects" if key=="inventions" else "points",path,["runtime_state","legendary",key],cls)
        if "guardian_state" in s:
            for key,cat in (("fronts","points"),("world_events","events"),("economy_ledger","inventory"),("big_events","events")):
                if key in s["guardian_state"]:c.records(cat,path,["guardian_state",key],cls)
    cur=h["resume_cursor"]["continuity"]["path"]
    require(cur in c.sources,"Current continuity absent")
    p=c.people[norm(hero["name"])]
    inv=load(h["sources"]["inventory_baseline"])
    c.records("objects",inv,["items"],"HISTORICAL_INVENTORY_BASELINE")
    c.add_field(p,"inventory_resources",inv,["items"],"HISTORICAL_INVENTORY_BASELINE")
    social=load(h["sources"]["social_dossiers"])
    for i,row in enumerate(c.sources[social][1]["npcs"]):
        cls="DOSSIER_"+row["source"]["class"].upper()
        p=c.person(row["name"],social,["npcs",i],cls)
        for key,f in (("goals","goals"),("concerns","fears"),("open_obligations","location_agenda"),("other_relationships","relationships")):
            # Concerns are not established fears; keep source vocabulary in pointer.
            if key=="concerns":continue
            c.add_field(p,f,social,["npcs",i,"life_outside_elion",key],cls)
        c.record("relationships",social,["npcs",i,"relationship_to_elion"],cls)
    mem=load(h["sources"]["recovery_memory"])
    for name,row in c.sources[mem][1]["characters"].items():
        p=c.person(name,mem,["characters",name],"HISTORICAL_ROUTE_PENDING")
        # Exact substrings of the preserved recovery summary, not new active-route facts.
        for field,quote in RECOVERY_FRAGMENTS.get(name,{}).items():
            claim=c.claim(mem,["characters",name,"description"],"HISTORICAL_ROUTE_PENDING_FRAGMENT")
            raw=claim["value"];start=raw.find(quote)
            require(start>=0 and raw.count(quote)==1,"Ambiguous historical description fragment")
            claim.update(value=quote,value_sha256=digest(quote),span_in_value=[start,start+len(quote)])
            p["fields"][field].append(claim)
    c.records("knowledge",mem,["knowledge"],"HISTORICAL_ROUTE_PENDING")
    c.records("pending",mem,["route_conflicts"],"HISTORICAL_ROUTE_PENDING")
    atlas=load(h["sources"]["atlas"])
    for key,cat in (("hierarchy","locations"),("routes","routes"),("environment_observations","environment"),("separate_political_authorities","institutions")):
        c.records(cat,atlas,[key],"ATLAS_SOURCE_NOT_VISIT")
    plan=load(h["sources"]["epic_architecture"])
    c.records("points",plan,["nodes"],"OPPORTUNITY_NOT_OCCURRED")
    collisions=c.finish()
    require(g.verify(root)["head_sha256"]==h["head_sha256"],"Mixed HEAD")
    result={"classification":"DIRECTOR_ONLY_DERIVED_CODEX","head_sha256":h["head_sha256"],
            "current_cursor":deepcopy(h["resume_cursor"]["last_scene"]),"characters":c.people,
            "collections":c.collections,"identity_collisions":collisions,"source_count":len(c.sources),
            "historical_snapshots":historical,"drafts_without_structured_snapshot":missing,
            "current_inventory_not_complete":True,"unknown_is_not_zero":True,"campaign_changed":False}
    from .engine6_codex_history import enrich
    return enrich(root,h,idx,result)

def summary(root):
    c=from_campaign(root);p=c["characters"]
    return {"status":"CODEX_SHADOW_READY","head_sha256":c["head_sha256"],"character_groups":len(p),
            "fields_per_group":len(FIELDS),"unknown_slots":sum(len(v["unknown_fields"]) for v in p.values()),
            "identity_review_groups":sum(v["identity_status"]=="REVIEW_REQUIRED" for v in p.values()),
            "collections":{k:len(v) for k,v in c["collections"].items()},"source_count":c["source_count"],
            "historical_snapshots":c["historical_snapshots"],"drafts_without_structured_snapshot":c["drafts_without_structured_snapshot"],
            "prose_chapters_read":len(c["literary_coverage"]),"literal_mentions":sum(x["mentions"] for x in c["literary_coverage"]),
            "curated_extractions":c["curated_extractions"],"held_extractions":c["held_extractions"],
            "reconciled_identity_groups":len(c["identity_reconciliations"]),"semantic_extraction_complete":False,
            "campaign_changed":False,"semantic_review_required":True}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",default=".")
    print(json.dumps(summary(p.parse_args().root),ensure_ascii=False,sort_keys=True))
