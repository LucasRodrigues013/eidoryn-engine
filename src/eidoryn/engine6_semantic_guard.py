"""Experimental campaign retrieval safeguard. No runtime integration or activation.
A model with both lexical coefficients zero is not an adequate learned ranker
for historical prose without explicit entity hints. Use a declared fallback,
not an ID-dependent claim of learned ranking quality.
"""
from .engine6_ai import rank, Ranker

def guarded_rank(index, query, audience, at, limit=10, mode="learned",
                 model=None, kinds=None, entities=(), hints=()):
    selected=mode
    reason=None
    if (mode=="learned" and isinstance(model,Ranker)
        and model.weights[0]==0 and model.weights[1]==0 and not hints):
        selected="bm25"
        reason="DEGENERATE_LEXICAL_WEIGHTS_NO_ENTITY_HINTS"
    rows=rank(index,query,audience,at,limit,selected,model,kinds,entities,hints)
    if reason and not rows:
        selected="concept"
        rows=rank(index,query,audience,at,limit,selected,None,kinds,entities,hints)
    return {"records":rows,"requested_mode":mode,"effective_mode":selected,
            "fallback_reason":reason,"certified":False,"activated":False}
