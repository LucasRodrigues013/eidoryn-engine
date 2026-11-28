"""Development-only cached epistemic retrieval. No claims, knowledge grants or writes."""
from collections import defaultdict,Counter
from dataclasses import dataclass,replace
import re
from .core import require
from .engine6 import Evidence
from .engine6_indexed import terms
from .engine6_passages import _same
from .engine6_structural import diverse,overlap,StructuralView
from .engine6_compact import mix
from .engine6_epistemic import EpistemicView,classify,BLOCKED,SPEECH,hard_boundary

@dataclass(frozen=True)
class Clause:
    start:int
    end:int
    cues:tuple
    speaker_mention:str|None
    attribution_start:int|None
    attribution_end:int|None

def clauses(r,tag):
    """Conservative punctuation spans, not syntactic propositions or truth labels."""
    out=[]
    # Do not split decimal numbers, abbreviations, or ellipsis at arbitrary dots.
    for m in re.finditer(r"\S.*?(?:[.!?;](?=\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ]|\s*$)|$)",r.text):
        a,b=m.span()
        if b<=a:continue
        x=replace(r,start=r.start+a,end=r.start+b,text=r.text[a:b])
        sig=classify(x,bool(set(tag.labels)&{"unexecuted_option"}))
        cues=set(sig.labels)
        # Inherit discourse context, but not an entire paragraph's modal words.
        cues.update(set(tag.labels)&{"speech","private_thought_cue","editorial","unexecuted_option","structural_metadata"})
        if "editorial" in cues or "unexecuted_option" in cues:cues.discard("narrative_unqualified")
        # Only literal reporting phrase offsets; mention is not identity resolution.
        at=SPEECH.search(x.text) if "speech" in cues else None
        if re.search(r"\b(?:nao|nunca|jamais|nem)\b"," ".join(terms(x.text,"exact"))):cues.add("negation_cue")
        out.append(Clause(x.start,x.end,tuple(sorted(cues)),at.group(1) if at else None,x.start+at.start(1) if at else None,x.start+at.end(1) if at else None))
    return tuple(out)

class CachedView:
    """Scope-local eager projection and bounded expansion; compare exact old behavior."""
    def __init__(self,epi,structural):
        require(isinstance(epi,EpistemicView) and isinstance(structural,StructuralView) and epi.rows==structural.lines,"Mixed view")
        self.epi=epi;self.structural=structural
        self.claims={r.id:clauses(r,epi.tags[r.id]) for r in epi.rows}
        self.safe_rows={};self.expansion={};self.forward={};self.words={};self.local_context={}
        seeds=set(structural.rows)|set(structural.headers)|set(epi.short.rank.rows)|set(epi.short.headers)|set(epi.line_rank.rows)
        for r in seeds:
            if not epi.safe(r) or epi.sources[r.source][r.start:r.end]!=r.text:continue
            self.safe_rows[r]=r
            rr=epi.parts(r);g,i=epi.loc[rr[0].id];h,j=epi.loc[rr[-1].id]
            # Cache old exact variants and asymmetric response-bearing alternatives.
            self.expansion[r]=(epi.linked(r,3,1000),epi.linked(r,3,1500))
            self.words[r]=frozenset(terms(r.text,"morph"))
            if g!=h:
                self.forward[r]=r;self.local_context[r]=self.words[r];continue
            seq=epi.groups[g];u=j
            for k in range(j+1,min(j+5,len(seq))):
                if seq[k].end-r.start>1000:break
                u=k
            self.forward[r]=epi.span(seq[i:u+1])
            self.local_context[r]=frozenset(terms(self.forward[r].text,"morph"))
        # Literal scene headers provide scoring features, not new evidence.
        self.scene_postings=defaultdict(list);self.scene_terms={};self.body_terms={};self.modal={}
        for r in epi.line_rank.rows:
            body=frozenset(terms(r.text,"morph"));self.body_terms[r]=body
            headers=structural.meta.get(r.id,())
            meta=frozenset(w for h in headers if h in self.safe_rows for w in terms(h.text,"morph"))
            self.scene_terms[r]=meta
            self.modal[r]=bool(set(epi.tags[r.id].labels)&{"possibility_cue","hypothesis_cue","intention_cue","hearsay_cue"})
            for w in body|meta:self.scene_postings[w].append(r)
    def structural_seeds(self,q,pool=100):
        return tuple(r for r in mix(self.structural.structural(q,pool),self.structural.temporal(q)) if r in self.safe_rows)
    def cached(self,q,mode,limit,budget):
        a=self.structural_seeds(q)
        if mode=="cached_compact":a=mix(a,self.epi.short.ranked(q))
        ranked=[]
        for r in a:
            if r not in self.safe_rows:continue
            x=self.expansion[r][0 if mode=="cached_compact" else 1]
            ranked.extend((x,r) if x!=r else (r,))
        return diverse(ranked,limit,budget)
    def scene_rank(self,q,limit=50):
        qt=set(terms(q,"morph"));scores=defaultdict(float);body_hits=defaultdict(int)
        # Only lexical context; no semantic claim of event, location or actor identity.
        for w in sorted(qt):
            for r in self.scene_postings.get(w,()):
                if w in self.body_terms[r]:
                    scores[r]+=self.epi.line_rank.idf.get(w,1);body_hits[r]+=1
                elif w in self.scene_terms[r]:scores[r]+=.5*self.epi.line_rank.idf.get(w,1)
        for r in scores:
            if self.modal[r]:scores[r]*=.8
        return tuple(sorted((r for r in scores if body_hits[r]),key=lambda r:(-scores[r],-r.minute,r.id))[:limit])
    def adaptive(self,q,mode,limit,budget):
        a=self.structural_seeds(q,100)
        b=tuple(r for r in self.epi.short.ranked(q) if r in self.safe_rows)
        c=self.scene_rank(q)
        # Preserve top ranked seeds; expansions consume remaining slots/characters.
        ranked=[]
        if mode=="balanced":
            for r in mix(a,b):
                x=self.forward[r]
                ranked.extend((x,r) if len(x.text)<=max(300,budget//max(1,limit//2)) else (r,x))
        elif mode=="seed_first":
            ranked.extend(a[:3])
            for r in mix(a,b):
                x=self.expansion[r][0]
                ranked.extend((x,r))
        elif mode=="scene":
            for r in mix(mix(a,c),b):
                x=self.forward[r];ranked.extend((x,r) if len(x.text)<=max(300,budget//max(1,limit//2)) else (r,x))
        elif mode=="converge":
            # Interleave large, compact and location-aware candidate channels.
            for r in mix(mix(a,b),c):
                x,y=self.expansion[r];f=self.forward[r]
                ranked.extend((f,x,y,r) if budget>=6000 else (r,f,x))
        return diverse(ranked,limit,budget)
    def retrieve(self,q,mode,limit=10,budget=3000):
        require(mode in ("cached_linked","cached_compact","balanced","seed_first","scene","converge"),"Invalid mode")
        require(type(limit) is int and 1<=limit<=100 and type(budget) is int and budget>=0,"Invalid budget or limit")
        if mode.startswith("cached"):return self.cached(q,mode,limit,budget)
        return self.adaptive(q,mode,limit,budget)
