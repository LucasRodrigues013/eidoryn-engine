"""Frozen paired development experiment: 11 anchors, no validation/reserved scoring."""
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from eidoryn import github_store as g
from eidoryn.engine6_context import build_shadow
from eidoryn.engine6_passages import passages,retrieve as legacy
from eidoryn.engine6_structural import StructuralView,overlap
from eidoryn.engine6_indexed import pack
import tracemalloc,platform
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
support_manifest=json.loads((root/"evidence/engine6/semantic-development-support.json").read_text())
support={}
for c in support_manifest["cases"]:
    path=refs[next(x["chapter"] for x in cases if x["id"]==c["id"])]["path"]
    ss={}
    for a in c["support"]:
        found=[r for r in lines.visible("director",0) if r.source==path and a in r.text]
        assert found,(c["id"],a)
        ss.update({r.id:r for r in found})
    support[c["id"]]=list(ss.values())
def covers(r,a):return r.source==a.source and r.start<=a.start and r.end>=a.end
t=perf_counter();view=StructuralView(lines,windows,sources,"director",0);view_build=perf_counter()-t
from eidoryn.engine6_indexed import ScopedBM25
t=perf_counter();base=ScopedBM25(windows,"director",0,mode="morph");base_build=perf_counter()-t
# Compare a baseline that does not pay for metadata it never uses.
def measure(m,budget):
    out=[]
    for c in cases:
        t=perf_counter()
        if m=="baseline":p=pack(base.ranked(c["query"],10),10,budget)
        elif m=="legacy":p=legacy(lines,windows,c["query"],"director",0,10,budget,"passage")
        else:p=view.retrieve(c["query"],m,10,budget)
        elapsed=perf_counter()-t
        hits=[];covered=set();supported=set()
        for i,r in enumerate(p["records"],1):
            found=[a.id for a in gold[c["id"]] if covers(r,a)]
            if found:hits.append(i);covered.update(found)
            supported.update(a.id for a in support.get(c["id"],[]) if covers(r,a))
        ov=sum(overlap(a,b)>=.5 for i,a in enumerate(p["records"]) for b in p["records"][i+1:])
        out.append({"id":c["id"],"rank":min(hits) if hits else None,"covered":len(covered),"gold":len(gold[c["id"]]),
         "support_covered":len(supported),"support_gold":len(support.get(c["id"],[])),"positive_records":len(hits),"returned":len(p["records"]),
         "chars":p["used_characters"],"overlap_pairs":ov,"seconds":elapsed,"ids":[r.id for r in p["records"]]})
    return out
def metrics(rs):
    n=len(rs)
    return {"n":n,"hit10":sum(r["rank"] is not None for r in rs),"hit1":sum(r["rank"]==1 for r in rs),
     "mrr":sum(1/r["rank"] if r["rank"] else 0 for r in rs)/n,"anchor_micro":sum(r["covered"] for r in rs)/sum(r["gold"] for r in rs),
     "anchor_macro":sum(r["covered"]/r["gold"] for r in rs)/n,
     "positive_precision_lower_bound":sum(r["positive_records"] for r in rs)/max(1,sum(r["returned"] for r in rs)),
     "support_covered":sum(r["support_covered"] for r in rs),"support_gold":sum(r["support_gold"] for r in rs),
     "mean_chars":sum(r["chars"] for r in rs)/n,"overlap_pairs":sum(r["overlap_pairs"] for r in rs)}
modes=("baseline","pool","diverse","structure","combined","legacy")
results={}
for budget in (3000,12000):
    rounds={m:[] for m in modes}
    for j in range(3):
        for m in modes[j:]+modes[:j]:rounds[m].append(measure(m,budget))
    before=rounds["baseline"][0];assert metrics(before)["hit10"]==27 and metrics(before[:11])["hit10"]==9
    summary={}
    for m,rr in rounds.items():
        a=rr[0]
        assert all([(r["rank"],r["ids"],r["chars"]) for r in x]==[(r["rank"],r["ids"],r["chars"]) for r in a] for x in rr)
        batch=median(sum(r["seconds"] for r in x) for x in rr)
        build=build_seconds+(0 if m=="legacy" else base_build if m=="baseline" else view_build)
        summary[m]={"all":metrics(a),"original":metrics(a[:11]),"deduplicated":metrics([r for r in a if r["id"]!="dev031"]),
                    "lost":[x["id"] for x,y in zip(before,a) if x["rank"] is not None and y["rank"] is None],
                    "gained":[x["id"] for x,y in zip(before,a) if x["rank"] is None and y["rank"] is not None],
                    "batch_seconds":batch,"build_seconds":build,"cold_plus_batch_seconds":build+batch,
                    "cases":[{k:v for k,v in r.items() if k not in ("ids","seconds")} for r in a]}
    results[str(budget)]=summary
diag=[]
# Full positive rank in first 100 results; not a claim of rank beyond 100.
for c in cases:
    if c["id"] not in ("hist001","hist007","dev012","dev015","dev022","dev023"):continue
    a=gold[c["id"]]
    visible=[r for r in view.rows if any(covers(r,x) for x in a)]
    ranks=[i for i,r in enumerate(base.ranked(c["query"],100),1) if any(covers(r,x) for x in a)]
    raw10=base.ranked(c["query"],10)
    diag.append({"id":c["id"],"visible_positive_windows":len(visible),"best_raw_rank_top100":min(ranks) if ranks else None,
       "raw_top10_positive":any(any(covers(r,x) for x in a) for r in raw10),
       "baseline_pack_hit":results["3000"]["baseline"]["cases"][cases.index(c)]["rank"],
       "raw_top10_overlaps":sum(overlap(x,y)>=.5 for i,x in enumerate(raw10) for y in raw10[i+1:]),
       "classification":[x.kind for x in a],"positive_spans":[[x.source,x.source_sha256,x.start,x.end] for x in a]})
tracemalloc.start();temp=StructuralView(lines,windows,sources,"director",0);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();del temp
print(json.dumps({"status":"STRUCTURAL_DEVELOPMENT_ONLY","head_sha256":head["head_sha256"],"queries":len(cases),"support_refs":sum(map(len,support.values())),
 "duplicate_group":["hist010","dev031"],"diagnostics":diag,"metadata_headers":len(view.headers),"structural_build_seconds":view_build,
 "baseline_build_seconds":base_build,"python_traced_peak_bytes":peak,"results":results,"validation_scored":False,"reserved_scored":False,"integrated":False,"activated":False},ensure_ascii=False))
