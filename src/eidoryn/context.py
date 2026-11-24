"""Selective projections. Director data is never included in player-facing context."""
from copy import deepcopy
from .chronos import decode

def actor_view(s,actor):
    p=s['actors'].get(actor,{})
    return {'actor':actor,'profile':{k:deepcopy(v) for k,v in p.items() if k!='secrets'},'knowledge':deepcopy(s['knowledge'].get(actor,{})),'inventory':deepcopy(s['inventory'].get(actor,{})),'relationships':deepcopy(s['relations'].get(actor,{})),'discovered':deepcopy(s['discovered'].get(actor,[]))}

def player_view(s):
    v=actor_view(s,'player');known=v['discovered']; loc=v['profile'].get('location');
    v.update({'status':s['status'],'protagonist':deepcopy(s['protagonist']),'clock':decode(s['time']),'location':loc,'atlas':{k:deepcopy(s['locations'][k]) for k in known if k in s['locations']},'local_candidates_not_confirmed_present':[{k:deepcopy(a[k]) for k in ('name','appearance','species') if k in a}|{'id':i} for i,a in s['actors'].items() if i in v['relationships'] and a.get('location')==loc and loc is not None],'threads':{k:deepcopy(t) for k,t in s['threads'].items() if t['visibility']=='player' and t['status'] not in ('planned','latent')},'powers':deepcopy(s['powers']),'observer':{k:deepcopy(t) for k,t in s['observer'].items() if t['status']!='proposed'}})
    return v
