"""Read-only public historical retrieval probe. Does not certify semantic accuracy."""
import json
from pathlib import Path
from collections import Counter
from eidoryn.engine6_context import from_campaign
from eidoryn.engine6 import EvidenceIndex, text_hash
from eidoryn.engine6_ai import rank, train, features
from eidoryn.engine6_ai_benchmark import cases as synthetic_cases

ROOT=Path(".")
manifest=json.loads((ROOT/"evidence/engine6/semantic-public-cases.json").read_text())
ctx=from_campaign(ROOT)
assert ctx.head_sha256==manifest["head_sha256"]
head=json.loads((ROOT/"campaign/current/HEAD.json").read_text())
index=json.loads((ROOT/head["resume_cursor"]["index"]["path"]).read_text())
paths={"cap001":head["canonical"]["confirmed_prose"]["path"]}
paths.update({d["chapter"]:"campaign/drafts/"+d["file_name"] for d in index["drafts"]})
assert len(paths)==33
all_rows=ctx.index.visible("director",ctx.at)
model=train([c for c in synthetic_cases() if c["partition"]=="development"])
# Original learned model, no tuning to these labels. Reserved chapters excluded.
modes=("lexical","bm25","concept","learned")
out=[]
for partition,chapters in (("development",set(list(paths)[:11])),("validation",set(list(paths)[11:22]))):
    sources={paths[c]:(ROOT/paths[c]).read_bytes().decode("utf-8") for c in chapters}
    rows=[r for r in all_rows if r.source in sources]
    idx=EvidenceIndex(rows,sources)
    for c in manifest["cases"]:
        if c["partition"]!=partition:continue
        path=paths[c["chapter"]]
        assert path in sources
        gold=[r for r in rows if r.source==path and c["evidence"] in r.text]
        if not gold:
            out.append({"id":c["id"],"partition":partition,"category":c["category"],"status":"INVALID_LITERAL_LABEL"})
            continue
        ids={r.id for r in gold}
        one={"id":c["id"],"partition":partition,"category":c["category"],"status":"LITERAL_VERIFIED","path":path,"source_sha256":gold[0].source_sha256,"gold_spans":[[r.start,r.end] for r in gold],"modes":{}}
        for mode in modes:
            result=rank(idx,c["query"],"director",ctx.at,10,mode,model)
            found=[i+1 for i,r in enumerate(result) if r.id in ids]
            one["modes"][mode]={"first_gold_rank":min(found) if found else None,"hit1":bool(found and min(found)<=1),"hit5":bool(found and min(found)<=5),"hit10":bool(found),"returned":len(result)}
        out.append(one)
summary={}
for part in ("development","validation"):
    valid=[x for x in out if x["partition"]==part and x["status"]=="LITERAL_VERIFIED"]
    summary[part]={"valid":len(valid),"invalid":sum(x["partition"]==part and x["status"]!="LITERAL_VERIFIED" for x in out),"categories":dict(Counter(x["category"] for x in valid)),"hit_counts":{m:{k:sum(x["modes"][m][k] for x in valid) for k in ("hit1","hit5","hit10")} for m in modes}}
print(json.dumps({"status":"PUBLIC_HISTORICAL_PROBE_NOT_QUALIFICATION","head":ctx.head_sha256,"chapter_count":len(paths),"reserved_chapters":sorted(set(paths)-set(list(paths)[:22])),"model_weights":model.weights,"results":summary,"cases":out,"independent_review":False,"activated":False},ensure_ascii=False))
