"""Pure event reducer: all canonical changes have typed, replayable effects."""
from copy import deepcopy
from .core import PROJECT,VERSION,require,integer,ident,exact_keys,nonempty,digest
from . import characters,world,story,arcane
from .chronos import encode

KINDS={'start','character','character_change','fact','learn','relation','move','inventory','power_use','schedule','world_effect','thread','clock','conflict','feedback','discover','institution_change','observer'}

def initial(seed):
    exact_keys(seed,('project','mode','time','locations','routes','actors','institutions'))
    require(seed['project']==PROJECT and seed['mode']=='synthetic','Produção bloqueada: somente fixture EIDORYN sintética')
    integer(seed['time']); require(isinstance(seed['locations'],dict) and isinstance(seed['routes'],dict) and isinstance(seed['actors'],dict) and isinstance(seed['institutions'],dict),'Seed inválida')
    require('player' not in seed['actors'] and not set(seed['actors'])&set(seed['institutions']),'IDs reservados ou colidindo')
    for group in ('locations','routes','actors','institutions'):
        for k in seed[group]:ident(k)
    for k,a in seed['actors'].items():
        characters.profile(a);require(a.get('location') in seed['locations'],'Local de NPC inválido')
    for r in seed['routes'].values():
        exact_keys(r,('ends','km','speeds','source'));require(len(r['ends'])==2 and len(set(r['ends']))==2 and all(x in seed['locations'] for x in r['ends']),'Extremos inválidos');nonempty(r['source'])
        from .chronos import route_minutes
        require(isinstance(r['speeds'],dict) and bool(r['speeds']),'Sem meios de viagem')
        for means in r['speeds']:route_minutes(r,means)
    s=deepcopy(seed);s.update({'status':'PRE_GAME','protagonist':{},'inventory':{},'relations':{},'knowledge':{},'facts':{},'powers':{},'threads':{},'agenda':{},'world_history':[],'conflicts':{},'feedback':{},'discovered':{},'observer':{},'events_seen':[],'available_at':{}})
    return s

def _start(s,p,ev):
    exact_keys(p,('name','skill','location'),('profile',))
    require(s['status']=='PRE_GAME' and ev['actor']=='player','Início já ocorreu ou não autorizado')
    require(p['skill'] in arcane.SKILLS and p['location'] in s['locations'],'Poder/local inválido')
    nonempty(p['name']); f=deepcopy(p.get('profile',{}));require(isinstance(f,dict) and not {'name','location'}&set(f),'Identidade conflitante')
    f.update(name=p['name'],location=p['location']);s['actors']['player']=characters.profile(f);s['protagonist']={'name':p['name'],'skill':p['skill']};s['status']='ACTIVE';s['discovered']['player']=[p['location']]

def _character(s,p,ev):
    exact_keys(p,('id','profile'));i=ident(p['id']);require(i not in s['actors']|s['institutions'] and i!='player','ID ocupado/reservado');f=characters.profile(p['profile']);require(f.get('location') in s['locations'],'Local inválido');s['actors'][i]=f

def _change(s,p,ev):
    exact_keys(p,('id','field','value','reason'));i=p['id'];require(i in s['actors'],'Ator desconhecido');field=p['field'];require(field in characters.PROFILE_FIELDS-{'name','age','species','location','origin','inventory','secrets'},'Campo protegido ou inválido');nonempty(p['reason']);
    require(i!='player' or ev['actor']=='player','NPC não decide personalidade do jogador');require(i=='player' or ev['actor']==i,'Mudança pessoal exige ator correspondente');candidate=deepcopy(s['actors'][i]);candidate[field]=deepcopy(p['value']);s['actors'][i]=characters.profile(candidate)

def _conflict(s,p,ev):
    exact_keys(p,('id','participants','objective','environment','strategy','outcome','consequences'))
    i=ident(p['id']);require(i not in s['conflicts'],'Conflito já registrado');require(len(set(p['participants']))>=2 and all(x in s['actors']|s['institutions'] for x in p['participants']),'Participantes inválidos')
    for k in ('objective','environment','strategy','outcome','consequences'):nonempty(p[k])
    s['conflicts'][i]={**deepcopy(p),'source':ev['id'],'at':ev['at']}

def _feedback(s,p,ev):
    exact_keys(p,('id','category','text','scope','status'));i=ident(p['id']);require(i not in s['feedback'],'Feedback imutável; nova revisão exige novo registro');require(p['category'] in ('praise','critique','preference','correction','mandatory','technical','narrative','experiment','direction','decision'),'Categoria inválida');require(p['status'] in ('PROPOSTA','APROVADO','REJEITADO','SUPERADO'),'Status inválido');nonempty(p['text']);nonempty(p['scope']);require(ev['actor']=='player','Feedback requer origem autoral');s['feedback'][i]={**deepcopy(p),'source':ev['id'],'at':ev['at']}

def _discover(s,p,ev):
    exact_keys(p,('knower','location'));require(p['knower'] in s['actors'] and p['location'] in s['locations'],'Descoberta inválida');require(p['knower']==ev['actor'],'Descoberta por ator incorreto');require(s['actors'][p['knower']].get('location')==p['location'],'Sem presença; usar conhecimento relatado');d=s['discovered'].setdefault(p['knower'],[]);require(p['location'] not in d,'Local já descoberto');d.append(p['location'])

def _institution(s,p,ev):
    exact_keys(p,('id','field','value','cause'));i=p['id'];require(i in s['institutions'] and ev['actor']==i,'Instituição inválida');require(p['field'] in world.DOMAINS|{'population','government','currency','production','agriculture','resources','language','guilds','relations'},'Campo inválido');nonempty(p['cause']);s['institutions'][i][p['field']]=deepcopy(p['value'])

def _observer(s,p,ev):
    exact_keys(p,('id','status','description'))
    i=ident(p['id']);old=s['observer'].get(i);nonempty(p['description']);status=p['status'];allowed={None:{'proposed'},'proposed':{'offered'},'offered':{'accepted','declined','deferred'},'deferred':{'offered','accepted','declined'},'accepted':{'resolved'},'declined':set(),'resolved':set()}
    require(status in allowed[old['status'] if old else None],'Transição de convite inválida');require(status not in ('accepted','declined','deferred') or ev['actor']=='player','Convite exige decisão do jogador');require(status not in ('proposed','offered') or ev['actor']=='director','Oferta exige direção');s['observer'][i]={**deepcopy(p),'source':ev['id'],'at':ev['at']}

def apply(state,events,prose,intent,director_prose=""):
    s=deepcopy(state);scene_start=s['time'];require(isinstance(events,list),'Eventos precisam ser lista');seen=set(s['events_seen'])
    for ev in events:
        exact_keys(ev,('id','kind','actor','at','data','span'),('intent_ref','channel'));i=ident(ev['id']);require(i not in seen,'Evento duplicado');kind=ev['kind'];require(kind in KINDS,'Tipo inválido');actor=ev['actor'];require(actor in s['actors']|s['institutions'] or actor=='director' or (kind=='start' and actor=='player'),'Ator desconhecido');at=integer(ev['at']);require(at>=s['time'],'Relógio retrocedeu');channel=ev.get('channel','player');require(channel in ('player','director'),'Canal de evidência inválido');source_text=director_prose if channel=='director' else prose;span=ev['span'];require(isinstance(span,list) and len(span)==2 and all(type(n) is int for n in span) and 0<=span[0]<span[1]<=len(source_text) and source_text[span[0]:span[1]].strip(),'Evento sem evidência literal');p=ev['data'];require(isinstance(p,dict),'Payload inválido')
        if actor=='player' or kind in ('start','power_use') or (kind=='move' and p.get('entity')=='player') or (kind=='inventory' and p.get('owner')=='player' and p.get('delta',0)<0) or (kind=='relation' and p.get('from')=='player'):
            require(actor=='player' and intent and ev.get('intent_ref')==intent['id'],'Ação autoral sem intenção real registrada')
        if kind=='fact' and p.get('audience')==['director']:require(channel=='director','Segredo exige fonte reservada')
        if kind=='thread' and p.get('visibility')=='director':require(channel=='director','Trama reservada exige fonte reservada')
        if kind in ('schedule','world_effect') and actor!='player':require(channel=='director','Agenda independente exige fonte reservada')
        if kind in ('start','power_use','feedback'):require(actor=='player','Autoridade exclusiva do jogador')
        if kind=='move':
            require(actor==p.get('entity'),'Deslocamento atribuído a outro ator');require(p['depart']>=max(scene_start,s['available_at'].get(actor,scene_start)),'Ator em dois deslocamentos ou antes da cena');
            # World.move validates end/route; simultaneous actions may occur while travel is ongoing.
            before=s['time'];s['time']=scene_start;world.move(s,p,ev);s['time']=before;s['available_at'][actor]=at
        elif kind=='clock':exact_keys(p,());require(actor=='director','Relógio controlado pela cena')
        elif kind=='start':_start(s,p,ev)
        elif kind=='character':_character(s,p,ev)
        elif kind=='character_change':_change(s,p,ev)
        elif kind=='fact':characters.fact(s,p,ev)
        elif kind=='learn':require(actor==p.get('knower'),'Conhecimento atribuído a terceiro');characters.learn(s,p,ev)
        elif kind=='relation':require(actor==p.get('from'),'Relação atribuída a terceiro');characters.relation(s,p,ev)
        elif kind=='inventory':require(actor==p.get('owner') or (actor=='director' and p.get('delta',0)>=0),'Inventário atribuído a terceiro');world.stock(s,p,ev)
        elif kind=='power_use':arcane.demonstrate(s,p,ev)
        elif kind=='schedule':require(actor==p.get('actor'),'Agenda atribuída a terceiro');world.schedule(s,p,ev)
        elif kind=='world_effect':world.world_effect(s,p,ev)
        elif kind=='thread':story.thread(s,p,ev)
        elif kind=='conflict':_conflict(s,p,ev)
        elif kind=='feedback':_feedback(s,p,ev)
        elif kind=='discover':_discover(s,p,ev)
        elif kind=='institution_change':_institution(s,p,ev)
        elif kind=='observer':_observer(s,p,ev)
        s['time']=at;seen.add(i);s['events_seen'].append(i)
    return s
