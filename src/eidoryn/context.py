"""Audience-safe projections; private director packets are explicitly separate."""
from copy import deepcopy
from .chronos import decode

PUBLIC_PLACE=('name','appearance','description_public','terrain','climate_public')
def actor_view(s,actor):
    p=s['actors'].get(actor,{})
    return {'actor':actor,'profile':{k:deepcopy(v) for k,v in p.items() if k!='secrets'},'knowledge':deepcopy(s['knowledge'].get(actor,{})),'inventory':deepcopy(s['inventory'].get(actor,{})),'relationships':deepcopy(s['relations'].get(actor,{})),'discovered':deepcopy(s['discovered'].get(actor,[]))}

def player_view(s):
    v=actor_view(s,'player');known=v['discovered'];loc=v['profile'].get('location')
    visible={k for k,t in s['threads'].items() if t['visibility']=='player' and t['status'] not in ('planned','latent')}
    actors=set(v['relationships'])|{'player'}
    threads={k:{**deepcopy(t),'dependencies':[x for x in t['dependencies'] if x in visible],'participants':[x for x in t['participants'] if x in actors]} for k,t in s['threads'].items() if k in visible}
    v.update({'status':s['status'],'protagonist':deepcopy(s['protagonist']),'clock':decode(s['time']),'location':loc,'atlas':{k:{f:deepcopy(s['locations'][k][f]) for f in PUBLIC_PLACE if f in s['locations'][k]} for k in known if k in s['locations']},'local_candidates_not_confirmed_present':[],'threads':threads,'powers':deepcopy(s['powers']),'observer':{k:deepcopy(t) for k,t in s['observer'].items() if t['status']!='proposed'}})
    return v
