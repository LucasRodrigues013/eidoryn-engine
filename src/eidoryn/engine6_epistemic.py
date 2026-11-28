"""Experimental epistemic signals and local links, never authoritative fact labels."""
from collections import defaultdict,Counter
from bisect import bisect_left
from dataclasses import dataclass
import re
from .core import require,digest
from .engine6 import Evidence,EvidenceIndex,tokens
from .engine6_indexed import ScopedBM25,terms,pack
from .engine6_passages import _same
from .engine6_structural import diverse,is_time,overlap
from .engine6_compact import CompactView,boundary,mix

BLOCKED=frozenset(("editorial","unexecuted_option"))
def fold(s):return " ".join(tokens(s))
def menu_title(s):return bool(re.match(r"^#{1,6}\s*(proximos caminhos|opcoes|escolhas|alternativas)(\s|$)",s)) or bool(re.match(r"^#{1,6}\s*(próximos caminhos|opções)",s,re.I))
def time_marker(r):
    s=r.text.strip()
    return is_time(r) or bool(re.match(r"^\*?\d{1,2}(?:h|:)\d{2}\s*[·—-]",s))
def hard_boundary(r):return boundary(r) or time_marker(r)

@dataclass(frozen=True)
class Signals:
    labels: tuple
    speaker: str|None=None
    attribution: str|None=None

# Only explicit attribution patterns; no guessed names, no actor access grants.
SPEECH=re.compile(r"—\s*(?:disse|perguntou|respondeu|sussurrou|exclamou|avisou|acrescentou|explicou|murmurou)\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ÿ-]+)\b")
def classify(r,in_menu=False):
    s=r.text.strip(); f=fold(s); labels=[]
    if in_menu or re.match(r"^acao livre\b",f):return Signals(("unexecuted_option",))
    if s.startswith(">") or re.match(r"^(trecho novo|rascunho narrativo|fim narrativo|edicao consolidada|revisao base|nota editorial)\b",f):return Signals(("editorial",))
    if hard_boundary(r):return Signals(("structural_metadata",))
    if s.startswith("—"):labels.append("speech")
    if s.startswith("*") and s.endswith("*") and not s.startswith("**"):labels.append("private_thought_cue")
    if re.search(r"\b(pretend\w*|planej\w*|decid\w*|queria|desejava|prometeu)\b",f):labels.append("intention_cue")
    if re.search(r"\b(poderia\w*|talvez|possibilidade\w*|se acaso|seria|permaneceria|faria)\b",f):labels.append("possibility_cue")
    if re.search(r"\b(supunha|hipotese\w*|parecia|imagin\w*|suspeit\w*)\b",f):labels.append("hypothesis_cue")
    if re.search(r"\b(ouviu falar|ouvira falar|disseram|rumor\w*|contaram|segundo)\b",f):labels.append("hearsay_cue")
    if re.search(r"\b(sabia|conhecia|lembrou|lembrava|pensou|percebeu|nao sabia)\b",f):labels.append("character_knowledge_cue")
    if not labels:labels.append("narrative_unqualified")
    m=SPEECH.search(s) if s.startswith("—") else None
    return Signals(tuple(labels),m.group(1) if m else None,"explicit_reporting_clause" if m else None)

class EpistemicView:
    """Build a new visible sidecar, separate from canonical status and actor knowledge."""
    def __init__(self,index,sources,audience,at,kinds=None,entities=()):
        require(isinstance(index,EvidenceIndex),"Verified index required")
        self.rows=index.visible(audience,at,kinds,entities); self.sources=sources
        self.tags={};self.groups=[];self.loc={};by=defaultdict(list)
        for r in self.rows:by[r.source].append(r)
        for path,rs in by.items():
            rs.sort(key=lambda r:(r.start,r.end,r.id));raw=sources[path];menu=False;current=[];prev=None
            def flush():
                if current:
                    j=len(self.groups);self.groups.append(tuple(current))
                    for i,a in enumerate(current):self.loc[a.id]=(j,i)
                    current.clear()
            for r in rs:
                s=r.text.strip()
                gap=prev is not None and (not _same(prev,r) or prev.end>r.start or raw[prev.end:r.start].strip())
                # Do not assume an unseen menu ended. Reset only on explicit next heading.
                if s.startswith("#"):
                    # normal nested headings inside a menu remain options
                    if re.match(r"^#{1,2}\s",s):menu=False
                    if menu_title(s):menu=True
                sig=classify(r,menu);self.tags[r.id]=sig
                blocked=bool(set(sig.labels)&BLOCKED)
                if gap or blocked or hard_boundary(r) or (prev and hard_boundary(prev)):flush()
                if not blocked:
                    current.append(r)
                    if hard_boundary(r):flush()
                prev=r
            flush()
        allowed=[r for r in self.rows if r.id in self.loc]
        self.clean=EvidenceIndex(allowed,sources)
        self.line_rank=ScopedBM25(self.clean,audience,at,kinds,entities,mode="morph")
        self.short=CompactView(self.clean,sources,audience,at,kinds,entities)
        self.by=by;self.starts={p:[a.start for a in rs] for p,rs in by.items()}
        # All spans are literal; every covered line must be visible, same metadata and allowed.
        self._projection={}
    def parts(self,r):
        seq=self.by.get(r.source,());ss=self.starts.get(r.source,())
        a=bisect_left(ss,r.start);b=bisect_left(ss,r.end)
        rr=seq[a:b]
        if not rr or rr[0].start!=r.start or rr[-1].end!=r.end or any(not _same(r,x) for x in rr):return ()
        if any(x.end>y.start or self.sources[r.source][x.end:y.start].strip() for x,y in zip(rr,rr[1:])):return ()
        return tuple(rr)
    def safe(self,r):
        rr=self.parts(r)
        return bool(rr) and all(a.id in self.loc for a in rr)
    def span(self,seq):
        a,b=seq[0],seq[-1]
        if len(seq)==1:return a
        return Evidence("e_"+digest([a.source,a.source_sha256,a.start,b.end,a.kind,a.layer,a.audiences,a.entities,a.minute])[:40],a.source,a.source_sha256,a.start,b.end,self.sources[a.source][a.start:b.end],a.kind,a.layer,a.audiences,a.entities,a.minute)
    def linked(self,r,radius=3,cap=1500):
        rr=self.parts(r)
        if not rr or any(a.id not in self.loc for a in rr):return r
        g,i=self.loc[rr[0].id];h,j=self.loc[rr[-1].id]
        if g!=h:return r
        seq=self.groups[g]
        # Alternate adjacent sides; no crossing hidden gaps, structural or editorial bounds.
        l,u=i,j
        for d in range(1,radius+1):
            if i-d>=0 and seq[u].end-seq[i-d].start<=cap:l=i-d
            if j+d<len(seq) and seq[j+d].end-seq[l].start<=cap:u=j+d
        return self.span(seq[l:u+1])
    def speech_links(self,r):
        rr=self.parts(r)
        if not rr or not self.safe(r):return ()
        out=[]
        for a in rr:
            g,i=self.loc[a.id];seq=self.groups[g]
            if "speech" in self.tags[a.id].labels and i and seq[i-1].text.rstrip().endswith(":"):
                # Literal reporting context only; no resolved speaker identity.
                out.append((seq[i-1].id,a.id,"adjacent_reporting_context"))
        return tuple(out)
    def retrieve(self,query,mode,structural,limit=10,budget=3000):
        require(mode in ("filtered","linked","linked_compact","linked_lines"),"Invalid mode")
        require(structural.lines==self.rows,"Mixed view")
        a=mix(structural.structural(query,100),structural.temporal(query))
        a=tuple(r for r in a if self.safe(r))
        if mode=="filtered":return diverse(a,limit,budget)
        if mode=="linked_lines":a=mix(a,self.line_rank.ranked(query,100))
        if mode=="linked_compact":a=mix(a,self.short.ranked(query))
        # Enrich seeds with verified local context; fallback to original seed if needed.
        ranked=[]
        for r in a:
            if not self.safe(r):continue
            x=self.linked(r,radius=3,cap=1500 if mode=="linked" else 1000)
            ranked.extend((x,r) if x!=r else (r,))
        return diverse(ranked,limit,budget)
