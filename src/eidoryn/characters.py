"""Profiles, individual knowledge and directed relationships; no affinity points."""
from copy import deepcopy
from .core import require,ident,nonempty,exact_keys
KINDS={'truth','observation','rumor','suspicion','belief','lie','secret','outdated','incorrect'}
PROFILE_FIELDS=set('name aliases age origin species appearance personality temperament values beliefs goals ambitions fears vulnerabilities desires contradictions history mannerisms vocabulary voice competencies abilities secrets inventory resources loyalties conflicts agenda location physical emotional importance'.split())

def profile(value):
    require(isinstance(value,dict) and set(value)<=PROFILE_FIELDS,'Campo de personagem inválido')
    nonempty(value.get('name')); out=deepcopy(value)
    for field in ('personality','temperament','voice','physical','emotional'):
        if field in out: nonempty(out[field])
    if 'age' in out: require(type(out['age']) is int and out['age']>=0,'Idade inválida')
    return out

def fact(s,p,ev):
    exact_keys(p,('id','text','classification','audience'))
    i=ident(p['id']); require(i not in s['facts'],'Fato imutável; usar novo fato de correção')
    require(p['classification'] in KINDS,'Classificação inválida'); nonempty(p['text'])
    audience=p['audience']; require(isinstance(audience,list) and len(set(audience))==len(audience),'Audiência inválida')
    require(all(a in s['actors'] or a=='director' for a in audience),'Audiência desconhecida')
    require('director' not in audience or len(audience)==1,'Segredo de direção não compartilha audiência')
    require(ev['actor']!='player' or 'director' not in audience,'Jogador não origina segredo de direção')
    s['facts'][i]={**deepcopy(p),'at':ev['at'],'source':ev['id']}

def learn(s,p,ev):
    exact_keys(p,('knower','fact','channel','classification','confidence'),('from_actor','delivery'))
    who=p['knower']; f=s['facts'].get(p['fact']); require(who in s['actors'] and f is not None,'Conhecimento sem referência')
    require(p['classification'] in KINDS-{'truth','secret'} and p['confidence'] in ('low','medium','high'),'Epistemologia inválida')
    if p['channel']=='witness':
        require(who in f['audience'],'Testemunha não autorizada')
        require(f['classification'] in ('truth','observation') or p['classification']!='observation','Alegação não é observação do fato alegado')
    elif p['channel']=='report':
        sender=p.get('from_actor'); require(sender in s['actors'] and sender!=who and p['fact'] in s['knowledge'].get(sender,{}),'Canal sem transmissor que saiba')
        require(p['classification'] not in ('observation',),'Relato não equivale a observação')
        origin=s['actors'][sender].get('location');dest=s['actors'][who].get('location')
        if origin!=dest:
            from .chronos import route_minutes
            from .core import integer
            delivery=p.get('delivery');exact_keys(delivery,('route','means','depart'))
            route=s['routes'].get(delivery['route']);require(route and set(route['ends'])=={origin,dest},'Relato sem rota comprovada')
            depart=integer(delivery['depart']);require(depart>=s['knowledge'][sender][p['fact']]['at'] and ev['at']-depart>=route_minutes(route,delivery['means']),'Notícia antes de tempo viável')
    else: require(False,'Canal não comprovado')
    require(f['audience']!=['director'],'Vazamento de direção')
    require(ev['at']>=f['at'],'Conhecimento anterior ao fato')
    s['knowledge'].setdefault(who,{})[p['fact']]={**deepcopy(p),'text':f['text'],'at':ev['at'],'source':ev['id']}

def relation(s,p,ev):
    exact_keys(p,('from','to','change','reason'))
    a,b=p['from'],p['to'];require(a!=b and a in s['actors'] and b in s['actors'],'Relação inválida')
    nonempty(p['change']); nonempty(p['reason']); s['relations'].setdefault(a,{}).setdefault(b,[]).append({**deepcopy(p),'at':ev['at'],'source':ev['id']})
