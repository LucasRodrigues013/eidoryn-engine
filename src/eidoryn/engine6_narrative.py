"""Narrative excellence shadow: reproducible counts and evidence-based review.
No automated literary grade, generated prose, quota or campaign mutation.
"""
from collections import Counter
import json
import re
from .core import require, nonempty, exact_keys, digest
from . import excellence as e, story, guardian, legendary
from .engine6 import prose_metrics, text_hash

DIMENSIONS=("dialogue","emotion","sensory","action","adventure","pace","creativity","immersion","character_voice","consequences")
REFERENCES={"complete_day_words":[5000,6000],"typical_chapter_words":[1800,3000],
            "quota_enforced":False,"characters_target":None}

def diagnostics(prose):
    nonempty(prose)
    m=prose_metrics(prose);lines=e.narrative_lines(prose)
    text="\n".join(lines)
    require(m["words"]>0,"Narrative prose required")
    baseline=e.literary_qa(prose)
    # Preserve legacy definitions; do not treat punctuation or speaker count as quality.
    dialogue_words=baseline["dialogue_line_words"]
    sentences=[s.strip() for s in re.split(r"[.!?…]+",text) if s.strip()]
    return {**m,"raw_sha256":text_hash(prose),"raw_characters":len(prose),
            "dialogue_line_words":dialogue_words,
            "dialogue_line_count":sum(l.startswith("—") for l in lines),
            "dialogue_word_share":dialogue_words/m["words"],
            "sentence_fragments":len(sentences),
            "legacy_flags":baseline["legacy_flags"],
            "legacy_repeated_long_paragraphs":baseline["repeated_long_paragraphs"],
            "references":dict(REFERENCES),"literary_score":None,
            "semantic_review_required":True}

def compare_metrics(prose):
    old=e.literary_qa(prose);new=diagnostics(prose)
    require(new["words"]==e.narrative_words(prose),"Word-count regression")
    require(new["dialogue_line_words"]==old["dialogue_line_words"] and new["legacy_flags"]==old["legacy_flags"],"Legacy diagnostic regression")
    return {"legacy":{"words":e.narrative_words(prose),**old},
            "candidate":new,"same_source":True,"quality_improvement_measured":False}

def day_metrics(prose,slices,start,end):
    legacy=e.narrative_pacing(prose,slices,start,end)
    lines=prose.splitlines();days={}
    for i,s in enumerate(slices):
        stop=slices[i+1]["line"]-1 if i+1<len(slices) else len(lines)
        fragment="\n".join(lines[s["line"]-1:stop])
        m=prose_metrics(fragment)
        key=str(s["day"])
        require(m["words"]==legacy["day_words"][key],"Day slice regression")
        days[key]={"words":m["words"],"characters":m["characters"],
                   "characters_without_whitespace":m["characters_without_whitespace"]}
    return {"days":days,"words":legacy["narrative_words"],
            "characters_by_slice":sum(d["characters"] for d in days.values()),
            "character_definition":"sum of normalized narrative slices; no inserted boundary separator",
            "quota_enforced":False}

def review_packet(prose,scenes,reviews,stop,menu,authorization):
    """Validate an operator's review of existing prose, not the meaning of claims.

    Each dimension may be held; no forced fight, romance, invention or quota.
    A material stop must have four options, free action and no selection.
    """
    nonempty(authorization);m=diagnostics(prose)
    require(not any("nerf" in f.casefold() for f in m["legacy_flags"]),"Possible protected-power restriction")
    require(isinstance(scenes,list) and bool(scenes),"Scene review required")
    previous=0;seen=set();receipts=[]
    for s in scenes:
        exact_keys(s,("id","start","end","mode","objective","change","consequence","authorization"))
        from .core import ident
        i=ident(s["id"]);require(i not in seen,"Duplicate scene");seen.add(i)
        a,b=s["start"],s["end"]
        require(type(a) is int and type(b) is int and previous<=a<b<=len(prose),"Invalid scene span")
        require(not prose[previous:a].strip() and prose[a:b].strip(),"Unreviewed prose or empty scene")
        require(s["mode"] in e.MODES and s["authorization"]==authorization,"Scene mode or authorization mismatch")
        for k in ("objective","change","consequence"):nonempty(s[k])
        receipts.append({"id":i,"span":[a,b],"sha256":text_hash(prose[a:b]),"mode":s["mode"]})
        previous=b
    require(not prose[previous:].strip(),"Unreviewed trailing prose")
    require(isinstance(reviews,dict) and set(reviews)==set(DIMENSIONS),"Ten review dimensions required")
    reviewed={}
    for d in DIMENSIONS:
        r=reviews[d];exact_keys(r,("status","reason"),("evidence",))
        require(r["status"] in ("applied","held") and len(set(e.WORD.findall(nonempty(r["reason"]).casefold())))>=6,"Review reason too shallow")
        if r["status"]=="applied":
            quote=guardian.evidence(prose,r.get("evidence"));pos=prose.find(quote)
            reviewed[d]={"status":"applied","reason":r["reason"],"span":[pos,pos+len(quote)],"quote_sha256":text_hash(quote)}
        else:
            require("evidence" not in r,"Held review cannot claim evidence")
            reviewed[d]={"status":"held","reason":r["reason"]}
    require(stop in e.STOP,"Invalid stop")
    require(isinstance(menu,dict) and menu.get("selected") is None and menu.get("free_action") is True,"Player agency")
    story.validate_new_options(menu["options"])
    require((stop=="authorized_continuation")== (not menu["options"]),"Stop/menu mismatch")
    if stop=="authorized_continuation":
        require(menu.get("authorization_literal")==authorization,"Continuation exceeds captured intent")
    result={"classification":"OPERATOR_REVIEW_NOT_INDEPENDENT","metrics":m,"scenes":receipts,
            "reviews":reviewed,"stop":stop,"authorization_sha256":text_hash(authorization),
            "menu_sha256":digest(menu),"perspective_review_required":True,
            "power_contract_review_required":True,"certified":False,"campaign_changed":False}
    return {**result,"review_sha256":digest(result)}

def paired_protocol(case_id,baseline,candidate,review):
    """Same authorized task/source, independent qualitative review remains mandatory."""
    from .core import ident
    ident(case_id)
    require(baseline!=candidate,"Identical versions are not an improvement pair")
    exact_keys(review,("task_sha256","source_sha256","reviewer","blind","preference","evidence"))
    for key in ("task_sha256","source_sha256"):
        require(re.fullmatch(r"[0-9a-f]{64}",review[key]) is not None,"Invalid pair pin")
    nonempty(review["reviewer"])
    require(type(review["blind"]) is bool and review["preference"] in ("baseline","candidate","tie","unreviewed"),"Invalid review")
    require(isinstance(review["evidence"],list),"Evidence list required")
    if review["preference"]!="unreviewed":
        require(bool(review["evidence"]),"Preference without evidence")
    for x in review["evidence"]:nonempty(x)
    return {"case":case_id,"baseline":diagnostics(baseline),"candidate":diagnostics(candidate),
            "review":dict(review),"independence_verified":False,"certified":False}

def from_campaign(root):
    from . import github_store as g
    g.verify(root);h,_,idx,snap,_,_=g.load_head(root)
    results=[];totals=Counter();chars=Counter()
    for d in idx["drafts"]:
        if "editorial_metrics" not in d:continue
        old=d["editorial_metrics"];path=g.DRAFT+d["file_name"]
        prose=g.read(root,path,d["sha256"]).decode("utf-8")
        comp=compare_metrics(prose)
        m=day_metrics(prose,old["day_slices"],old["start_day"],old["end_day"])
        require(m["words"]==old["narrative_words"],"Persisted word count mismatch")
        require(comp["candidate"]["raw_sha256"]==d["sha256"],"Source hash mismatch")
        for day,counts in m["days"].items():
            totals[int(day)]+=counts["words"];chars[int(day)]+=counts["characters"]
        results.append({"chapter":d["id"],"sha256":d["sha256"],"words":m["words"],
                        "characters":comp["candidate"]["characters"],"dialogue_line_words":comp["candidate"]["dialogue_line_words"]})
    pacing=e.pacing_summary(idx,h["editorial_activation"]["first_complete_day"],snap["chapter"]["narrative_day_index"])
    complete=[{"day":d["day"],"words":totals[d["day"]],"characters":chars[d["day"]]} for d in pacing["last_three_complete_days"]]
    require([d["words"] for d in complete]==[d["words"] for d in pacing["last_three_complete_days"]],"Longitudinal regression")
    return {"status":"NARRATIVE_SHADOW_READY","head_sha256":h["head_sha256"],"chapters":results,
            "last_complete_days":complete,"rolling_mean_words":pacing["rolling_mean"],
            "quality_improvement_measured":False,"literary_score":None,"campaign_changed":False}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",default=".")
    print(json.dumps(from_campaign(p.parse_args().root),ensure_ascii=False))
