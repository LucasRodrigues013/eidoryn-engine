"""Audit every projected claim against pinned source bytes; semantic labels are advisory."""
import json,re
from collections import Counter
from .core import require,digest
from .engine6_codex import from_campaign,FIELDS
from . import github_store as g

def pointer_value(doc,pointer):
    require(isinstance(pointer,str),"Invalid JSON pointer")
    if pointer=="":return doc
    require(pointer.startswith("/"),"Invalid JSON pointer")
    for part in pointer[1:].split("/"):
        require(re.search(r"~(?![01])",part) is None,"Invalid JSON pointer escape")
        key=part.replace("~1","/").replace("~0","~")
        if isinstance(doc,list):
            require(re.fullmatch(r"0|[1-9][0-9]*",key) is not None and len(key)<=len(str(len(doc))),"Invalid array index")
            i=int(key);require(i<len(doc),"Array index out of range");doc=doc[i]
        else:
            require(isinstance(doc,dict) and key in doc,"Missing JSON pointer member")
            doc=doc[key]
    return doc

def verify_claim(root,c,cache):
    ref=c["source"];key=(ref["path"],ref["sha256"])
    if key not in cache:
        raw=g.read(root,*key).decode("utf-8")
        cache[key]=(raw,json.loads(raw) if ref["path"].endswith(".json") else None)
    raw,doc=cache[key]
    require(digest(c["value"])==c["value_sha256"],"Claim value digest mismatch")
    if "span" in c:
        a,b=c["span"];require(type(a) is int and type(b) is int and 0<=a<b<=len(raw) and raw[a:b]==c["quote"] and c["pointer"]==f"/literal/{a}:{b}","Literary span mismatch")
        return "LITERAL_OPERATOR_INTERPRETATION"
    value=pointer_value(doc,c["pointer"])
    if "span_in_value" in c:
        a,b=c["span_in_value"];require(type(a) is int and type(b) is int and isinstance(value,str) and 0<=a<b<=len(value) and value[a:b]==c["value"],"Historical fragment mismatch")
        return "HISTORICAL_ROUTE_PENDING"
    require(digest(value)==c["value_sha256"],"Structured claim mismatch")
    if c["pointer"].endswith("/private_motives"):return "DIRECTOR_MOTIVE_NOT_KNOWER_FACT" if value else "EMPTY_PRIVATE_MOTIVES_SOURCE_NOT_ABSENCE"
    if c["pointer"].endswith("/secrets"):return "DIRECTOR_SECRET_NOT_KNOWER_FACT"
    if c["classification"]=="HISTORICAL_ROUTE_PENDING" and c["pointer"].endswith("/description"):return "COMPOSITE_HISTORICAL_DESCRIPTION_NOT_FIELD_VERIFIED"
    if c["classification"].startswith("DOSSIER_"):return "DOSSIER_NOT_CURRENT_PRESENCE"
    if c["classification"]=="HISTORICAL_ROUTE_PENDING":return "HISTORICAL_ROUTE_PENDING"
    return "SOURCE_VALUE_VERIFIED_NOT_SEMANTIC_PROOF"

def audit(root):
    c=from_campaign(root);cache={};counts=Counter();profiles=[]
    for k,p in sorted(c["characters"].items()):
        fields={}
        for f in FIELDS:
            rows=p["fields"][f];types=Counter(verify_claim(root,r,cache) for r in rows);counts.update(types)
            fields[f]={"claims":len(rows),"labels":dict(types),"unknown":not rows}
        for r in p["records"]:verify_claim(root,r,cache)
        profiles.append({"name":p["name"],"fields":fields,"unknown_slots":sum(v["unknown"] for v in fields.values())})
    collections={}
    for k,rows in c["collections"].items():
        types=Counter(verify_claim(root,r,cache) for r in rows);collections[k]=dict(types)
    h,_,_,_,_,_=g.load_head(root)
    require(h["head_sha256"]==c["head_sha256"],"Mixed HEAD")
    ref=h["sources"]["social_dossiers"];dossier=g.json_ref(root,ref)
    motives=Counter()
    for i,row in enumerate(dossier["npcs"]):
        require(isinstance(row["private_motives"],list),"Unexpected motives shape")
        claim={"source":ref,"pointer":f"/npcs/{i}/private_motives","value":row["private_motives"],
               "value_sha256":digest(row["private_motives"]),"classification":"DOSSIER_DIRECTOR"}
        motives[verify_claim(root,claim,cache)]+=1
    # Preserve private motives in source records; never interpret them as actor knowledge.
    require(not any(r["pointer"].endswith("/private_motives") for p in c["characters"].values()
                    for r in p["fields"]["knowledge"]),"Private motives leaked into knowledge field")
    prior=g.obj(root,"evidence/engine6/codex-live-ci.json")["live"]
    comparison=None
    if prior["head_sha256"]==c["head_sha256"]:
        old={p["name"]:p["unknown_slots"] for p in prior["profiles"]}
        new={p["name"]:p["unknown_slots"] for p in profiles}
        require(set(old)<=set(new),"Historical identity missing")
        require(all(new[k]<=old[k] for k in old),"Previously evidenced field became unknown")
        comparison={"previous_unknown":sum(old.values()),"current_unknown":sum(new.values()),
                    "newly_evidenced_slots":sum(old[k]-new[k] for k in old),
                    "profiles":[{"name":k,"previous_evidenced":len(FIELDS)-old[k],
                                 "current_evidenced":len(FIELDS)-new[k]} for k in sorted(old)]}
    require(g.verify(root)["head_sha256"]==c["head_sha256"],"Mixed HEAD")
    return {"status":"CODEX_PROVENANCE_AUDIT_PASS","head_sha256":c["head_sha256"],"profiles":profiles,"groups":len(profiles),"slots":len(profiles)*len(FIELDS),"field_claim_labels":dict(counts),"source_private_motives":dict(motives),"coverage_comparison":comparison,"collections":collections,"sources_checked":len(cache),"unknown_slots":sum(p["unknown_slots"] for p in profiles),"independent_semantic_review":False,"certified":False,"campaign_changed":False}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",default=".")
    result=audit(p.parse_args().root)
    # One line per profile avoids truncating the full 40-field audit in CI logs.
    for profile in result["profiles"]:print(json.dumps({"status":"CODEX_PROFILE_AUDIT",**profile},ensure_ascii=False,sort_keys=True))
    print(json.dumps({k:v for k,v in result.items() if k!="profiles"},ensure_ascii=False,sort_keys=True))
