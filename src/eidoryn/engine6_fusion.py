"""Scope-local, bounded offset cache and pre-budget rank fusion; shadow only."""
from collections import OrderedDict,defaultdict
from math import sqrt
from .core import require
from .engine6_indexed import terms
from .engine6_structural import StructuralView,overlap
from .engine6_epistemic import EpistemicView,BLOCKED
from .engine6_compact import mix

def key(r):
    return (r.source,r.source_sha256,r.start,r.end,r.kind,r.layer,r.audiences,r.entities,r.minute)

class SelectiveView:
    def __init__(self,epi,structural,capacity=512):
        require(isinstance(epi,EpistemicView) and isinstance(structural,StructuralView) and epi.rows==structural.lines,"Mixed view")
        require(type(capacity) is int and 1<=capacity<=4096,"Invalid cache capacity")
        self.epi=epi;self.structural=structural;self.capacity=capacity
        self.cache=OrderedDict();self.hits=0;self.misses=0;self.evictions=0
        self.meta=defaultdict(list);self.modal=set()
        # Reuse lexical postings, no duplicated text or body token sets.
        for i,r in enumerate(epi.line_rank.rows):
            for w in set(w for h in structural.meta.get(r.id,()) if epi.safe(h) for w in terms(h.text,"morph")):
                self.meta[w].append(i)
            if set(epi.tags[r.id].labels)&{"possibility_cue","hypothesis_cue","intention_cue","hearsay_cue"}:self.modal.add(i)
    def descriptor(self,r):
        k=key(r)
        # Check actual bytes before reuse, even when metadata matches.
        if self.epi.sources.get(r.source,"")[r.start:r.end]!=r.text:return None
        if k in self.cache:
            self.hits+=1;self.cache.move_to_end(k);return self.cache[k]
        self.misses+=1
        rr=self.epi.parts(r);d=None
        if rr and all(a.id in self.epi.loc for a in rr):
            g,i=self.epi.loc[rr[0].id];h,j=self.epi.loc[rr[-1].id]
            d=(g,i,j) if g==h else (-1,0,0)
        self.cache[k]=d
        if len(self.cache)>self.capacity:self.cache.popitem(last=False);self.evictions+=1
        return d
    def expand(self,r,mode,cap):
        d=self.descriptor(r)
        if d is None:return None
        g,i,j=d
        if g<0:return r
        seq=self.epi.groups[g];l,u=i,j
        if mode=="forward":
            for k in range(j+1,min(j+5,len(seq))):
                if seq[k].end-r.start>cap:break
                u=k
        else:
            for n in range(1,4):
                if i-n>=0 and seq[u].end-seq[i-n].start<=cap:l=i-n
                if j+n<len(seq) and seq[j+n].end-seq[l].start<=cap:u=j+n
        # Preserve the legacy expansion identifier even for unchanged multi-line spans.
        return self.epi.span(seq[l:u+1])
    def scene_rank(self,q,limit=50):
        idx=self.epi.line_rank;scores=defaultdict(float);body=set()
        for w in sorted(set(terms(q,"morph"))):
            iw=idx.idf.get(w,1);ids={i for i,_ in idx.postings.get(w,())}
            for i in ids:scores[i]+=iw;body.add(i)
            for i in self.meta.get(w,()):
                if i not in ids:scores[i]+=.5*iw
        for i in self.modal:
            if i in scores:scores[i]*=.8
        return tuple(idx.rows[i] for i in sorted(body,key=lambda i:(-scores[i],-idx.rows[i].minute,idx.rows[i].id))[:limit])
    def seeds(self,q):
        a=tuple(r for r in mix(self.structural.structural(q,100),self.structural.temporal(q)) if self.descriptor(r) is not None)
        b=tuple(r for r in self.epi.short.ranked(q) if self.descriptor(r) is not None)
        return a,b
    def parity(self,q,mode):
        a,b=self.seeds(q)
        if mode=="lazy_compact":a=mix(a,b)
        ranked=[]
        for r in a:
            x=self.expand(r,"symmetric",1000 if mode=="lazy_compact" else 1500)
            if x is not None:ranked.extend((x,r) if x!=r else (r,))
        return tuple(ranked)
    def streams(self,q):
        a,b=self.seeds(q);c=self.scene_rank(q,40)
        # No channel has a delivery budget. Each is deduplicated by exact offsets.
        def channel(rs,mode,cap,depth=30):
            out=[];seen=set()
            for r in rs[:depth]:
                x=self.expand(r,mode,cap) if mode!="seed" else r
                if x is None:continue
                for s in (x,r):
                    k=key(s)
                    if k not in seen:seen.add(k);out.append(s)
            return tuple(out)
        return (channel(a,"seed",0),channel(a,"symmetric",1500),channel(mix(a,b),"symmetric",1000),
                channel(mix(a,b),"forward",1000),channel(c,"forward",1000),channel(c,"seed",0))
    def candidates(self,q,mode):
        if mode.startswith("lazy_"):return self.parity(q,mode)
        streams=self.streams(q)
        if mode=="round_robin":
            # Rank-level diversity before final budget, rather than packing each stream.
            rs=[]
            for seq in streams:
                v=[]
                for r in seq:
                    if not any(overlap(r,x)>=.5 for x in v):v.append(r)
                    if len(v)==20:break
                rs.append(v)
            return tuple(r[i] for i in range(max(map(len,rs),default=0)) for r in rs if i<len(r))
        # Weighted reciprocal-rank fusion, exact spans. Channel weights fixed, no labels.
        scores=defaultdict(float);rows={}
        weights=(1.5,1,1.2,1,1,0.8)
        for seq,w in zip(streams,weights):
            for i,r in enumerate(seq,1):
                k=key(r);rows[k]=r;scores[k]+=w/(12+i)
        return tuple(rows[k] for k in sorted(scores,key=lambda k:(-scores[k],k)))
    def retrieve(self,q,mode,limit=10,budget=3000,trace=False):
        require(mode in ("lazy_linked","lazy_compact","round_robin","rrf","coverage"),"Invalid mode")
        require(type(limit) is int and 1<=limit<=100 and type(budget) is int and budget>=0,"Invalid bounds")
        ranked=self.candidates(q,mode)
        if mode=="coverage":
            # Mild novelty/coverage rerank over fixed fused pool, with length penalty.
            qt=set(terms(q,"morph"));seen=set();todo=list(dict.fromkeys(ranked[:100]));chosen=[]
            words={r:qt&set(terms(r.text,"morph")) for r in todo}
            rank={r:i for i,r in enumerate(todo,1)}
            while todo and len(chosen)<100:
                def score(r):
                    novelty=len(words[r]-seen)/max(1,len(qt))
                    return (1/(12+rank[r])+.025*novelty)/max(1,sqrt(len(r.text)/max(300,budget//max(1,limit))))
                r=max(todo,key=lambda r:(score(r),-rank[r]));todo.remove(r);chosen.append(r);seen.update(words[r])
            ranked=tuple(chosen)+ranked[100:]
        selected=[];used=0;decisions=[]
        for r in ranked:
            if len(selected)==limit:reason="limit"
            elif any(overlap(r,s)>=.5 for s in selected):reason="overlap"
            elif used+len(r.text)>budget:reason="budget"
            else:reason="selected";selected.append(r);used+=len(r.text)
            if trace:decisions.append((r,reason))
            elif len(selected)==limit:break
        result={"records":tuple(selected),"used_characters":used}
        if trace:result["trace"]=tuple(decisions)
        return result
