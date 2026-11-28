"""Bounded final development experiment; no runtime hook, no writes or labels."""
from .core import require
from .engine6 import EvidenceIndex
from .engine6_passages import passages
from .engine6_structural import StructuralView
from .engine6_epistemic import EpistemicView
from .engine6_fusion import SelectiveView,key
from .engine6_selection import CoverageView
from .engine6_indexed import ScopedBM25,terms
from .engine6_compact import mix

class Pool(CoverageView):
    def __init__(self,base,rows):
        self.v=base.v;self.epi=base.epi;self.extra=base.extra;self.rows=tuple(rows)
    def ranked(self,q,mode):return self.rows

class ReviewView:
    """Explicit verified evidence scope; no automatic loading of campaign or reserved material."""
    def __init__(self,index,sources,audience,at,kinds=None,entities=(),capacity=512):
        w=passages(index,sources,audience,at,kinds,entities)
        self.structural=StructuralView(index,w,sources,audience,at,kinds,entities)
        self.epi=EpistemicView(index,sources,audience,at,kinds,entities)
        self.v=SelectiveView(self.epi,self.structural,capacity)
        self.base=CoverageView(self.v)
        self.exact=ScopedBM25(w,audience,at,kinds,entities,mode="exact")
    def exact_channel(self,q):
        out=[];seen=set()
        # Exact-word passages complement approximate morphology; safe whole-line
        # context is retained, and the reporting link is not a resolved identity.
        for r in self.exact.ranked(q,30):
            for seed in self.base.clean_fragments(r):
                x=self.v.expand(seed,"forward",800)
                for a in (seed,x):
                    if a is None:continue
                    for b in self.base.clean_fragments(a):
                        k=key(b)
                        if k not in seen:seen.add(k);out.append(b)
        return tuple(out)
    def retrieve(self,q,mode="round",limit=10,budget=12000):
        require(mode in ("round","exact_mix","reserved_mix"),"Unknown review mode")
        require(type(limit) is int and 1<=limit<=100 and type(budget) is int and budget>=0,"Invalid bounds")
        if mode=="round":return self.base.retrieve(q,"union_round",limit,budget)
        a=self.base.ranked(q,"union_round");b=self.exact_channel(q)
        if mode=="exact_mix":
            # Two round-robin candidates per exact channel candidate; fixed before scoring.
            rows=[]
            for i in range(max((len(a)+1)//2,len(b))):
                rows.extend(a[2*i:2*i+2])
                if i<len(b):rows.append(b[i])
            return Pool(self.base,rows).retrieve(q,"fixed",limit,budget)
        # First pass reserves slots and characters; second pass keeps already
        # selected literal lines, then allocates to exact and remaining candidates.
        if limit<3:return Pool(self.base,mix(a,b)).retrieve(q,"fixed",limit,budget)
        first=Pool(self.base,a).retrieve(q,"fixed",limit-2,budget*3//4)["records"]
        return Pool(self.base,tuple(first)+mix(b,a)).retrieve(q,"fixed",limit,budget)
