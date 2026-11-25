"""Selective storylet director. Recommendations, never narrative facts or player actions."""
from .core import require,nonempty,ident,integer,exact_keys
from .context import actor_view
from .world import propose
from copy import deepcopy
import re

def prepare(state, **kwargs):
    require(state['mode']=='synthetic','Campanha oficial bloqueada')
    return _prepare(state,**kwargs)

def prepare_campaign_projection(state, **kwargs):
    require(state['mode']=='campaign_projection' and not kwargs.get('opponent_plans'),'Projeção oficial somente leitura')
    return _prepare(state,**kwargs)

def _prepare(state, *, intent, location, storylets, recent=(), limit=4, opponent_plans=None):
    nonempty(intent);require(location in state['locations'],'Local inexistente');require(type(limit) is int and 1<=limit<=12,'Limite inválido')
    require(state['actors'].get('player',{}).get('location')==location,'Local diverge do protagonista')
    require(isinstance(recent,(list,tuple)) and all(isinstance(x,str) for x in recent),'Histórico de gêneros inválido')
    candidates=[];seen=set();intent_tokens=set(re.findall(r'\w+',intent.casefold()))
    for card in storylets:
        exact_keys(card,('id','kind','location','actors','known_facts','threads','pitch','consequences','priority'),('intent_tags',))
        i=ident(card['id']);require(i not in seen,'Storylet duplicada');seen.add(i)
        nonempty(card['pitch']);nonempty(card['kind']);integer(card['priority']);require(isinstance(card['consequences'],list) and all(isinstance(x,str) and x.strip() for x in card['consequences']),'Consequências inválidas')
        require(card['location'] in state['locations'],'Local de storylet inválido')
        for key,registry in [('actors',state['actors']),('known_facts',state['facts']),('threads',state['threads'])]:
            require(isinstance(card[key],list) and all(x in registry for x in card[key]),'Referência de storylet inválida')
        if card['location']!=location:continue
        if any(state['actors'][a].get('location')!=location for a in card['actors']):continue
        if any(f not in state['knowledge'].get('player',{}) for f in card['known_facts']):continue
        if any(state['threads'][t]['status']!='active' for t in card['threads']):continue
        # Variety is advisory; do not force a crisis or disallow rest.
        tags=card.get('intent_tags',[]);require(isinstance(tags,list) and all(isinstance(x,str) and x.strip() for x in tags),'Marcadores de intenção inválidos')
        score=card['priority']+3*sum(bool(set(re.findall(r'\w+',tag.casefold())) & intent_tokens) for tag in tags)-2*sum(k==card['kind'] for k in recent[-4:])
        candidates.append((score,i,deepcopy(card)))
    selected=[dict(c,classification='PROPOSTA') for _,_,c in sorted(candidates,key=lambda x:(-x[0],x[1]))[:limit]]
    people={a:actor_view(state,a) for a in sorted({a for c in selected for a in c['actors']}) if a!='player'}
    from .conflict import actor_strategies
    opponents=opponent_plans or {};require(isinstance(opponents,dict) and len(opponents)<=limit,'Planos de NPC fora do limite')
    npc_plans={a:actor_strategies(state,a,plans) for a,plans in sorted(opponents.items())}
    return {'npc_plans':npc_plans,'classification':'PROPOSTA','audience':'director','player_intent':intent,'location':location,'perspective':'terceira pessoa próxima','storylets':selected,'npc_context':people,'world_due':propose(state,state['time'])[:limit],'policies':{'four_choices_when_material':True,'balanced_gain_risk':True,'free_action':True,'no_forced_plot':True,'no_automatic_canon':True,'quiet_scenes_allowed':True},'official_campaign_locked':True}
