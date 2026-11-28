"""Offline, experimental information retrieval; no generative model or canon writes."""
from collections import Counter
from dataclasses import dataclass
from math import log, exp, isfinite
from time import perf_counter
from .core import require, ident, nonempty, digest
from .engine6 import EvidenceIndex, tokens, partition_audit

# Explicit, inspectable Portuguese concept vocabulary, not learned embeddings.
CONCEPTS = (
    ("viagem","trajeto","percurso","rota","caminho"),
    ("comercio","mercado","troca","negociacao","venda"),
    ("cura","tratamento","medicina","remedio","recuperacao"),
    ("abrigo","refugio","alojamento","moradia","hospedagem"),
    ("agua","irrigacao","canal","reservatorio"),
    ("estudo","pesquisa","aprendizado","investigacao"),
    ("amizade","companheirismo","vinculo","convivencia"),
    ("reparo","conserto","manutencao","restauracao"),
    ("provisoes","mantimentos","suprimentos","alimentos"),
    ("batalha","combate","confronto","luta"),
)
LOOKUP={word:i for i,group in enumerate(CONCEPTS) for word in group}
FEATURES=("overlap","bm25","concept_overlap","entity_overlap")
MODES=("lexical","bm25","concept","learned")

def _concepts(words):
    return {LOOKUP[w] for w in words if w in LOOKUP}

def _graph(rows):
    # Associations only from explicit co-entities in visible relational evidence.
    adjacency={}
    for r in rows:
        if r.layer!="relational":continue
        for a in r.entities:
            adjacency.setdefault(a,set()).update(b for b in r.entities if b!=a)
    return adjacency

def features(index,query,audience,at,kinds=None,entities=(),hints=()):
    require(isinstance(index,EvidenceIndex),"Verified index required")
    q=set(tokens(nonempty(query)));require(bool(q),"Empty query")
    require(isinstance(hints,(tuple,list)),"Invalid relation hints")
    hints=set(hints)
    for h in hints:ident(h)
    rows=index.visible(audience,at,kinds,entities)
    counts=[Counter(tokens(r.text)) for r in rows]
    n=len(rows);avg=sum(sum(c.values()) for c in counts)/max(n,1)
    df=Counter(w for c in counts for w in c)
    cq=_concepts(q);graph=_graph(rows)
    related=hints|{b for a in hints for b in graph.get(a,())}
    out=[]
    ordered_query=sorted(q)
    for r,c in zip(rows,counts):
        bm=0.0
        length=sum(c.values())
        for w in ordered_query:
            tf=c[w]
            if tf:
                idf=log(1+(n-df[w]+.5)/(df[w]+.5))
                bm+=idf*tf*2.2/(tf+1.2*(.25+.75*length/max(avg,1)))
        values=(len(q&set(c))/len(q),bm/(1+bm),
                len(cq&_concepts(c))/max(1,len(cq)),
                len(related&set(r.entities))/max(1,len(related)))
        if any(values):out.append((r,values))
    return out

@dataclass(frozen=True)
class Ranker:
    weights: tuple
    training_sha256: str
    examples: int
    def __post_init__(self):
        require(len(self.weights)==len(FEATURES) and all(type(w) in (int,float) and isfinite(w) and 0<=w<=20 for w in self.weights),"Invalid weights")
        require(isinstance(self.training_sha256,str) and len(self.training_sha256)==64 and all(x in "0123456789abcdef" for x in self.training_sha256),"Training digest required")
        require(type(self.examples) is int and self.examples>0,"Training examples required")

def rank(index,query,audience,at,limit=10,mode="concept",model=None,kinds=None,entities=(),hints=()):
    require(mode in MODES and type(limit) is int and 1<=limit<=100,"Invalid ranking request")
    if mode=="lexical":
        return index.search(query,audience,at,limit,kinds,entities)
    rows=features(index,query,audience,at,kinds,entities,hints)
    if mode=="learned" and model is not None:require(isinstance(model,Ranker),"Invalid learned ranker")
    weights=model.weights if mode=="learned" and model is not None else (0.35,0.35,0.9,0.2)
    if mode=="bm25":weights=(0,1,0,0)
    if mode=="learned" and model is None:
        # Explicit deterministic fallback, never claim a trained model was used.
        weights=(0.35,0.35,0.9,0.2)
    scored=[(sum(w*x for w,x in zip(weights,v)),r) for r,v in rows]
    return tuple(r for score,r in sorted(scored,key=lambda a:(-a[0],-a[1].minute,a[1].id)) if score>0)[:limit]

def _case_features(case):
    rows=features(case["index"],case["query"],case["audience"],case["at"])
    relevant=set(case["relevant"])
    visible={r.id for r in case["index"].visible(case["audience"],case["at"])}
    require(bool(relevant) and relevant<=visible,"Label outside visible evidence")
    byid={r.id:v for r,v in rows}
    positive=[byid.get(i,(0.0,)*len(FEATURES)) for i in sorted(relevant)]
    negative=[byid.get(i,(0.0,)*len(FEATURES)) for i in sorted(visible-relevant)]
    return [(tuple(a-b for a,b in zip(p,n))) for p in positive for n in negative]

def _validate_cases(cases):
    records=[]
    for c in cases:
        require(c["partition"] in ("development","validation"),"Public cases cannot be reserved/blind")
        # Derive source hashes from the actual visible corpus, not declared labels.
        corpus=c["index"].visible(c["audience"],c["at"])
        require(bool(corpus),"Empty case corpus")
        records.append({"id":c["id"],"partition":c["partition"],"lineages":[c["lineage"]],
                        "source_hashes":sorted({r.source_sha256 for r in corpus})})
    return partition_audit(records)

def train(cases,epochs=80):
    require(type(epochs) is int and 1<=epochs<=500,"Invalid training iterations")
    require(bool(cases) and all(c["partition"]=="development" for c in cases),"Only development labels train")
    _validate_cases(cases)
    pairs=[p for c in cases for p in _case_features(c)]
    require(bool(pairs),"No positive/negative training pairs")
    w=[.25]*len(FEATURES)
    # Actual deterministic pairwise logistic gradient descent with nonnegative weights.
    for _ in range(epochs):
        grad=[0.0]*len(w)
        for x in pairs:
            z=sum(a*b for a,b in zip(w,x));loss=1/(1+exp(max(-60,min(60,z))))
            for i,v in enumerate(x):grad[i]-=v*loss
        w=[max(0.0,min(20.0,a-.4*(g/len(pairs)+.01*a))) for a,g in zip(w,grad)]
    training={"cases":[{"id":c["id"],"query":c["query"],"audience":c["audience"],"at":c["at"],
                        "relevant":sorted(c["relevant"]),"lineage":c["lineage"],
                        "corpus":[[r.id,r.source_sha256,r.start,r.end,r.kind,r.layer,list(r.entities),r.minute] for r in c["index"].visible(c["audience"],c["at"])]} for c in cases],
              "pairs":pairs,"epochs":epochs,"features":list(FEATURES),"concepts":CONCEPTS}
    return Ranker(tuple(w),digest(training),len(pairs))

def context_pack(rows,budget):
    """Whole evidence only; budget is Unicode chars of evidence texts, not LLM tokens."""
    require(type(budget) is int and budget>=0,"Invalid budget")
    chosen=[];used=0;seen=set();omitted=[]
    for r in rows:
        key=(r.source,r.source_sha256,r.start,r.end)
        if key in seen:continue
        seen.add(key)
        if used+len(r.text)>budget:
            omitted.append(r.id);continue
        chosen.append(r);used+=len(r.text)
    return {"records":tuple(chosen),"used_characters":used,"omitted":tuple(omitted),"truncated_evidence":False}

def benchmark(cases,k=1):
    require(type(k) is int and 1<=k<=100,"Invalid k")
    audit=_validate_cases(cases)
    dev=[c for c in cases if c["partition"]=="development"]
    val=[c for c in cases if c["partition"]=="validation"]
    require(bool(dev) and bool(val),"Development and validation required")
    model=train(dev);results={}
    for c in val:_case_features(c)
    for mode in MODES:
        recalls=[];rr=[];elapsed=0.0
        for c in val:
            t=perf_counter()
            rows=rank(c["index"],c["query"],c["audience"],c["at"],k,mode,model)
            elapsed+=perf_counter()-t
            relevant=set(c["relevant"]);ids=[r.id for r in rows]
            recalls.append(len(set(ids)&relevant)/len(relevant))
            rr.append(next((1/(i+1) for i,r in enumerate(ids) if r in relevant),0.0))
        results[mode]={"recall_at_k":sum(recalls)/len(val),"mrr_at_k":sum(rr)/len(val),
                       "query_count":len(val),"elapsed_seconds":round(elapsed,6)}
    return {"classification":"PUBLIC_SYNTHETIC_DEVELOPMENT_EVIDENCE","k":k,
            "training_cases":len(dev),"validation_cases":len(val),"training_pairs":model.examples,
            "weights":dict(zip(FEATURES,model.weights)),"training_sha256":model.training_sha256,
            "partition_counts":audit["counts"],"results":results,"independent_blind":False,
            "model_activated":False,"certified":False}
