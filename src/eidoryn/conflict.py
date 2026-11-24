"""Decision support only: plausible candidate strategies, never automatic canon."""
from .core import require,nonempty

def candidates(objective,environment,strategies,demonstrated_advantage=False):
    nonempty(objective);nonempty(environment);results=[]
    for x in strategies:
        require(all(k in x for k in ('name','resources','available','risk','goal_fit')),'Estratégia incompleta')
        require(type(x['risk']) is int and type(x['goal_fit']) is int,'Valores de avaliação inválidos')
        if not set(x['resources'])<=set(x['available']):continue
        results.append({'name':x['name'],'objective':objective,'environment':environment,'priority':x['goal_fit']-x['risk'],'status':'PROPOSTA'})
    return {'strategies':sorted(results,key=lambda x:(-x['priority'],x['name'])),'demonstrated_advantage_preserved':bool(demonstrated_advantage),'outcome':None,'human_review_required':True}
