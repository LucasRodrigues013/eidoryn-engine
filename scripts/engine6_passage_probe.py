"""Frozen paired development experiment: 11 anchors, no validation/reserved scoring."""
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from eidoryn import github_store as g
from eidoryn.engine6_context import build_shadow
from eidoryn.engine6_passages import passages,retrieve

root=Path(".")
manifest=json.loads((root/"evidence/engine6/semantic-public-cases.json").read_text())
dev=[c for c in manifest["cases"] if c["partition"]=="development"]
assert len(dev)==11 and all(1<=int(c["chapter"][-3:])<=11 for c in dev)
head=json.loads((root/"campaign/current/HEAD.json").read_text())
assert head["head_sha256"]==manifest["head_sha256"]
idx=json.loads(g.read_ref(root,head["resume_cursor"]["index"]).decode())
refs={"cap001":head["canonical"]["confirmed_prose"]}
refs.update({d["chapter"]:{"path":"campaign/drafts/"+d["file_name"],"sha256":d["sha256"]}
             for d in idx["drafts"] if 2<=int(d["chapter"][-3:])<=11})
assert set(refs)=={c["chapter"] for c in dev}
docs=[{**r,"text":g.read_ref(root,r).decode(),"kind":"canonical" if c=="cap001" else "draft"} for c,r in refs.items()]
sources={d["path"]:d["text"] for d in docs}
# Same director-only availability for all lines. No claim of historical actor knowledge.
ctx=build_shadow(docs,{"knowledge":{},"facts":{}},head["resume_cursor"]["continuity"],0,head["head_sha256"])
lines=ctx.index
t=perf_counter()
windows=passages(lines,sources,"director",0)
build_seconds=perf_counter()-t
modes=("line","passage","hybrid")
def measure(mode):
    out=[]
    for c in dev:
        path=refs[c["chapter"]]["path"]
        gold=[r for r in lines.visible("director",0) if r.source==path and c["evidence"] in r.text]
        assert gold
        t=perf_counter()
        pack=retrieve(lines,windows,c["query"],"director",0,limit=10,budget=12000,mode=mode)
        seconds=perf_counter()-t
        hits=[i for i,r in enumerate(pack["records"],1) if r.source==path and
              any(r.start<=a.start and r.end>=a.end for a in gold)]
        out.append({"id":c["id"],"rank":min(hits) if hits else None,"chars":pack["used_characters"],
                    "seconds":seconds,"records":len(pack["records"])})
    return out
results={m:[] for m in modes}
for j in range(3):
    for m in modes[j:]+modes[:j]:
        results[m].append(measure(m))
summary={}
for m,rounds in results.items():
    a=rounds[0]
    assert all([(r["id"],r["rank"],r["chars"]) for r in x]==[(r["id"],r["rank"],r["chars"]) for r in a] for x in rounds)
    summary[m]={**{f"hit{k}":sum(r["rank"] is not None and r["rank"]<=k for r in a) for k in (1,5,10)},
                "mean_chars":sum(r["chars"] for r in a)/len(a),
                "median_workload_seconds":median(sum(r["seconds"] for r in x) for x in rounds),
                "cases":[{k:v for k,v in r.items() if k!="seconds"} for r in a]}
base=summary["line"]["cases"]
for m in ("passage","hybrid"):
    summary[m]["regressed_hit10"]=[x["id"] for x,y in zip(base,summary[m]["cases"]) if x["rank"] is not None and y["rank"] is None]
print(json.dumps({"status":"DEVELOPMENT_PASSAGE_EXPERIMENT","head_sha256":head["head_sha256"],
    "sources":len(sources),"queries":len(dev),"line_count":len(lines.visible("director",0)),
    "passage_count":len(windows.visible("director",0)),"build_seconds":build_seconds,
    "budget":12000,"limit":10,"repeats":3,"results":summary,
    "validation_scored":False,"reserved_scored":False,"integrated":False,"activated":False},ensure_ascii=False))
