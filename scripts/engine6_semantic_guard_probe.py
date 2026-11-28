"""Paired development-only measurement; no validation/reserved cases read for scoring."""
import json
from pathlib import Path
from eidoryn.engine6_context import from_campaign
from eidoryn.engine6 import EvidenceIndex
from eidoryn.engine6_ai import rank,train
from eidoryn.engine6_ai_benchmark import cases
from eidoryn.engine6_semantic_guard import guarded_rank

root=Path(".")
manifest=json.loads((root/"evidence/engine6/semantic-public-cases.json").read_text())
dev=[c for c in manifest["cases"] if c["partition"]=="development"]
assert len(dev)==11 and all(int(c["chapter"][-3:])<=11 for c in dev)
ctx=from_campaign(root);assert ctx.head_sha256==manifest["head_sha256"]
head=json.loads((root/"campaign/current/HEAD.json").read_text())
idx=json.loads((root/head["resume_cursor"]["index"]["path"]).read_text())
paths={"cap001":head["canonical"]["confirmed_prose"]["path"]}
paths.update({d["chapter"]:"campaign/drafts/"+d["file_name"] for d in idx["drafts"] if int(d["chapter"][-3:])<=11})
sources={p:(root/p).read_bytes().decode("utf-8") for p in paths.values()}
rows=[r for r in ctx.index.visible("director",ctx.at) if r.source in sources]
index=EvidenceIndex(rows,sources)
model=train([c for c in cases() if c["partition"]=="development"])
out=[]
for c in dev:
    gold={r.id for r in rows if r.source==paths[c["chapter"]] and c["evidence"] in r.text}
    assert gold
    old=rank(index,c["query"],"director",ctx.at,10,"learned",model)
    new=guarded_rank(index,c["query"],"director",ctx.at,10,"learned",model)
    def first(records):
        return next((i for i,r in enumerate(records,1) if r.id in gold),None)
    out.append({"id":c["id"],"old_rank":first(old),"new_rank":first(new["records"]),"effective_mode":new["effective_mode"]})
summary={k:{f"hit{n}":sum(x[k] is not None and x[k]<=n for x in out) for n in (1,5,10)} for k in ("old_rank","new_rank")}
print(json.dumps({"status":"DEVELOPMENT_ONLY_GUARD_PROBE","summary":summary,"cases":out,"validation_used":False,"reserved_used":False,"integrated":False,"activated":False},ensure_ascii=False))
