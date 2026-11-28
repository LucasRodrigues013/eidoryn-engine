"""Experimental read-only passage retrieval; no learned weights or runtime hook."""
from collections import defaultdict
from .core import require, digest
from .engine6 import Evidence, EvidenceIndex
from .engine6_ai import rank, context_pack

RADIUS=2
MAX_CHARS=1200

def _boundary(r):
    s=r.text.strip()
    return s.startswith("#") or s in ("---","***","___")

def _same(a,b):
    return (a.source,a.source_sha256,a.kind,a.layer,a.audiences,a.entities,a.minute)==(
            b.source,b.source_sha256,b.kind,b.layer,b.audiences,b.entities,b.minute)

def passages(index,sources,audience,at,kinds=None,entities=()):
    """Join only visible, contiguous literal spans with identical metadata.
    Never copy intervening hidden prose. Keep source offsets and classification.
    """
    groups=defaultdict(list)
    for r in index.visible(audience,at,kinds,entities):
        groups[r.source].append(r)
    out={}
    for path,rs in groups.items():
        raw=sources[path]
        rs.sort(key=lambda r:(r.start,r.end,r.id))
        for i,r in enumerate(rs):
            left=right=i
            if not _boundary(r) and r.layer=="episodic":
                for _ in range(RADIUS):
                    if left==0: break
                    a,b=rs[left-1],rs[left]
                    if (_boundary(a) or not _same(a,r) or a.end>b.start
                        or raw[a.end:b.start].strip()
                        or rs[right].end-a.start>MAX_CHARS):break
                    left-=1
                for _ in range(RADIUS):
                    if right==len(rs)-1:break
                    a,b=rs[right],rs[right+1]
                    if (_boundary(b) or not _same(b,r) or a.end>b.start
                        or raw[a.end:b.start].strip()
                        or b.end-rs[left].start>MAX_CHARS):break
                    right+=1
            start,end=rs[left].start,rs[right].end
            if left==right:
                q=r
            else:
                q=Evidence("w_"+digest([path,r.source_sha256,start,end,r.kind,r.layer,
                                        r.audiences,r.entities,r.minute])[:40],
                           path,r.source_sha256,start,end,raw[start:end],
                           r.kind,r.layer,r.audiences,r.entities,r.minute)
            out[q.id]=q
    return EvidenceIndex(tuple(out.values()),sources)

def retrieve(lines,windows,query,audience,at,limit=10,budget=12000,
             mode="hybrid",kinds=None,entities=()):
    require(mode in ("line","passage","hybrid"),"Invalid passage mode")
    require(type(limit) is int and 1<=limit<=100,"Invalid passage limit")
    require(type(budget) is int and budget>=0,"Invalid passage budget")
    def ranked(idx):
        return rank(idx,query,audience,at,limit,"bm25",kinds=kinds,entities=entities)
    if mode=="line":rows=ranked(lines)
    elif mode=="passage":rows=ranked(windows)
    else:
        a,b=ranked(lines),ranked(windows)
        rows=tuple(r for i in range(max(len(a),len(b))) for seq in (a,b) if i<len(seq) for r in (seq[i],))
    # Preserve ranking order, skip fully covered duplicates; never truncate.
    selected=[];used=0
    for r in rows:
        if any(x.source==r.source and x.source_sha256==r.source_sha256
               and x.start<=r.start and x.end>=r.end and _same(x,r) for x in selected):continue
        if used+len(r.text)>budget:continue
        selected.append(r);used+=len(r.text)
        if len(selected)==limit:break
    return {"records":tuple(selected),"used_characters":used,"mode":mode,
            "certified":False,"activated":False}
