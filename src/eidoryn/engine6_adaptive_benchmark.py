"""Read-only actual source feedback and public repeated experiment."""
import json
from .engine6_adaptive import feedback,learning_summary,measured_retrieval,readiness
from .engine6_ai_benchmark import cases
from .engine6 import text_hash
from .core import require

def run(root):
    from . import github_store as g
    g.verify(root);h,_,_,_,_,_=g.load_head(root)
    ref=h["sources"]["editorial"]
    raw=g.read_ref(root,ref).decode("utf-8");data=json.loads(raw)
    # Preserve exact JSON string-content spans (no decoded/reworded quotation).
    # Only straightforward strings whose raw spelling equals the decoded value.
    records=[]
    for field,issue in (("author_feedback_literal","pacing_design"),):
        literal=data[field]
        start=raw.find(literal)
        require(start>=0 and raw.count(literal)==1,"Literal feedback requires explicit extraction")
        records.append(feedback(ref,raw,start,start+len(literal),"editorial","criticism","literary","major","editorial_1_7",issue))
    report=measured_retrieval(cases())
    return {"head_sha256":h["head_sha256"],"feedback":learning_summary(records),
            "benchmark":report,"readiness":readiness({"classification":report["classification"]}),
            "campaign_changed":False}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",default=".")
    print(json.dumps(run(p.parse_args().root),ensure_ascii=False,sort_keys=True))
