"""Five original authorities. Explicit demonstrations, not damage balancing."""
from copy import deepcopy
from .core import require,exact_keys,nonempty,ident
SKILLS={'METEOR','TIME STOP','DRAGON LORD','CREATION','INFINITE TREASURY'}
FORBIDDEN={'mana','cooldown','fatigue','arbitrary_immunity','rank_cap','hidden_cost','suppression'}

def demonstrate(s,p,ev):
    exact_keys(p,('skill','capability','effect','outcome'),('restriction','interaction_rule'))
    skill=p['skill'];require(skill in SKILLS and skill==s['protagonist'].get('skill'),'Autoridade não escolhida')
    require(p['outcome']=='success','Autoridade legítima não pode ser anulada; não use power_use para tentativa ambígua')
    require(not p.get('restriction'),'Restrição nova exige política versionada, não evento')
    nonempty(p['capability']);nonempty(p['effect'])
    rules=s['powers'].setdefault(skill,{'demonstrations':[],'interaction_rule':None})
    if 'interaction_rule' in p:
        nonempty(p['interaction_rule']); require(rules['interaction_rule'] in (None,p['interaction_rule']),'Regra demonstrada não pode mudar')
        rules['interaction_rule']=p['interaction_rule']
    if skill=='TIME STOP': require(rules['interaction_rule'] is not None,'Primeira interação temporal deve ser definida')
    rules['demonstrations'].append({**deepcopy(p),'source':ev['id'],'at':ev['at']})
