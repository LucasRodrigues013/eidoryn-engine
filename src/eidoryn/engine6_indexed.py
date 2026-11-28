"""Experimental scoped inverted BM25 index; literal evidence remains unchanged.
No network, training, runtime hook or campaign writes.
"""
from collections import Counter, defaultdict
from math import log
from .core import require, nonempty
from .engine6 import EvidenceIndex,tokens,KINDS
from .engine6_passages import _same

# Generic Portuguese function words; preserve negation, numbers, and names.
STOP=frozenset("a o as os um uma uns umas de da do das dos em na no nas nos ao aos a que qual quais quem quando onde como por para com e ou se sua seu suas seus ele ela eles elas isso isto esse essa este esta foi ser era tinha tem mais muito".split())

def morph(w):
    """Light, intentionally approximate prefix key, not a linguistic lemma.
    Keep short terms, numeric tokens and negation. No case-specific vocabulary."""
    if not w.isalpha() or len(w)<5:return w
    return w[:5]

def terms(text,mode):
    ts=tokens(text)
    if mode=="exact":return ts
    require(mode=="morph","Invalid normalization")
    return [morph(w) for w in ts if w not in STOP]

class ScopedBM25:
    """Build only from a single verified visible view; never reuse across scopes."""
    def __init__(self,index,audience,at,kinds=None,entities=(),mode="exact"):
        require(isinstance(index,EvidenceIndex),"Verified index required")
        require(mode in ("exact","morph"),"Invalid normalization")
        self.mode=mode
        self.rows=index.visible(audience,at,kinds,entities)
        self.scope=(audience,at,frozenset(KINDS if kinds is None else kinds),frozenset(entities))
        self.source_refs=frozenset((r.source,r.source_sha256) for r in self.rows)
        self.lengths=[];self.postings=defaultdict(list)
        for i,r in enumerate(self.rows):
            c=Counter(terms(r.text,mode))
            self.lengths.append(sum(c.values()))
            for w,tf in c.items():self.postings[w].append((i,tf))
        n=len(self.rows);avg=sum(self.lengths)/max(n,1)
        self.norm=[1.2*(.25+.75*l/max(avg,1)) for l in self.lengths]
        self.idf={w:log(1+(n-len(p)+.5)/(len(p)+.5)) for w,p in self.postings.items()}
    def ranked(self,query,limit=10):
        require(type(limit) is int and 1<=limit<=100,"Invalid retrieval limit")
        q=tokens(nonempty(query));require(bool(q),"Empty query")
        scores=defaultdict(float)
        for w in sorted(set(terms(query,self.mode))):
            if w not in self.idf:continue
            for i,tf in self.postings[w]:
                scores[i]+=self.idf[w]*tf*2.2/(tf+self.norm[i])
        # Preserve exact legacy BM25 floating-point transform and tie semantics.
        keys=sorted(scores,key=lambda i:(-scores[i]/(1+scores[i]),-self.rows[i].minute,self.rows[i].id))
        return tuple(self.rows[i] for i in keys[:limit] if scores[i]>0)

def pack(rows,limit,budget):
    require(type(limit) is int and 1<=limit<=100,"Invalid retrieval limit")
    require(type(budget) is int and budget>=0,"Invalid budget")
    selected=[];used=0
    for r in rows:
        if any(_same(x,r) and x.start<=r.start and x.end>=r.end for x in selected):continue
        if used+len(r.text)>budget:continue
        selected.append(r);used+=len(r.text)
        if len(selected)==limit:break
    return {"records":tuple(selected),"used_characters":used}

def interleave(a,b):
    return tuple(seq[i] for i in range(max(len(a),len(b))) for seq in (a,b) if i<len(seq))

def retrieve(indexes,query,mode,limit=10,budget=12000):
    require(mode in ("exact_line","exact_passage","exact_hybrid","morph_line","morph_passage","morph_hybrid","fusion"),"Invalid mode")
    required={"exact_line":("exact_line",),"exact_passage":("exact_passage",),
              "morph_line":("morph_line",),"morph_passage":("morph_passage",),
              "exact_hybrid":("exact_line","exact_passage"),
              "morph_hybrid":("morph_line","morph_passage"),
              "fusion":("exact_line","exact_passage","morph_line","morph_passage")}[mode]
    require(all(k in indexes and isinstance(indexes[k],ScopedBM25)
                and indexes[k].mode==k.split("_")[0] for k in required),"Missing or mismatched index")
    first=indexes[required[0]]
    require(all(indexes[k].scope==first.scope and indexes[k].source_refs==first.source_refs
                for k in required),"Mixed retrieval scope or sources")
    def r(k):return indexes[k].ranked(query,limit)
    if len(required)==1: rows=r(mode)
    elif mode=="exact_hybrid":rows=interleave(r("exact_line"),r("exact_passage"))
    elif mode=="morph_hybrid":rows=interleave(r("morph_line"),r("morph_passage"))
    else:rows=interleave(interleave(r("exact_line"),r("exact_passage")),
                         interleave(r("morph_line"),r("morph_passage")))
    return pack(rows,limit,budget)
