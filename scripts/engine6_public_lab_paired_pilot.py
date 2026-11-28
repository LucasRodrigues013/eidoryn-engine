"""Five EXISTING public noncanonical lab episodes, no reserved or new narrative."""
import json,re,sys,subprocess,resource,platform,os
from pathlib import Path
from time import perf_counter_ns
from statistics import median
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_ai import rank,context_pack
from eidoryn.engine6_review_view import ReviewView
from engine6_qualification_instruments import sha,POLICY
ROOT=Path(__file__).resolve().parents[1]
def one(mode):
    t=perf_counter_ns()
    raw=(ROOT/"experiments/engine6-episode-lab/manifest.json").read_bytes();m=json.loads(raw)
    ev=json.loads((ROOT/"evidence/engine6/episode-lab-ci.json").read_bytes())
    hashes={x["id"]:x["sha256"] for x in ev["episode_lab"]["episodes"]}
    sources={};rs=[];cases=[]
    for e in m["episodes"]:
        p=e["path"];assert p=="experiments/engine6-episode-lab/"+e["id"]+".md"
        text=(ROOT/p).read_bytes().decode("utf-8");h=text_hash(text);assert h==hashes[e["id"]]
        sources[p]=text;assert text.count(e["quote"])==1
        a=text.index(e["quote"]);cases.append((e["query"],p,a,a+len(e["quote"])))
        for i,x in enumerate(re.finditer(r"[^\r\n]*\S[^\r\n]*",text)):
            rs.append(Evidence(e["id"]+"_"+str(i),p,h,x.start(),x.end(),x.group(),"draft","episodic",("director",),(),0))
    index=EvidenceIndex(rs,sources)
    view=ReviewView(index,sources,"director",0,["draft"],(),POLICY["cache"]) if mode=="exact_mix" else None
    def batch():
        out=[]
        for q,p,a,b in cases:
            r=view.retrieve(q,"exact_mix",10,12000) if view else context_pack(rank(index,q,"director",0,10,"concept",kinds=["draft"]),12000)
            assert len(r["records"])<=10 and r["used_characters"]<=12000
            assert all(sources[x.source][x.start:x.end]==x.text and text_hash(sources[x.source])==x.source_sha256 for x in r["records"])
            out.append({"hit":any(x.source==p and x.start<=a and x.end>=b for x in r["records"]),"characters":r["used_characters"],"digest":sha(json.dumps([(x.source,x.start,x.end) for x in r["records"]]).encode())})
        return out
    a=batch();cold=perf_counter_ns()-t;warm=[]
    for _ in range(5):
        t=perf_counter_ns();b=batch();warm.append(perf_counter_ns()-t);assert a==b
    return {"cold_ns":cold,"warm_median_ns":median(warm),"rss_peak_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"hits":sum(x["hit"] for x in a),"cases":len(a),"characters":sum(x["characters"] for x in a),"output_digest":sha(json.dumps(a,sort_keys=True).encode()),"manifest_sha256":sha(raw),"source_count":len(sources)}
if __name__=="__main__":
    if len(sys.argv)>1:print(json.dumps(one(sys.argv[1])));sys.exit(0)
    modes=("concept","exact_mix");obs={m:[] for m in modes}
    for i in range(5):
        for m in (modes if i%2==0 else modes[::-1]):
            t=perf_counter_ns();r=json.loads(subprocess.check_output([sys.executable,__file__,m],text=True));r["process_total_ns"]=perf_counter_ns()-t;obs[m].append(r)
    result={}
    for m,rows in obs.items():
        assert len({x["output_digest"] for x in rows})==1
        result[m]={"observations":rows,"median_cold_ns":median(x["cold_ns"] for x in rows),"median_warm_ns":median(x["warm_median_ns"] for x in rows),"median_process_total_ns":median(x["process_total_ns"] for x in rows),"median_rss_peak_kib":median(x["rss_peak_kib"] for x in rows),"hits":rows[0]["hits"],"cases":rows[0]["cases"],"characters":rows[0]["characters"]}
    print(json.dumps({"status":"PUBLIC_LAB_PAIRED_PILOT_NOT_OPERATIONAL_GATE","results":result,"platform":platform.platform(),"python":platform.python_version(),"cpu_count":os.cpu_count(),"contract":POLICY,"repetitions":5,"scope":"five existing lab episodes, five preexisting manifest queries; same corpus and k/budget, not same production output or request preparation; cold includes source loading, verification, index/build, batch; process total includes startup plus warm work; RSS peak includes entire child process; no independent relevance assessment","reserved_accessed":False,"certified":False,"activated":False},sort_keys=True))
