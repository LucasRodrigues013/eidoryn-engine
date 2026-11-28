"""Frozen paired development experiment: 11 anchors, no validation/reserved scoring."""
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from eidoryn import github_store as g
from eidoryn.engine6_context import build_shadow
from eidoryn.engine6_passages import passages,retrieve as legacy
from eidoryn.engine6_advanced import AdvancedView,stem
from eidoryn.engine6_indexed import pack
import tracemalloc,platform,importlib.metadata
from collections import Counter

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
extra=json.loads((root/"evidence/engine6/semantic-development-expanded.json").read_text())
assert extra["partition"]=="development_only_CAP001_011" and len(extra["cases"])==22
cases=[{**c,"anchors":[c["evidence"]]} for c in dev]+extra["cases"]
assert len({c["id"] for c in cases})==33 and all(c["chapter"] in refs for c in cases)
gold={}
for c in cases:
    path=refs[c["chapter"]]["path"];positive={}
    for anchor in c["anchors"]:
        rr=[r for r in lines.visible("director",0) if r.source==path and anchor in r.text]
        assert rr,(c["id"],anchor)
        # Each literal anchor must be covered; overlapping source lines deduplicate.
        positive.update({r.id:r for r in rr})
    gold[c["id"]]=list(positive.values())
view=AdvancedView(windows,"director",0)
base_modes=("prefix","snow","word","char","lsa")
modes=("legacy","prefix","snow","word","char","lsa","rrf","interleave")
models={};build={};memory={}
# Build time measured separately from tracing; trace a second isolated construction.
for m in base_modes:
    stem.cache_clear()
    t=perf_counter();models[m]=view.build(m);build[m]=perf_counter()-t
    stem.cache_clear();tracemalloc.start();copy=view.build(m)
    current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    memory[m]={"python_traced_peak_bytes":peak,"python_traced_retained_bytes":current,
               "matrix_bytes":copy.matrix_bytes() if hasattr(copy,"matrix_bytes") else None}
    del copy
def keys(m):
    return [] if m=="legacy" else ["prefix","snow","char","lsa"] if m=="rrf" else ["prefix","lsa"] if m=="interleave" else [m]
def measure(m,budget):
    out=[]
    for c in cases:
        t=perf_counter()
        if m=="legacy":p=legacy(lines,windows,c["query"],"director",0,10,budget,"passage")
        else:p=view.retrieve(models,c["query"],m,10,budget)
        elapsed=perf_counter()-t
        hits=[];covered=set()
        for i,r in enumerate(p["records"],1):
            relevant=[a.id for a in gold[c["id"]] if r.source==a.source and r.start<=a.start and r.end>=a.end]
            if relevant:hits.append(i);covered.update(relevant)
        out.append({"id":c["id"],"chapter":c["chapter"],"category":c["category"],
            "rank":min(hits) if hits else None,"covered":len(covered),"gold":len(gold[c["id"]]),
            "positive_records":len(hits),"returned":len(p["records"]),"chars":p["used_characters"],
            "seconds":elapsed,"ids":[r.id for r in p["records"]]})
    return out
def summarize(rows):
    n=len(rows);return {"n":n,"hit1":sum(r["rank"]==1 for r in rows),"hit5":sum(r["rank"] is not None and r["rank"]<=5 for r in rows),
      "hit10":sum(r["rank"] is not None for r in rows),"mrr_at10":sum(1/r["rank"] if r["rank"] else 0 for r in rows)/n,
      "anchor_recall_macro":sum(r["covered"]/r["gold"] for r in rows)/n,"anchor_recall_micro":sum(r["covered"] for r in rows)/sum(r["gold"] for r in rows),
      "known_positive_record_precision_lower_bound":sum(r["positive_records"] for r in rows)/max(1,sum(r["returned"] for r in rows)),
      "mean_chars":sum(r["chars"] for r in rows)/n}
results={}
for budget in (3000,12000):
    rounds={m:[] for m in modes}
    for j in range(3):
        for m in modes[j:]+modes[:j]:
            rounds[m].append(measure(m,budget))
    summary={}
    before=rounds["prefix"][0]
    for m,rr in rounds.items():
        a=rr[0]
        assert all([(r["id"],r["rank"],r["covered"],r["chars"],r["ids"]) for r in x]==[(r["id"],r["rank"],r["covered"],r["chars"],r["ids"]) for r in a] for x in rr)
        batch=median(sum(r["seconds"] for r in x) for x in rr)
        orig=a[:11];new=a[11:]
        summary[m]={"all":summarize(a),"original":summarize(orig),"expanded":summarize(new),
         "median_batch_seconds":batch,"index_build_seconds":build_seconds+sum(build[k] for k in keys(m)),
         "cold_plus_batch_seconds":build_seconds+sum(build[k] for k in keys(m))+batch,
         "lost_original_hits":[x["id"] for x,y in zip(before[:11],orig) if x["rank"] is not None and y["rank"] is None],
         "lost_all_hits":[x["id"] for x,y in zip(before,a) if x["rank"] is not None and y["rank"] is None],
         "cases":[{k:v for k,v in r.items() if k not in ("ids","seconds")} for r in a]}
    assert summary["prefix"]["original"]["hit10"]==9
    results[str(budget)]=summary
print(json.dumps({"status":"ADVANCED_DEVELOPMENT_ONLY","head_sha256":head["head_sha256"],"sources":len(sources),"queries":len(cases),
  "gold_distinct_line_refs":sum(map(len,gold.values())),"category_counts":dict(Counter(c["category"] for c in cases)),
  "build_seconds":build,"passage_build_seconds":build_seconds,"memory":memory,
  "memory_limit":"tracemalloc during independent construction; native allocations may be missing; matrix bytes explicit; not RSS",
  "versions":{p:importlib.metadata.version(p) for p in ("numpy","scipy","scikit-learn","nltk")},"python":platform.python_version(),
  "repeats":3,"limit":10,"results":results,"validation_scored":False,"reserved_scored":False,"integrated":False,"activated":False},ensure_ascii=False))
