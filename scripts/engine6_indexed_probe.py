"""Frozen paired development experiment: 11 anchors, no validation/reserved scoring."""
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from eidoryn import github_store as g
from eidoryn.engine6_context import build_shadow
from eidoryn.engine6_passages import passages,retrieve as legacy
from eidoryn.engine6_indexed import ScopedBM25,retrieve,terms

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
# Same source population, ranking cap and budget for every mode.
modes=("legacy_line","legacy_passage","legacy_hybrid","exact_line","exact_passage","exact_hybrid","morph_line","morph_passage","morph_hybrid","fusion")
indexes={};build={}
for kind,idx in (("line",lines),("passage",windows)):
    for normal in ("exact","morph"):
        key=normal+"_"+kind;t=perf_counter()
        indexes[key]=ScopedBM25(idx,"director",0,mode=normal)
        build[key]=perf_counter()-t
gold={}
for c in dev:
    path=refs[c["chapter"]]["path"]
    gold[c["id"]]=[r for r in lines.visible("director",0) if r.source==path and c["evidence"] in r.text]
    assert gold[c["id"]]
def run(mode,budget):
    rows=[]
    for c in dev:
        t=perf_counter()
        if mode.startswith("legacy_"):
            pack=legacy(lines,windows,c["query"],"director",0,10,budget,mode.removeprefix("legacy_"))
        else:pack=retrieve(indexes,c["query"],mode,10,budget)
        sec=perf_counter()-t
        hits=[i for i,r in enumerate(pack["records"],1) if any(r.source==a.source and r.start<=a.start and r.end>=a.end for a in gold[c["id"]])]
        rows.append({"id":c["id"],"rank":min(hits) if hits else None,"chars":pack["used_characters"],
            "records":len(pack["records"]),"seconds":sec,"ids":[r.id for r in pack["records"]]})
    return rows
def cost(mode):
    if mode.startswith("legacy_"):return build_seconds if mode!="legacy_line" else 0
    keys={"exact_line":["exact_line"],"exact_passage":["exact_passage"],"exact_hybrid":["exact_line","exact_passage"],"morph_line":["morph_line"],"morph_passage":["morph_passage"],"morph_hybrid":["morph_line","morph_passage"],"fusion":list(indexes)}[mode]
    return sum(build[k] for k in keys)+(build_seconds if any(k.endswith("passage") for k in keys) else 0)
results={}
for budget in (3000,12000):
    rounds={m:[] for m in modes}
    for j in range(3):
        for m in modes[j:]+modes[:j]:rounds[m].append(run(m,budget))
    summary={}
    for m,rr in rounds.items():
        a=rr[0];assert all([(r["rank"],r["ids"],r["chars"]) for r in x]==[(r["rank"],r["ids"],r["chars"]) for r in a] for x in rr)
        elapsed=median(sum(r["seconds"] for r in x) for x in rr)
        summary[m]={**{f"hit{k}":sum(r["rank"] is not None and r["rank"]<=k for r in a) for k in (1,5,10)},
            "mean_chars":sum(r["chars"] for r in a)/len(a),"median_query_batch_seconds":elapsed,"index_build_seconds":cost(m),
            "build_plus_median_batch_seconds":elapsed+cost(m),
            "cases":[{k:v for k,v in r.items() if k not in ("seconds","ids")} for r in a]}
    for kind in ("line","passage","hybrid"):
        assert [r["ids"] for r in rounds["legacy_"+kind][0]]==[r["ids"] for r in rounds["exact_"+kind][0]],"Exact ranking regression "+kind
    before=summary["legacy_hybrid"]["cases"]
    for m in modes:summary[m]["lost_hit10_vs_hybrid"]=[x["id"] for x,y in zip(before,summary[m]["cases"]) if x["rank"] is not None and y["rank"] is None]
    results[str(budget)]=summary
# Diagnose observed vocabulary mismatch without modifying labels or expanding with answer terms.
diagnostics=[]
for c in dev:
    if c["id"] not in ("hist001","hist004","hist007"):continue
    a=gold[c["id"]][0]
    q=set(terms(c["query"],"exact"));p=set(terms(a.text,"exact"))
    qm=set(terms(c["query"],"morph"));pm=set(terms(a.text,"morph"))
    diagnostics.append({"id":c["id"],"exact_shared":sorted(q&p),"morph_shared":sorted(qm&pm),
                        "source":a.source,"sha256":a.source_sha256,"span":[a.start,a.end]})
print(json.dumps({"status":"DEVELOPMENT_INDEXED_EXPERIMENT","head_sha256":head["head_sha256"],"sources":len(sources),"queries":len(dev),"limit":10,"repeats":3,"results":results,"index_build":build,"passage_build_seconds":build_seconds,"exact_parity":True,"diagnostics":diagnostics,"validation_scored":False,"reserved_scored":False,"integrated":False,"activated":False},ensure_ascii=False))
