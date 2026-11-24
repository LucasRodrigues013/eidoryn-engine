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


def actor_strategies(state, actor, strategies):
    """Rank only strategies supported by the actor's own goals, memory and resources.

    All outputs remain proposals; no power cancellation or combat resolution.
    """
    from .core import exact_keys, ident, integer
    require(state.get('mode')=='synthetic','Campanha oficial bloqueada')
    require(actor in state['actors'] and actor!='player','Ator autônomo inválido')
    profile=state['actors'][actor];stock=state['inventory'].get(actor,{});knowledge=state['knowledge'].get(actor,{})
    viable=[];blocked=[];seen=set()
    for x in strategies:
        exact_keys(x,('id','goal','location','requires','known_facts','duration','risk','urgency','action'))
        i=ident(x['id']);require(i not in seen,'Estratégia duplicada');seen.add(i);nonempty(x['action']);nonempty(x['goal']);integer(x['duration'],1);integer(x['risk']);integer(x['urgency'])
        require(x['location'] in state['locations'],'Local inexistente');require(isinstance(x['requires'],dict) and all(type(n) is int and n>=0 for n in x['requires'].values()),'Recursos inválidos')
        require(isinstance(x['known_facts'],list) and all(f in state['facts'] for f in x['known_facts']),'Fato inválido')
        why=[]
        if x['goal'] not in profile.get('goals',[]):why.append('goal')
        if x['location']!=profile.get('location'):why.append('location')
        if any(stock.get(k,0)<n for k,n in x['requires'].items()):why.append('resources')
        if any(f not in knowledge for f in x['known_facts']):why.append('knowledge')
        if why:blocked.append({'id':i,'reasons':why})
        else:viable.append({'id':i,'action':x['action'],'goal':x['goal'],'priority':x['urgency']-x['risk'],'earliest_finish':state['time']+x['duration'],'classification':'PROPOSTA'})
    return {'actor':actor,'strategies':sorted(viable,key=lambda x:(-x['priority'],x['id'])),'blocked':blocked,'outcome':None,'classification':'PROPOSTA'}
