"""Read-only compact context experiment. No model calls or campaign writes."""
from collections import defaultdict
from bisect import bisect_left
from .core import require,digest
from .engine6 import Evidence,EvidenceIndex,tokens
from .engine6_passages import _same
from .engine6_indexed import ScopedBM25,terms,pack
from .engine6_structural import StructuralView,is_time,diverse,overlap

def boundary(r):
    s=r.text.strip()
    return s.startswith("#") or s in ("---","***","___") or is_time(r)

def groups(index,sources,audience,at,kinds=None,entities=()):
    require(isinstance(index,EvidenceIndex),"Verified index required")
    by=defaultdict(list)
    for r in index.visible(audience,at,kinds,entities):by[r.source].append(r)
    out=[]
    for path,rs in by.items():
        raw=sources[path];current=[]
        for r in sorted(rs,key=lambda a:(a.start,a.end,a.id)):
            if current:
                p=current[-1]
                if boundary(r) or boundary(p) or not _same(p,r) or p.end>r.start or raw[p.end:r.start].strip():
                    out.append(tuple(current));current=[]
            current.append(r)
        if current:out.append(tuple(current))
    return tuple(out)

def compact(index,sources,audience,at,kinds=None,entities=(),cap=700):
    require(type(cap) is int and cap>=1,"Invalid cap")
    rows={}
    for seq in groups(index,sources,audience,at,kinds,entities):
        for i,r in enumerate(seq):
            l=h=i
            if r.layer=="episodic":
                if i and r.end-seq[i-1].start<=cap:l=i-1
                if i+1<len(seq) and seq[i+1].end-seq[l].start<=cap:h=i+1
            if l==h:q=r
            else:
                a,b=seq[l],seq[h]
                q=Evidence("c_"+digest([r.source,r.source_sha256,a.start,b.end,r.kind,r.layer,r.audiences,r.entities,r.minute])[:40],r.source,r.source_sha256,a.start,b.end,sources[r.source][a.start:b.end],r.kind,r.layer,r.audiences,r.entities,r.minute)
            rows[q.id]=q
    return EvidenceIndex(tuple(rows.values()),sources)

def mix(a,b):
    return tuple(s[i] for i in range(max(len(a),len(b))) for s in (a,b) if i<len(s))

def disjoint(rows,limit,budget):
    """No duplicated characters across compatible spans; preserve whole evidence."""
    require(type(limit) is int and 1<=limit<=100,"Invalid limit")
    require(type(budget) is int and budget>=0,"Invalid budget")
    out=[];used=0
    for r in rows:
        if any(overlap(r,s)>0 for s in out):continue
        if used+len(r.text)>budget:continue
        out.append(r);used+=len(r.text)
        if len(out)==limit:break
    return {"records":tuple(out),"used_characters":used}

class CompactView:
    def __init__(self,lines,sources,audience,at,kinds=None,entities=()):
        self.lines=lines.visible(audience,at,kinds,entities)
        self.short=compact(lines,sources,audience,at,kinds,entities)
        self.rank=ScopedBM25(self.short,audience,at,kinds,entities,mode="morph")
        # Date headers are singleton boundary spans; context limited to immediately
        # following contiguous body records, with identical classification.
        self.headers={}
        by=defaultdict(list)
        for r in self.lines:by[r.source].append(r)
        for path,rs in by.items():
            raw=sources[path];rs.sort(key=lambda r:(r.start,r.end,r.id))
            for i,r in enumerate(rs):
                if not is_time(r):continue
                words=set(terms(r.text,"morph"));p=r
                for a in rs[i+1:i+5]:
                    if boundary(a) or not _same(r,a) or p.end>a.start or raw[p.end:a.start].strip() or a.end-r.end>350:break
                    words.update(terms(a.text,"morph"));p=a
                self.headers[r]=frozenset(words)
    def temporal(self,query):
        if not set(tokens(query))&{"data","hora","horario","quando","cronologia"}:return ()
        q=set(terms(query,"morph"))
        return tuple(sorted(self.headers,key=lambda r:(-len(q&self.headers[r]),r.source,r.start)))
    def ranked(self,query):
        return mix(self.rank.ranked(query,100),self.temporal(query))
    def retrieve(self,query,mode,limit=10,budget=3000,structural=None):
        require(mode in ("compact","disjoint","hybrid"),"Invalid mode")
        a=self.ranked(query)
        if mode=="compact":return diverse(a,limit,budget)
        if mode=="disjoint":return disjoint(a,limit,budget)
        require(isinstance(structural,StructuralView) and structural.lines==self.lines,"Mixed view")
        b=structural.structural(query,100)
        b=mix(b,structural.temporal(query))
        return diverse(mix(b,a),limit,budget)
