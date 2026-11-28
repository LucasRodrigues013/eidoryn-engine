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
from eidoryn.engine6_compact import CompactView
from eidoryn.engine6_epistemic import EpistemicView,BLOCKED
from eidoryn.engine6_fusion import SelectiveView
from eidoryn.engine6_selection import CoverageView,editorial
import sys,resource,subprocess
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
t=perf_counter();short=CompactView(lines,sources,"director",0);short_build=perf_counter()-t
t=perf_counter();epi=EpistemicView(lines,sources,"director",0);epi_build=perf_counter()-t
t=perf_counter();cached=SelectiveView(epi,view);cache_build=perf_counter()-t
t=perf_counter();selection=CoverageView(cached);selection_build=perf_counter()-t
new_modes=("lazy_linked","lazy_compact","rrf","round_robin")
selection_modes=("union_rrf","union_round","union_linked","union_relation","union_balanced")
if len(sys.argv)>1 and sys.argv[1]=="--capacity":
    capacity=int(sys.argv[2]);t=perf_counter();v=SelectiveView(epi,view,capacity);build=perf_counter()-t
    del cached,selection
    batches=[];ids=[]
    for _ in range(4):
        t=perf_counter();row=[tuple(r.id for r in v.retrieve(c["query"],"lazy_compact",10,3000)["records"]) for c in cases];batches.append(perf_counter()-t);ids.append(row)
    assert all(x==ids[0] for x in ids)
    print(json.dumps({"capacity":capacity,"build_seconds":build,"first_batch_seconds":batches[0],"warm_median_seconds":median(batches[1:]),"rss_peak_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"entries":len(v.cache),"hits":v.hits,"misses":v.misses,"evictions":v.evictions,"ids":ids[0]}));sys.exit(0)
def get(m,c,budget):
    if m in selection_modes:return selection.retrieve(c["query"],m,10,budget)
    if m in new_modes:return cached.retrieve(c["query"],m,10,budget)
    if m in ("filtered","linked","linked_compact","linked_lines"):return epi.retrieve(c["query"],m,view,10,budget)
    if m=="baseline":return pack(base.ranked(c["query"],10),10,budget)
    if m=="combined":return view.retrieve(c["query"],"combined",10,budget)
    if m=="legacy":return legacy(lines,windows,c["query"],"director",0,10,budget,"passage")
    return short.retrieve(c["query"],m,10,budget,view if m=="hybrid" else None)
def measure(m,budget):
    out=[]
    for c in cases:
        t=perf_counter();p=get(m,c,budget);elapsed=perf_counter()-t
        hits=[];covered=set();supported=set();unique=set();redundant=0;known_chars=0
        records=p["records"]
        for i,r in enumerate(records,1):
            found={a.id for a in gold[c["id"]] if covers(r,a)}
            ss={a.id for a in support.get(c["id"],[]) if covers(r,a)}
            if found:hits.append(i)
            if (found|ss) and not ((found|ss)-unique):redundant+=1
            covered.update(found);supported.update(ss);unique.update(found|ss)
        # Count known relevant literal line characters once, not repeated windows.
        known={a.id:a for a in gold[c["id"]]+support.get(c["id"],[]) if a.id in unique}
        known_chars=sum(len(a.text) for a in known.values())
        ov=sum(overlap(a,b)>0 for i,a in enumerate(records) for b in records[i+1:])
        unsafe=sum(not epi.safe(r) or any(editorial(a) for a in epi.parts(r)) for r in records)
        tagged=sum(bool(epi.speech_links(r)) for r in records)
        out.append({"id":c["id"],"rank":min(hits) if hits else None,"covered":len(covered),"gold":len(gold[c["id"]]),
         "support_covered":len(supported),"support_gold":len(support.get(c["id"],[])),"positive_records":len(hits),"returned":len(records),
         "known_chars":known_chars,"known_redundant_records":redundant,"chars":p["used_characters"],"overlap_pairs":ov,"excluded_class_records":unsafe,"reporting_link_records":tagged,"seconds":elapsed,"ids":[r.id for r in records]})
    return out
def metrics(rs):
    n=len(rs)
    return {"n":n,"hit10":sum(r["rank"] is not None for r in rs),"hit1":sum(r["rank"]==1 for r in rs),
     "mrr":sum(1/r["rank"] if r["rank"] else 0 for r in rs)/n,"anchor_micro":sum(r["covered"] for r in rs)/sum(r["gold"] for r in rs),
     "anchor_macro":sum(r["covered"]/r["gold"] for r in rs)/n,
     "positive_precision_lower_bound":sum(r["positive_records"] for r in rs)/max(1,sum(r["returned"] for r in rs)),
     "known_unique_line_char_density":sum(r["known_chars"] for r in rs)/max(1,sum(r["chars"] for r in rs)),
     "known_redundant_records":sum(r["known_redundant_records"] for r in rs),
     "support_covered":sum(r["support_covered"] for r in rs),"support_gold":sum(r["support_gold"] for r in rs),
     "mean_chars":sum(r["chars"] for r in rs)/n,"overlap_pairs":sum(r["overlap_pairs"] for r in rs),"excluded_class_records":sum(r["excluded_class_records"] for r in rs),"reporting_link_records":sum(r["reporting_link_records"] for r in rs)}
modes=("baseline","combined","compact","filtered","linked","linked_compact")+new_modes+selection_modes
results={}
for budget in (3000,12000):
    rounds={m:[] for m in modes}
    for j in range(3):
        for m in modes[j:]+modes[:j]:rounds[m].append(measure(m,budget))
    before=rounds["combined"][0];assert metrics(before)["hit10"]==29 and metrics(before[:11])["hit10"]==9
    summary={}
    for m,rr in rounds.items():
        a=rr[0]
        assert all([(r["rank"],r["ids"],r["chars"]) for r in x]==[(r["rank"],r["ids"],r["chars"]) for r in a] for x in rr)
        batch=median(sum(r["seconds"] for r in x) for x in rr)
        build=build_seconds+(0 if m=="legacy" else base_build if m=="baseline" else view_build) if m in ("legacy","baseline","combined") else short_build+(build_seconds+view_build if m=="hybrid" else 0)
        if m in ("filtered","linked","linked_compact","linked_lines"):build=build_seconds+view_build+epi_build
        if m in new_modes:build=build_seconds+view_build+epi_build+cache_build
        if m in selection_modes:build=build_seconds+view_build+epi_build+cache_build+selection_build
        summary[m]={"all":metrics(a),"original":metrics(a[:11]),"deduplicated":metrics([r for r in a if r["id"]!="dev031"]),
                    "lost":[x["id"] for x,y in zip(before,a) if x["rank"] is not None and y["rank"] is None],
                    "gained":[x["id"] for x,y in zip(before,a) if x["rank"] is None and y["rank"] is not None],
                    "batch_seconds":batch,"build_seconds":build,"cold_plus_batch_seconds":build+batch,
                    "cases":[{k:v for k,v in r.items() if k not in ("ids","seconds")} for r in a]}
    for old_m,new_m in (("linked","lazy_linked"),("linked_compact","lazy_compact")):
        assert [r["ids"] for r in rounds[old_m][0]]==[r["ids"] for r in rounds[new_m][0]],(old_m,budget)
    for m in modes:
        summary[m]["lost_vs_linked"]=[x["id"] for x,y in zip(rounds["linked"][0],rounds[m][0]) if x["rank"] is not None and y["rank"] is None]
        summary[m]["lost_vs_linked_compact"]=[x["id"] for x,y in zip(rounds["linked_compact"][0],rounds[m][0]) if x["rank"] is not None and y["rank"] is None]
    results[str(budget)]=summary
diagnostics=[]
for c in cases:
    if c["id"] not in ("hist001","hist007","dev013","dev014","dev015","dev022","dev023","dev026"):continue
    for b in (3000,12000):
        for m in selection_modes:
            p=selection.retrieve(c["query"],m,10,b,True)
            hits=[{"rank":i,"reason":reason,"anchor_ids":[a.id for a in gold[c["id"]] if covers(r,a)]} for i,(r,reason) in enumerate(p["trace"],1) if any(covers(r,a) for a in gold[c["id"]])]
            diagnostics.append({"id":c["id"],"budget":b,"mode":m,"pool_count":len(p["trace"]),"gold_candidates":hits,"final_anchors":sum(any(covers(r,a) for r in p["records"]) for a in gold[c["id"]])})
# Full detected editorial lines, with verified source offsets; no hidden or reserved prose.
print("EDITORIAL_SCAN "+json.dumps([{"id":r.id,"source":r.source,"sha256":r.source_sha256,"start":r.start,"end":r.end,"text":r.text,"new":r.id in selection.extra and r.id in epi.loc} for r in epi.rows if editorial(r) or set(epi.tags[r.id].labels)&BLOCKED],ensure_ascii=False))
# Audit first two results for five difficult cases, plus new methods at 12k for evidence.
for c in cases:
    if c["id"] not in ("hist001","dev013","dev015","dev022","dev023"):continue
    records={}
    for m in ("union_rrf","union_relation","union_balanced"):
        for i,r in enumerate(get(m,c,3000)["records"][:2],1):
            k=(r.source,r.start,r.end)
            if k not in records:records[k]={"id":r.id,"source":r.source,"sha256":r.source_sha256,"start":r.start,"end":r.end,"text":r.text,"modes":{}}
            records[k]["modes"][m]=i
    print("AUDIT_POOL "+json.dumps({"id":c["id"],"query":c["query"],"records":list(records.values())},ensure_ascii=False))
tracemalloc.start();temp=SelectiveView(epi,view);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();del temp
capacities=[json.loads(subprocess.check_output([sys.executable,__file__,"--capacity",str(n)],text=True)) for n in (128,512,2048)]
assert all(x["ids"]==capacities[0]["ids"] for x in capacities)
for x in capacities:del x["ids"]
print(json.dumps({"status":"SELECTION_DEVELOPMENT_ONLY","head_sha256":head["head_sha256"],"queries":len(cases),"results":results,
 "cache_build_seconds":cache_build,"selection_build_seconds":selection_build,"capacity":cached.capacity,"cache_entries":len(cached.cache),
 "cache_python_peak_bytes":peak,"capacity_benchmarks":capacities,"extra_editorial_excluded":len(selection.extra & set(epi.loc)),
 "memory_limit":"tracemalloc additional cache construction; capacity RSS process peak in fresh subprocess with common views, not incremental RSS; subprocess setup constructs default cache before capacity test",
 "diagnostics":diagnostics,"cached_parity":True,"embedding":"MISSING_NOT_EXECUTED","validation_scored":False,"reserved_scored":False,"integrated":False,"activated":False},ensure_ascii=False))
