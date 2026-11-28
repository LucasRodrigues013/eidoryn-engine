"""Explicit shadow bridge for internal release review; never writes campaign.
Keep the frozen retrieval implementation and old operational entrypoint intact.
"""
from eidoryn.core import require,digest
from eidoryn.engine6 import text_hash
from eidoryn.engine6_review_view import ReviewView
from eidoryn import engine6_operational as op

def exact_prepared_context(root,chapter):
    c=op.config(root)
    require(c["mode"]=="shadow" and c["character_budget"]==12000,"Shadow review policy mismatch")
    before=op.authority(root);h,_,_,_,menu,_=op.g.load_head(root)
    require(chapter==f"cap{op.g.chapter_num(before['chapter'])+1:03}","Not next chapter")
    req=op.g.obj(root,op.runtime.REQUEST+chapter+".json")
    stored=op.g.obj(root,op.runtime.PREP+chapter+".json")
    pin=op.match_preparation(req,stored,op.runtime.build_preparation(root,req),before["head_sha256"])
    intent=op.runtime.choice_intent(menu,req["choice"])
    ctx=op.memory.from_campaign(root)
    require(ctx.head_sha256==before["head_sha256"],"Mixed HEAD")
    # Only director literal prose; no reconstructed actor knowledge or availability.
    rows=ctx.index.visible("director",ctx.at,("canonical","draft"))
    sources={}
    for r in rows:
        p=ctx.provenance[r.source]
        require(p["type"]=="literal_file" and p["path"]==r.source and p["sha256"]==r.source_sha256,"Invalid provenance")
        if r.source not in sources:sources[r.source]=op.g.read_ref(root,{"path":r.source,"sha256":r.source_sha256}).decode("utf-8")
    from types import MappingProxyType
    from eidoryn.engine6 import EvidenceIndex
    sources=MappingProxyType(sources);index=EvidenceIndex(rows,sources)
    view=ReviewView(index,sources,"director",ctx.at,("canonical","draft"),(),512)
    pack=view.retrieve(intent,"exact_mix",10,12000)
    require(len(pack["records"])<=10 and pack["used_characters"]==sum(len(r.text) for r in pack["records"])<=12000,"Output budget")
    for r in pack["records"]:
        require(bool(view.base.parts(r)) and r.audiences==("director",) and r.minute<=ctx.at and r.text==sources[r.source][r.start:r.end] and text_hash(sources[r.source])==r.source_sha256,"Unsafe evidence")
    codex=op.codex.summary(root)
    require(codex["head_sha256"]==before["head_sha256"],"Mixed Codex HEAD")
    payload={"classification":"DIRECTOR_ONLY_ADVISORY_NOT_NARRATED_FACT","codex_summary":codex,
             "authority":before,"preparation_sha256":pin,"request_sha256":digest(req),
             "retrieval":"exact_mix","used_characters":pack["used_characters"],
             # Exact Mix does not enumerate every rejected candidate. Never imply it does.
             "omitted":[],
             "evidence":[{"id":r.id,"text":r.text,"classification":r.kind,"layer":r.layer,
                          "source":r.source,"source_sha256":r.source_sha256,"span":[r.start,r.end],
                          "provenance":ctx.provenance[r.source]} for r in pack["records"]],
             "required_legacy_reviews":stored["brief"]["required_review_modules"],
             "required_candidate_reviews":list(op.narrative.DIMENSIONS),
             "choice_executed":False,"campaign_changed":False,"model_activated":False}
    op._same_head(root,before)
    return {**payload,"advisory_sha256":digest(payload)}

def prepared_context(root,chapter,mode="concept"):
    require(mode in ("concept","exact_mix"),"Invalid bridge mode")
    if mode=="concept":return op.prepared_context(root,chapter)
    return exact_prepared_context(root,chapter)

def summary(root,chapter,mode):
    x=prepared_context(root,chapter,mode)
    return {k:x[k] for k in ("classification","authority","preparation_sha256","request_sha256","retrieval","used_characters","advisory_sha256","choice_executed","campaign_changed")}|{"evidence_count":len(x["evidence"]),"omitted_list_exhaustive":False,"internal_review_only":True,"production_activated":False}

if __name__=="__main__":
    import argparse,json
    p=argparse.ArgumentParser()
    p.add_argument("--root",required=True);p.add_argument("--chapter",required=True)
    p.add_argument("--mode",choices=("concept","exact_mix"),default="concept")
    a=p.parse_args()
    try:print(json.dumps(summary(a.root,a.chapter,a.mode),sort_keys=True))
    except Exception:raise SystemExit("Shadow bridge refused or failed; no narrative or activation.") from None
