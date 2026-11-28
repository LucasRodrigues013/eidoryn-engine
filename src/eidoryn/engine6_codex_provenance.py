"""Audit every projected claim against pinned source bytes; semantic labels are advisory."""
import json
from collections import Counter
from .core import require,digest
from .engine6_codex import from_campaign,FIELDS
from . import github_store as g

def pointer_value(doc,pointer):
    if pointer=="":return doc
    require(pointer.startswith("/"),"Invalid JSON pointer")
    for part in pointer[1:].split("/"):
        key=part.replace("~1","/").replace("~0","~")
        doc=doc[int(key)] if isinstance(doc,list) else doc[key]
    return doc

def verify_claim(root,c,cache):
    ref=c["source"];key=(ref["path"],ref["sha256"])
    if key not in cache:
        raw=g.read(root,*key).decode("utf-8")
        cache[key]=(raw,json.loads(raw) if ref["path"].endswith(".json") else None)
    raw,doc=cache[key]
    require(digest(c["value"])==c["value_sha256"],"Claim value digest mismatch")
    if "span" in c:
        a,b=c["span"];require(0<=a<b<=len(raw) and raw[a:b]==c["quote"] and c["pointer"]==f"/literal/{a}:{b}","Literary span mismatch")
        return "LITERAL_OPERATOR_INTERPRETATION"
    value=pointer_value(doc,c["pointer"])
    if "span_in_value" in c:
        a,b=c["span_in_value"];require(isinstance(value,str) and 0<=a<b<=len(value) and value[a:b]==c["value"],"Historical fragment mismatch")
        return "HISTORICAL_ROUTE_PENDING"
    require(value==c["value"],"Structured claim mismatch")
    if c["pointer"].endswith("/private_motives"):return "DIRECTOR_MOTIVE_NOT_KNOWER_FACT"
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
    require(g.verify(root)["head_sha256"]==c["head_sha256"],"Mixed HEAD")
    return {"status":"CODEX_PROVENANCE_AUDIT_PASS","head_sha256":c["head_sha256"],"profiles":profiles,"groups":len(profiles),"slots":len(profiles)*len(FIELDS),"field_claim_labels":dict(counts),"collections":collections,"sources_checked":len(cache),"unknown_slots":sum(p["unknown_slots"] for p in profiles),"independent_semantic_review":False,"certified":False,"campaign_changed":False}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",default=".")
    print(json.dumps(audit(p.parse_args().root),ensure_ascii=False,sort_keys=True))
