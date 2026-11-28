"""Read-only shadow adapter for the existing verified campaign.
Repository visibility is not fictional knowledge. Raw prose is director-only.
Actor knowledge uses explicit runtime knowledge, never a dossier or plot summary.
"""
from dataclasses import dataclass
import json
import re
from .core import require, digest, ident, nonempty
from .engine6 import Evidence, EvidenceIndex, text_hash

@dataclass
class ShadowContext:
    index: EvidenceIndex
    provenance: dict
    at: int
    head_sha256: str

    def query(self, text, audience, at=None, limit=10, kinds=None, entities=()):
        at = self.at if at is None else at
        require(type(at) is int and 0 <= at <= self.at, "Query outside verified cursor")
        rows = self.index.search(text, audience, at, limit, kinds, entities)
        return [{"id": r.id, "text": r.text, "classification": r.kind,
                 "layer": r.layer, "available_at": r.minute,
                 "source": r.source, "source_sha256": r.source_sha256,
                 "span": [r.start, r.end], "provenance": dict(self.provenance[r.source])}
                for r in rows]

def build_shadow(documents, state, snapshot_ref, at, head_sha256):
    """Trusted inputs: verified UTF-8 source documents and explicit runtime state.

    Historical prose is available to director at the verified cursor only: no
    fabricated historical availability times. Derived knowledge has a distinct
    text hash plus the actual parent snapshot hash; it is not a raw-file span.
    """
    require(type(at) is int and at >= 0, "Invalid cursor")
    require(re.fullmatch(r"[0-9a-f]{64}", head_sha256) is not None, "Invalid HEAD")
    require(re.fullmatch(r"[0-9a-f]{64}", snapshot_ref["sha256"]) is not None, "Invalid snapshot hash")
    nonempty(snapshot_ref["path"])
    rows, sources, provenance = [], {}, {}
    for doc in documents:
        path, raw, sha, kind = (doc[k] for k in ("path","text","sha256","kind"))
        nonempty(path)
        require(path not in sources and kind in ("canonical","draft"), "Invalid document classification")
        require(text_hash(raw) == sha, "Document bytes mismatch")
        sources[path] = raw
        provenance[path] = {"type":"literal_file", "path":path, "sha256":sha}
        for match in re.finditer(r"[^\r\n]*\S[^\r\n]*", raw):
            text = match.group()
            key = "p_" + digest([path, match.start(), match.end()])[:40]
            rows.append(Evidence(key,path,sha,match.start(),match.end(),text,kind,"episodic",("director",),(),at))
    for actor, known in sorted(state["knowledge"].items()):
        ident(actor)
        if actor == "director":
            continue
        for fid, k in sorted(known.items()):
            ident(fid)
            f = state["facts"].get(fid)
            require(isinstance(f,dict), "Knowledge without fact")
            # Fail closed if a director-only fact appears in an actor projection.
            require("director" not in f["audience"] and f["classification"] != "secret", "Director fact in actor knowledge")
            require(k["text"] == f["text"] and type(k["at"]) is int and type(f["at"]) is int
                    and 0 <= f["at"] <= k["at"] <= at, "Invalid knowledge provenance/time")
            require(k["classification"] in ("observation","rumor","suspicion","belief","lie","outdated","incorrect"), "Unknown knowledge classification")
            if k["channel"] == "witness":
                require(actor in f["audience"], "Unwitnessed knowledge")
                require(k["classification"] != "observation" or f["classification"] in ("truth","observation"), "Claim is not an observation")
            else:
                require(k["channel"] == "report" and k.get("from_actor") != actor and
                        k.get("from_actor") in state["knowledge"] and k["classification"] != "observation", "Invalid report channel")
                sender = state["knowledge"][k["from_actor"]].get(fid)
                require(isinstance(sender,dict) and sender["text"] == f["text"], "Reporter lacks the fact")
                # Current knowledge may have been superseded; do not reconstruct transmission time from a later record.
            text = nonempty(k["text"])
            source = "derived/knowledge/" + actor + "/" + fid
            require(source not in sources, "Duplicate derived source")
            sha = text_hash(text)
            sources[source] = text
            provenance[source] = {"type":"derived_knowledge", "path":snapshot_ref["path"],
                                  "sha256":snapshot_ref["sha256"], "actor":actor,"fact":fid,
                                  "epistemic_classification":k["classification"],"channel":k["channel"]}
            kind = "rumor" if k["classification"] == "rumor" else ("draft" if k["classification"] == "observation" else "unknown")
            rows.append(Evidence("k_"+digest([actor,fid])[:40],source,sha,0,len(text),text,kind,"semantic",(actor,),(),k["at"]))
    return ShadowContext(EvidenceIndex(rows,sources),provenance,at,head_sha256)

def from_campaign(root):
    from . import github_store as g, runtime, guardian
    g.verify(root)
    h, _, idx, snap, _, _ = g.load_head(root)
    documents = []
    def add(ref, kind):
        raw = g.read_ref(root,ref).decode("utf-8")
        documents.append({"path":ref["path"],"text":raw,"sha256":ref["sha256"],"kind":kind})
    add(h["canonical"]["confirmed_prose"],"canonical")
    for d in idx["drafts"]:
        add({"path":g.DRAFT+d["file_name"],"sha256":d["sha256"]},"draft")
    return build_shadow(documents,runtime.fresh_state(snap),h["resume_cursor"]["continuity"],
                        guardian.scene_minute(snap["last_scene"]),h["head_sha256"])

def summary(root):
    ctx = from_campaign(root)
    # Never emit prose, raw search queries, or character secrets into CI logs.
    return {"status":"SHADOW_READY","head_sha256":ctx.head_sha256,
            "source_count":len(ctx.provenance),"campaign_changed":False,
            "semantic_review_required":True}

if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--root",default=".")
    print(json.dumps(summary(p.parse_args().root),ensure_ascii=False))
