"""Original prose concordance and explicit, evidence-bound operator extraction."""
from copy import deepcopy
from pathlib import Path
import re
import json
from .core import require, digest, exact_keys
from .guardian import norm
from . import github_store as g
from .engine6_codex import FIELDS, validate_profile, validate_transition
ANNOTATIONS="data/engine6/codex-literary-extraction.json"

def chapter_refs(h,idx):
    return [{"chapter":"cap001",**h["canonical"]["confirmed_prose"],"classification":"CONFIRMED_PROSE"}]+[
        {"chapter":d["id"],"path":g.DRAFT+d["file_name"],"sha256":d["sha256"],"classification":"DRAFT_NON_CANON"} for d in idx["drafts"]]

def enrich(root,h,idx,c):
    refs=chapter_refs(h,idx)
    require([r["chapter"] for r in refs]==[f"cap{i:03}" for i in range(1,g.chapter_num(h["resume_cursor"]["chapter"])+1)],"Incomplete prose chain")
    docs={r["chapter"]:(r,g.read(root,r["path"],r["sha256"]).decode("utf-8")) for r in refs}
    data=g.obj(root,ANNOTATIONS)
    require(data["schema"]=="eidoryn/codex-literary-extraction/1.0" and data["classification"]=="OPERATOR_REVIEW_NOT_INDEPENDENT","Invalid extraction authority")
    seen=set()
    for row in data["annotations"]:
        exact_keys(row,("chapter","source_sha256","category","person","field","quote","value"))
        if g.chapter_num(row["chapter"])>g.chapter_num(h["resume_cursor"]["chapter"]):continue
        ref,raw=docs[row["chapter"]];q=row["quote"];start=raw.find(q)
        require(row["source_sha256"]==ref["sha256"] and start>=0 and raw.count(q)==1,"Unverified or ambiguous literary quote")
        key=digest(row);require(key not in seen,"Duplicate extraction");seen.add(key)
        claim={"source":{"path":ref["path"],"sha256":ref["sha256"]},"pointer":"/literal/"+str(start)+":"+str(start+len(q)),
               "span":[start,start+len(q)],"quote":q,"chapter":row["chapter"],"classification":ref["classification"]+"_OPERATOR_EXTRACTION",
               "value":deepcopy(row["value"]),"value_sha256":digest(row["value"]),"visibility":"DIRECTOR_ONLY","semantic_review":"OPERATOR_ONLY"}
        if row["person"] is not None:
            p=c["characters"].get(norm(row["person"]));require(p is not None,"Extraction subject missing")
            require(row["field"] in FIELDS,"Invalid extraction field")
            p["fields"][row["field"]].append(deepcopy(claim))
        if row["category"]!="characters":
            require(row["category"] in c["collections"],"Unknown collection")
            c["collections"][row["category"]].append(claim)
    occurrences={};coverage=[]
    patterns={key:re.compile(r"(?<!\w)"+re.escape(p["name"])+r"(?!\w)",re.IGNORECASE) for key,p in c["characters"].items()}
    for ref,raw in docs.values():
        matches=0
        for key,pat in patterns.items():
            spans=[[m.start(),m.end()] for m in pat.finditer(raw)]
            if spans:
                occurrences.setdefault(key,[]).append({"source":{"path":ref["path"],"sha256":ref["sha256"]},"chapter":ref["chapter"],
                    "spans":spans,"classification":"LITERAL_MENTION_ONLY","visibility":"DIRECTOR_ONLY"})
                matches+=len(spans)
        coverage.append({"chapter":ref["chapter"],"sha256":ref["sha256"],"characters":len(raw),"mentions":matches,"semantic_extraction_complete":False})
    for p in c["characters"].values():
        for f,claims in p["fields"].items():p["fields"][f]=list({digest(v):v for v in claims}.values())
        p["unknown_fields"]=[f for f in FIELDS if not p["fields"][f]]
        validate_profile(p)
    reconcile(root,h,c,docs["cap001"][1])
    c.update(literary_coverage=coverage,literal_mentions=occurrences,curated_extractions=len(seen),
             held_extractions=len(data["held"]),unresolved_anonymous_candidates=[{"chapter":"cap003","label":"jovem elyriana na Casa das Letras","identity":"UNESTABLISHED","merge_forbidden":True}])
    return c

IDENTITIES="data/engine6/codex-identity-reconciliation.json"

def reconcile(root,h,c,prose):
    registry=g.obj(root,IDENTITIES)
    cp=g.json_ref(root,h["canonical"]["state"])
    dossier=g.json_ref(root,h["sources"]["social_dossiers"])
    resolved={}
    for x in registry["reconciliations"]:
        a=cp["player_relationships"][x["checkpoint_index"]]
        b=dossier["npcs"][x["dossier_index"]]
        require(x["checkpoint_sha256"]==h["canonical"]["state"]["sha256"] and x["dossier_sha256"]==h["sources"]["social_dossiers"]["sha256"] and x["prose_sha256"]==h["canonical"]["confirmed_prose"]["sha256"],"Identity source pin mismatch")
        require(a["name"]==b["name"]==x["name"] and a["npc_id"]==x["canonical_id"] and b["id"]==x["alias"],"Identity evidence mismatch")
        require(a["known_to_pc"] is True and b["source"]["class"]=="canon" and "capitulo_cap001.md / rev001" in b["source"]["source"] and prose.count(x["quote"])==1,"Identity not supported by common source")
        p=c["characters"][norm(x["name"])]
        # If new evidence introduces another identifier, retain conflict rather than override.
        if set(p["identifiers"])!={x["canonical_id"],x["alias"]} or any(i in c["identity_collisions"] for i in p["identifiers"]):continue
        p["identity_status"]="RECONCILED_CODEX_ALIAS_OPERATOR_REVIEW"
        p["canonical_lookup_id"]=x["canonical_id"]
        p["legacy_alias_ids"]=[x["alias"]]
        resolved[norm(x["name"])]=deepcopy(x)
    c["identity_reconciliations"]=resolved
    # Alias resolution is for lookup only; no old IDs or relationships are rewritten.
    return resolved


def transition(before,after):
    require(before.get("projection_id",before["head_sha256"])!=after.get("projection_id",after["head_sha256"]) or before==after,"Same projection changed Codex")
    validate_transition(before["characters"],after["characters"])
    for k,rows in before["collections"].items():
        require({digest(v) for v in rows}<={digest(v) for v in after["collections"][k]},"Historical collection lost: "+k)
    old={x["chapter"]:x["sha256"] for x in before["literary_coverage"]}
    new={x["chapter"]:x["sha256"] for x in after["literary_coverage"]}
    require(all(new.get(k)==v for k,v in old.items()),"Original chapter changed")
    return True

def process_checked(root):
    """Mandatory candidate gate per real submission in a disposable checkout.
    If validation fails, discard checkout; never commit or publish here.
    """
    from .engine6_codex import from_campaign
    from . import runtime
    root=Path(root).resolve()
    require(root.name.startswith("eidoryn-codex-") and (root/".git").is_file(),"Disposable worktree required")
    g.verify(root);runtime.prepare_pending(root);done=[]
    for p in sorted((root/g.INBOX).glob("cap*.json")):
        s=json.loads(p.read_bytes());require(p.name==s["chapter"]+".json","Submission filename mismatch")
        receipt=root/g.RECEIPTS/p.name
        if receipt.exists():
            require(g.obj(root,g.RECEIPTS+p.name)["submission_sha256"]==digest(s),"Processed submission changed")
            continue
        before=from_campaign(root);g.apply(root,s);after=from_campaign(root)
        transition(before,after)
        done.append({"chapter":s["chapter"],"before":before["head_sha256"],"after":after["head_sha256"],"codex_transition":"VERIFIED","canon_advanced":False})
    return done

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--process",action="store_true",required=True)
    print(json.dumps(process_checked(p.parse_args().root),ensure_ascii=False))
