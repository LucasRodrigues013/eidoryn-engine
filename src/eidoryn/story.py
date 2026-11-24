"""Thread states, choice format, and advisory literary review."""
from copy import deepcopy
import re
from .core import require,ident,nonempty,exact_keys
TRANSITIONS={'planned':{'latent','abandoned'},'latent':{'active','abandoned'},'active':{'resolved','abandoned','latent'},'resolved':set(),'abandoned':set()}

def thread(s,p,ev):
    exact_keys(p,('id','status','description','participants','dependencies','visibility'))
    i=ident(p['id']); require(p['status'] in TRANSITIONS and p['visibility'] in ('player','director'),'Trama inválida')
    nonempty(p['description']);require(isinstance(p['participants'],list) and all(x in s['actors']|s['institutions'] for x in p['participants']),'Participantes inválidos')
    require(isinstance(p['dependencies'],list) and all(x in s['threads'] for x in p['dependencies']) and i not in p['dependencies'],'Dependência ausente ou circular direta')
    old=s['threads'].get(i)
    if old:
        require(p['status'] in TRANSITIONS[old['status']],'Arco resolvido/abandonado não reabre; crie novo fio com causa')
        require(old['visibility']==p['visibility'] and old['description']==p['description'] and old['dependencies']==p['dependencies'],'Mudança de identidade de fio')
    else: require(p['status'] in ('planned','latent','active'),'Fio novo não começa concluído')
    if p['status']=='resolved': require(all(s['threads'][x]['status']=='resolved' for x in p['dependencies']),'Dependências não resolvidas')
    s['threads'][i]={**deepcopy(p),'source':ev['id'],'at':ev['at']}

def validate_options(options):
    require(isinstance(options,list) and len(options) in (0,3,4),'Padrão: zero ou quatro alternativas; três só para replay legado')
    for o in options:
        exact_keys(o,('id','intent','consequence'),('gain','risk'));  ident(o['id']);nonempty(o['intent']);nonempty(o['consequence'])
    require(len({o['id'] for o in options})==len(options) and all(o['id'] not in ('free','continue') for o in options),'Opção duplicada/reservada')
    require(len({o['intent'].strip().casefold() for o in options})==len(options) and len({o['consequence'].strip().casefold() for o in options})==len(options),'Alternativas indistintas')

def validate_new_options(options):
    """Four substantive routes, no preferred route, plus separate free action."""
    validate_options(options)
    require(len(options) in (0,4),'Nova bifurcação exige quatro alternativas')
    for o in options:
        exact_keys(o,('id','intent','consequence','gain','risk'))
        nonempty(o['gain']);nonempty(o['risk'])
    for field in ('gain','risk'):
        require(len({o[field].strip().casefold() for o in options})==len(options),'Benefícios ou riscos indistintos')
    return {'structural':'OK','semantic_balance':'REVISÃO EDITORIAL NECESSÁRIA','ranking':None}

def choose(draft,choice):
    exact_keys(choice,('id','source','literal','option','approve'),('free_text',))
    ident(choice['id']);nonempty(choice['source']);nonempty(choice['literal']);require(choice['approve'] is True,'Aprovação explícita exigida')
    opt=choice['option']; opts={o['id']:o for o in draft['options']}
    if opt=='free': return nonempty(choice.get('free_text'))
    if opt=='continue': require(not opts,'Escolha ausente numa bifurcação');return choice['literal']
    require(opt in opts,'Escolha inexistente');require(not choice.get('free_text'),'Use ação livre para instrução própria');return opts[opt]['intent']

def literary_review(prose):
    nonempty(prose); lines=[l.strip() for l in prose.splitlines() if l.strip()]; words=re.findall(r'\w+',prose)
    flags=[]
    if re.search(r'(?i)\b(?:hash SHA|checkpoint|rollback|schema JSON|estado canônico|gate técnico)\b',prose):flags.append('Possível exposição de bastidores')
    if len(lines)>=8 and sum(len(l.split())<=5 for l in lines)/len(lines)>.7:flags.append('Cadência fragmentada; revisar')
    if re.search(r'(?is)\b(?:CREATION|METEOR|TIME STOP|DRAGON LORD|INFINITE TREASURY)\b.{0,90}\b(?:acabou a mana|entrou em cooldown|ficou sem mana|teste de dignidade|só funciona se.{0,30}amizade|estoque esgotou|tempo limite secreto)\b',prose):flags.append('Possível nerf na prosa; leitura obrigatória')
    return {'words':len(words),'flags':flags,'grade':None,'human_review_required':True}


def voice_probe(lines, cues):
    """Blinded, lexical diagnostic only; unknown/ambiguous lines are not forced into a voice."""
    require(isinstance(lines,list) and isinstance(cues,dict) and bool(cues),'Amostra de voz inválida')
    for actor,terms in cues.items():
        ident(actor);require(isinstance(terms,list) and bool(terms),'Marcadores de voz ausentes')
        for term in terms:nonempty(term)
    predictions=[]
    for line in lines:
        nonempty(line);tokens=set(re.findall(r'\w+',line.casefold()))
        scores={a:sum(t.casefold() in tokens for t in set(terms)) for a,terms in cues.items()}
        top=max(scores.values());winners=[a for a,n in scores.items() if n==top and n>0]
        predictions.append(winners[0] if len(winners)==1 else None)
    return {'predictions':predictions,'advisory_only':True,'human_review_required':True}
