"""Shadow-only incremental literal coverage and editorial guard."""
from collections import defaultdict
import re
from .core import require
from .engine6_indexed import terms
from .engine6_passages import _same
from .engine6_fusion import SelectiveView,key
from .engine6_epistemic import fold,SPEECH,BLOCKED
from .engine6_compact import mix
from .engine6_structural import overlap

def editorial(r):
    f=fold(r.text)
    # Explicit document-management forms, not generic uses of words like 'fim'.
    return bool(re.match(r"^(encerramento narrativo (?:provisorio|do dia)|nota (?:editorial|de revisao)|rascunho narrativo|fim narrativo|trecho novo apos|edicao consolidada|revisao base)\b",f))

class CoverageView:
    def __init__(self,selective):
        require(isinstance(selective,SelectiveView),"Verified view required")
        self.v=selective;self.epi=selective.epi
        self.extra=frozenset(r.id for r in self.epi.rows if editorial(r))
    def parts(self,r):
        if self.v.descriptor(r) is None:return ()
        rr=self.epi.parts(r)
        return rr if all(a.id not in self.extra for a in rr) else ()
    def clean_fragments(self,r):
        # Only split at verified whole-line boundaries; never remove characters from a line.
        if self.v.descriptor(r) is None:return ()
        rr=self.epi.parts(r);groups=[];cur=[]
        for a in rr:
            if a.id in self.extra:
                if cur:groups.append(tuple(cur));cur=[]
            else:cur.append(a)
        if cur:groups.append(tuple(cur))
        return tuple(self.epi.span(g) for g in groups) if len(groups)!=1 or len(groups[0])!=len(rr) else (r,)
    def join(self,a,b,cap):
        if not _same(a,b) or max(a.start,b.start)>=min(a.end,b.end):return None
        aa,bb=self.parts(a),self.parts(b)
        if not aa or not bb:return None
        seq=sorted(set(aa+bb),key=lambda r:(r.start,r.end,r.id))
        if seq[-1].end-seq[0].start>cap:return None
        # Never join different epistemic structural groups, even if the old seed did.
        if len({self.epi.loc[x.id][0] for x in seq})!=1:return None
        if any(x.end>y.start or self.epi.sources[x.source][x.end:y.start].strip() for x,y in zip(seq,seq[1:])):return None
        return self.epi.span(seq)
    def relation(self,q,depth=40):
        # Generic local lexical relation channel: rank a seed with a nearby dialogue,
        # reporting clause or adjacent action. No inferred speaker identity.
        qt=set(terms(q,"morph"));idx=self.epi.line_rank
        seeds=mix(idx.ranked(q,80),self.v.scene_rank(q,60));scores={};rows={}
        for n,r in enumerate(seeds):
            if r.id in self.extra:continue
            g,i=self.epi.loc[r.id];seq=self.epi.groups[g]
            for j in range(max(0,i-2),min(len(seq),i+3)):
                a=seq[j]
                if a.id in self.extra:continue
                if j!=i and not ("speech" in self.epi.tags[a.id].labels or "speech" in self.epi.tags[r.id].labels or r.text.rstrip().endswith(":")):continue
                l,h=min(i,j),max(i,j);part=seq[l:h+1]
                if any(x.id in self.extra for x in part):continue
                if part[-1].end-part[0].start>800:continue
                x=self.epi.span(part);k=key(x)
                words=qt&set(terms(x.text,"morph"))
                if not words:continue
                weight=sum(idx.idf.get(w,1) for w in words)
                # Reward lexical coverage plus a literal dialogue relation, not its truth.
                speech=any("speech" in self.epi.tags[y.id].labels for y in part)
                score=weight/(1+len(x.text)/900)+.4*speech+.7/(1+n/10)
                if score>scores.get(k,-1):scores[k]=score;rows[k]=x
        return tuple(rows[k] for k in sorted(scores,key=lambda k:(-scores[k],k))[:depth])
    def ranked(self,q,mode):
        if mode=="union_rrf":return self.v.candidates(q,"rrf")
        if mode=="union_round":return self.v.candidates(q,"round_robin")
        if mode=="union_linked":return self.v.parity(q,"lazy_compact")
        if mode=="union_relation":
            # Fuse channels before budget; balance original passage ranking and local relations.
            a=self.v.candidates(q,"rrf");b=self.relation(q)
            c=self.v.parity(q,"lazy_linked");d=self.v.parity(q,"lazy_compact")
            scores=defaultdict(float);rows={}
            for rs,w in ((a,1.3),(b,1),(c,.9),(d,1)):
                seen=set()
                for i,r in enumerate(rs[:80],1):
                    k=key(r)
                    if k in seen:continue
                    seen.add(k);rows[k]=r;scores[k]+=w/(10+i)
            return tuple(rows[k] for k in sorted(scores,key=lambda k:(-scores[k],k)))
        require(mode=="union_balanced","Invalid mode")
        a,b=self.v.seeds(q);c=self.v.scene_rank(q,40);d=self.relation(q)
        ranked=[]
        for r in mix(mix(a,b),mix(c,d)):
            x=self.v.expand(r,"forward",1000)
            if x is not None:ranked.extend((x,r))
        return tuple(ranked)
    def retrieve(self,q,mode,limit=10,budget=3000,trace=False):
        require(type(limit) is int and 1<=limit<=100 and type(budget) is int and budget>=0,"Invalid bounds")
        selected=[];used=0;decisions=[];seen=set()
        cap=max(500,min(1500,budget//max(1,limit//2)))
        for raw in self.ranked(q,mode):
            for r in self.clean_fragments(raw):
                k=key(r)
                if k in seen:continue
                seen.add(k)
                rr=self.parts(r)
                if not rr:continue
                old=[i for i,x in enumerate(selected) if _same(x,r) and max(x.start,r.start)<min(x.end,r.end)]
                covered={a.id for i in old for a in self.parts(selected[i])}
                novel=[a for a in rr if a.id not in covered]
                reason="contained"
                if novel:
                    # Try union of overlapping records, preserving ALL original visible lines.
                    merged=r
                    for i in old:
                        merged=self.join(merged,selected[i],cap)
                        if merged is None:break
                    if old and merged is not None and used-sum(len(selected[i].text) for i in old)+len(merged.text)<=budget:
                        used+=len(merged.text)-sum(len(selected[i].text) for i in old)
                        first=min(old);selected=[x for i,x in enumerate(selected) if i not in old];selected.insert(first,merged)
                        reason="merged"
                    else:
                        # Add only novel contiguous whole lines, if union is too large or unsafe.
                        groups=[];cur=[];ids={a.id for a in novel}
                        for a in rr:
                            if a.id not in ids:
                                if cur:groups.append(tuple(cur));cur=[]
                            else:
                                if cur and self.epi.loc[cur[-1].id][0]!=self.epi.loc[a.id][0]:
                                    groups.append(tuple(cur));cur=[]
                                cur.append(a)
                        if cur:groups.append(tuple(cur))
                        reason="limit" if len(selected)>=limit else "budget"
                        for group in groups:
                            x=self.epi.span(group)
                            if len(selected)>=limit:break
                            if used+len(x.text)>budget:continue
                            selected.append(x);used+=len(x.text);reason="selected_novel"
                if trace:decisions.append((r,reason))
        return {"records":tuple(selected),"used_characters":used,**({"trace":tuple(decisions)} if trace else {})}
