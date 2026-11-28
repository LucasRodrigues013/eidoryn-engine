"""Read-only structural retrieval experiments, with verified literal evidence."""
from collections import defaultdict,Counter
from bisect import bisect_left,bisect_right
import re
from .core import require
from .engine6 import EvidenceIndex,tokens
from .engine6_indexed import ScopedBM25,terms,pack
from .engine6_passages import _same

def is_time(r):
    return bool(re.search(r"\b\d{1,2}(?:h|:)\d{2}\b",r.text,re.I) and
                re.search(r"\b(?:ano|\d{1,2} de)\b",r.text,re.I) and len(r.text)<350)

def overlap(a,b):
    if not _same(a,b):return 0
    return max(0,min(a.end,b.end)-max(a.start,b.start))/min(len(a.text),len(b.text))

def diverse(rows,limit,budget):
    require(type(limit) is int and 1<=limit<=100,"Invalid limit")
    require(type(budget) is int and budget>=0,"Invalid budget")
    chosen=[];used=0
    for r in rows:
        if any(overlap(r,s)>=.5 for s in chosen):continue
        if used+len(r.text)>budget:continue
        chosen.append(r);used+=len(r.text)
        if len(chosen)==limit:break
    return {"records":tuple(chosen),"used_characters":used}

class StructuralView:
    """Metadata only from adjacent, visible literal lines. Never alters evidence."""
    def __init__(self,lines,windows,sources,audience,at,kinds=None,entities=()):
        require(isinstance(lines,EvidenceIndex) and isinstance(windows,EvidenceIndex),"Verified indexes required")
        self.base=ScopedBM25(windows,audience,at,kinds,entities,mode="morph")
        self.lines=lines.visible(audience,at,kinds,entities)
        self.rows=self.base.rows
        # Verify every passage is covered by visible, matching line spans and whitespace.
        by=defaultdict(list)
        for r in self.lines:by[r.source].append(r)
        self.meta={};self.headers=[]
        for path,rs in by.items():
            rs.sort(key=lambda r:(r.start,r.end,r.id));raw=sources[path]
            header=[];prev=None
            for r in rs:
                if prev is None or not _same(prev,r) or prev.end>r.start or raw[prev.end:r.start].strip():
                    header=[]
                if r.text.strip() in ("---","***","___"):header=[]
                if r.text.lstrip().startswith("#"):header=[r]
                if is_time(r):
                    header=[h for h in header if not is_time(h)]+[r]
                    self.headers.append(r)
                self.meta[r.id]=tuple(header);prev=r
        starts={p:[a.start for a in rs] for p,rs in by.items()}
        self.window_meta={}
        for r in self.rows:
            seq=by[r.source];ss=starts[r.source]
            rs=[a for a in seq[bisect_left(ss,r.start):bisect_left(ss,r.end)] if a.end<=r.end and _same(r,a)]
            require(bool(rs) and rs[0].start==r.start and rs[-1].end==r.end,"Unverified passage scope")
            require(all(a.end<=b.start and not sources[r.source][a.end:b.start].strip() for a,b in zip(rs,rs[1:])),"Hidden gap")
            self.window_meta[r.id]=frozenset(w for a in rs for h in self.meta[a.id] for w in terms(h.text,"morph"))
        self.header_terms={r.id:frozenset(terms(r.text,"morph")) for r in self.headers}
        self.header_context={}
        for r in self.headers:
            seq=by[r.source];ss=starts[r.source]
            # Include only same-scope adjacent records; no hidden text is copied.
            near=seq[bisect_left(ss,r.start-350):bisect_right(ss,r.start+350)]
            self.header_context[r.id]=frozenset(w for a in near if _same(a,r) for w in terms(a.text,"morph"))
    def structural(self,query,pool):
        q=set(terms(query,"morph"))
        ranked=self.base.ranked(query,pool)
        # Rank signal only; metadata is not an answer or fabricated time.
        scores={r.id:1/(10+i)+.03*len(q&self.window_meta[r.id])/max(1,len(q)) for i,r in enumerate(ranked,1)}
        return tuple(sorted(ranked,key=lambda r:(-scores[r.id],r.id)))
    def temporal(self,query):
        # Generic intent, not case IDs, labels, or fictional date values.
        q=set(tokens(query))
        if not (q&{"data","hora","horario","quando","cronologia"}):return ()
        qt=set(terms(query,"morph"))
        # Include immediate visible neighbor text only as a ranking signal.
        scores=[]
        for r in self.headers:
            context=self.header_context[r.id]
            shared=len(qt&context)
            scores.append((shared,len(qt&self.header_terms[r.id]),r))
        return tuple(r for _,_,r in sorted(scores,key=lambda x:(-x[0],-x[1],x[2].source,x[2].start)))
    def retrieve(self,query,mode,limit=10,budget=3000):
        require(mode in ("baseline","pool","diverse","structure","combined"),"Invalid mode")
        if mode=="baseline":return pack(self.base.ranked(query,limit),limit,budget)
        if mode=="pool":return pack(self.base.ranked(query,50),limit,budget)
        if mode=="diverse":return diverse(self.base.ranked(query,50),limit,budget)
        ranked=self.structural(query,50)
        headers=self.temporal(query)
        if headers:
            ranked=tuple(s[i] for i in range(max(len(ranked),len(headers))) for s in (ranked,headers) if i<len(s))
        return (diverse if mode=="combined" else pack)(ranked,limit,budget)
