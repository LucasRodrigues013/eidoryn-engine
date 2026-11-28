"""Replay historical evidence prefixes without fabricating HEAD or a submission."""
from copy import deepcopy
from pathlib import Path
from .core import require, digest
from .engine6_codex import from_campaign, FIELDS, validate_profile
from .engine6_codex_history import transition, chapter_refs
from . import github_store as g

def prefix(full, paths, chapter):
    x={"characters":{},"collections":{}}
    def allowed(c):return c["source"]["path"] in paths
    x["characters"]={}
    for key,p in full["characters"].items():
        records=[c for c in p["records"] if allowed(c)]
        fields={f:[c for c in p["fields"][f] if allowed(c)] for f in FIELDS}
        if not records and not any(fields.values()):continue
        # Explicit literary extracts may predate the first structured character record.
        # Their exact claim is the source record, never fabricate a past snapshot.
        if not records:records=[deepcopy(c) for rows in fields.values() for c in rows]
        q={"name":p["name"],"presence":"NOT_INFERRED","records":records,"fields":fields,
           "identifiers":sorted({c["value"] for c in fields["identifiers"] if isinstance(c["value"],str)}),
           "unknown_fields":[f for f in FIELDS if not fields[f]],
           "identity_status":"HISTORICAL_PREFIX_NOT_IDENTITY_PROOF"}
        q["conflicting_identifier_candidates"]=len(q["identifiers"])>1
        validate_profile(q);x["characters"][key]=q
    for k in full["collections"]:x["collections"][k]=[c for c in full["collections"][k] if allowed(c)]
    x["literary_coverage"]=[c for c in full["literary_coverage"] if c["chapter"]<=chapter]
    # Explicitly discard future/current metadata from a historical prefix.
    return {"head_sha256":full["head_sha256"],"projection_id":digest({"head":full["head_sha256"],"through":chapter}),
            "characters":x["characters"],"collections":x["collections"],"literary_coverage":x["literary_coverage"]}

def replay(root):
    root=Path(root).resolve()
    require(root.name.startswith("eidoryn-codex-") and (root/".git").is_file(),"Disposable worktree required")
    verified=g.verify(root);h,_,idx,_,_,_=g.load_head(root)
    full=from_campaign(root)
    refs=chapter_refs(h,idx);paths={h["canonical"]["state"]["path"],h["canonical"]["confirmed_prose"]["path"]}
    snapshots={d["id"]:g.DRAFT+d["continuity_file_name"] for d in idx["drafts"] if d.get("continuity_file_name")}
    stages=[];previous=None
    for r in refs:
        chapter=r["chapter"];paths.add(r["path"])
        if chapter in snapshots:paths.add(snapshots[chapter])
        stage=prefix(full,paths,chapter)
        # No undated/future dossiers in prefixes. Source-projection replay, not runtime replay.
        if previous:
            # Retain earlier literary fallback records when a structured record first appears.
            for key,p in previous["characters"].items():
                q=stage["characters"][key]
                old={digest(v) for v in q["records"]}
                q["records"].extend(v for v in p["records"] if digest(v) not in old)
            transition(previous,stage)
        stages.append({"chapter":chapter,"groups":len(stage["characters"]),
                       "claims":sum(len(v) for p in stage["characters"].values() for v in p["fields"].values()),
                       "collections":sum(len(v) for v in stage["collections"].values())})
        previous=stage
    require(g.verify(root)==verified,"Campaign authority changed")
    return {"status":"HISTORICAL_PREFIX_REPLAY_PASS","chapters":len(stages),"transitions":len(stages)-1,
            "stages":stages,"head_sha256":h["head_sha256"],"runtime_submission_replayed":False,
            "undated_sources_excluded":True,"campaign_changed":False,"certified":False}

if __name__=="__main__":
    import argparse,json
    p=argparse.ArgumentParser();p.add_argument("--root",required=True)
    print(json.dumps(replay(p.parse_args().root),ensure_ascii=False,sort_keys=True))
