"""World/civilization/atlas: inspectable proposals based on scheduled causal work."""
from copy import deepcopy
from .core import require,integer,ident,nonempty,exact_keys
from .chronos import route_minutes
DOMAINS={'politics','diplomacy','war','trade','economy','technology','migration','culture','religion','ecology','expedition','history','infrastructure','education','arcana'}

def move(s,p,ev):
    exact_keys(p,('entity','to','route','means','depart','arrive'),('power_evidence',))
    actor=s['actors'].get(p['entity']); route=s['routes'].get(p['route']);require(actor is not None and route is not None,'Ator/rota inexistente')
    require(actor.get('location') in route['ends'] and p['to'] in route['ends'] and p['to']!=actor.get('location'),'Rota não conecta origem e destino')
    require(p['to'] in s['locations'],'Destino ausente')
    depart=integer(p['depart']);arrive=integer(p['arrive']);require(depart>=s['time'] and arrive==ev['at'] and arrive>=depart,'Cronologia de viagem inválida')
    if p['means']=='exceptional':
        # Proven power effect explicitly records transport capability, not CREATION by default.
        demo=next((d for v in s['powers'].values() for d in v['demonstrations'] if d['source']==p.get('power_evidence') and d['capability']=='transport'),None)
        require(p['entity']=='player' and demo is not None,'Transporte excepcional sem feito anterior')
    else: require(arrive-depart>=route_minutes(route,p['means']),'Viagem rápida demais')
    actor['location']=p['to']

def stock(s,p,ev):
    exact_keys(p,('owner','item','delta')); owner=p['owner']; require(owner in s['actors'] or owner in s['institutions'],'Dono inválido')
    item=ident(p['item']); require(type(p['delta']) is int,'Delta inválido'); inv=s['inventory'].setdefault(owner,{})
    v=inv.get(item,0)+p['delta'];require(v>=0,'Inventário negativo');inv[item]=v

def schedule(s,p,ev):
    exact_keys(p,('id','actor','at','domain','cause','effect'),('stock_delta',))
    i=ident(p['id']);require(i not in s['agenda'] and p['actor'] in s['actors']|s['institutions'] and p['actor']!='player','Agenda inválida')
    require(integer(p['at'])>=ev['at'] and p['domain'] in DOMAINS,'Agenda fora de domínio/tempo');nonempty(p['cause']);nonempty(p['effect'])
    if 'stock_delta' in p:
        sd=p['stock_delta'];exact_keys(sd,('owner','item','delta'));require(sd['owner']==p['actor'] and type(sd['delta']) is int,'Delta de agenda inválido');ident(sd['item'])
    s['agenda'][i]={**deepcopy(p),'status':'pending','source':ev['id']}

def world_effect(s,p,ev):
    exact_keys(p,('agenda_id',)); a=s['agenda'].get(p['agenda_id']);require(a is not None and a['status']=='pending' and a['at']<=ev['at'] and a['actor']==ev['actor'],'Agenda não vence ou já realizada')
    if 'stock_delta' in a:stock(s,a['stock_delta'],ev)
    a['status']='done';a['completed_source']=ev['id'];s['world_history'].append({'agenda':p['agenda_id'],'at':ev['at'],'domain':a['domain'],'source':ev['id'],'effect':a['effect'],'actor':a['actor']})

def propose(s,target):
    require(type(target) is int and target>=s['time'],'Não retroceder relógio')
    return [{'classification':'PROPOSTA','kind':'world_effect','actor':a['actor'],'at':max(s['time'],a['at']),'scheduled_at':a['at'],'overdue':a['at']<s['time'],'data':{'agenda_id':i},'cause':a['cause'],'effect':a['effect']} for i,a in sorted(s['agenda'].items(),key=lambda x:(x[1]['at'],x[0])) if a['status']=='pending' and a['at']<=target]

def utility_actions(profile,candidates):
    """Pure ranking of declared NPC alternatives; scores are local priorities, not personality stats."""
    goals=set(profile.get('goals',[])); feasible=[]
    for c in candidates:
        if c.get('feasible') and c.get('goal') in goals:
            require(type(c.get('urgency')) is int,'Urgência inválida');feasible.append(c)
    return sorted(feasible,key=lambda c:(-c['urgency'],c['id']))
