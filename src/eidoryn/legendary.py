"""Legendary Fantasy Experience: additive editorial layer, no alternate canon."""
from copy import deepcopy
from pathlib import Path
from .core import require,nonempty,digest,ident,exact_keys
from . import guardian as q
VERSION='1.7.0'
ENGINE='5.0.0rc3+recovery-v1+github-store.4+editorial.1.7.0'
POLICY='campaign/editorial/DIRETRIZ_NARRATIVA_1_7.json'
PLAN='campaign/editorial/LEGENDARY_EXPERIENCE_1_7.json'
OPS='docs/operations/LEGENDARY_EXPERIENCE_1_7.md'
MODULE='src/eidoryn/legendary.py'
SCHEMA='schemas/legendary-round.example.json'
MODULES=('creation_innovation','epic_combat','legendary_presence','dungeon_discovery','wonder_fantasy','narrative_payoff','legend_reputation','companion_development')
FIELDS=set('age_years adult species origin height build hair eyes skin face distinctive_marks attire bearing voice personality goals skills boundaries'.split())
ROMANCE_STAGES={'interest','courtship','partnership','intimacy','separation'}
KINDS={'profile','company','romance','invention','expedition','epic_event','presence','wonder','setup','payoff','reputation','daily_life'}

def state(old):
    return deepcopy(old.get('runtime_state',{}).get('legendary',{'schema':'eidoryn/legendary-state/1.0','profiles':{},'company':{},'romance':{},'inventions':{},'expeditions':{},'setups':{},'reputation':[],'moments':[],'history':[],'through_chapter':old['chapter']['id']}))

def packet(root,h,p):
    from . import github_store as g
    plan=g.json_ref(root,h['sources']['legendary_plan'])
    require(plan['version']==VERSION and set(plan['modules'])==set(MODULES),'Plano lendário divergente')
    st=state(p['current_story']);require(st['through_chapter']==p['chapter'],'Estado lendário fora de sequência')
    people=p['director']['unified_memory']['people']
    candidates=[]
    for x in p['director']['architecture']['companions']:
        candidates.append({**deepcopy(x),'classification':'OPPORTUNITY_NOT_COMPANION','adult_age':'UNESTABLISHED_UNLESS_SOURCE_CONFIRMS','romance':'NOT_ASSUMED'})
    return {'policy':plan,'state':st,'candidates':candidates,'people_with_provenance':people,'party_current':[x for x in st['company'].values() if x['status']=='joined'],'required_reviews':list(MODULES),'classification':'DIRECTOR_ONLY_NOT_PLAYER_KNOWLEDGE'}

def plans(p,items):
    require(isinstance(items,list),'Planos de expedição inválidos')
    known={n['id'] for n in p['director']['architecture']['nodes']}
    prev=p['legendary']['state']['expeditions'];seen=set()
    for x in items:
        exact_keys(x,('id','node','name','origin','access','geography','actors','contents','custody','risks','approaches','consequence'))
        i=ident(x['id']);require(i not in seen and i not in prev,'Expedição duplicada ou já preparada');seen.add(i)
        require(x['node'] in known,'Nó de expedição desconhecido')
        for k in ('name','origin','access','geography','custody','consequence'):nonempty(x[k])
        for k in ('actors','contents','risks','approaches'):
            require(isinstance(x[k],list) and len(x[k])>=(2 if k=='approaches' else 1) and all(isinstance(v,str) and v.strip() for v in x[k]),'Plano incompleto: '+k)
        require(len(set(x['approaches']))==len(x['approaches']),'Abordagens duplicadas')
    return deepcopy(items)

def verify_manifest(root,m,h):
    from . import github_store as g
    require(m.get('legendary_module')=='eidoryn.legendary' and m.get('legendary_reviews')==list(MODULES),'Módulo lendário não ativo')
    for k,p in [('legendary_code',MODULE),('legendary_plan',PLAN),('legendary_operations',OPS),('legendary_schema',SCHEMA)]:
        require(h['sources'].get(k,{}).get('path')==p,'Fonte lendária divergente');g.read_ref(root,h['sources'][k])

def active_names(old,s,p):
    names={q.norm(x['name']):x['name'] for x in s['characters']}
    for x in p['director']['unified_memory']['people']:
        if x['active_contact_record']:names.setdefault(q.norm(x['name']),x['name'])
    return names

def validate(root,h,old,s,submission,runtime_state,prep):
    from . import github_store as g,runtime as rt
    p=g.packet(root);st=state(old);prose=submission['prose'];ch=submission['chapter'];choice=submission['choice'];audit=submission['audit'];extra=audit.get('legendary')
    require(isinstance(extra,dict),'Auditoria Legendary Fantasy ausente');exact_keys(extra,('reviews','records'))
    reviews=extra['reviews'];require(isinstance(reviews,dict) and set(reviews)==set(MODULES),'Oito revisões lendárias obrigatórias')
    for k,v in reviews.items():
        exact_keys(v,('status','reason'),('evidence',))
        require(v['status'] in ('applied','held') and len(set(nonempty(v['reason']).split()))>=6,'Revisão lendária superficial: '+k)
        if v['status']=='applied':q.evidence(prose,v.get('evidence'))
        else:require('evidence' not in v,'Revisão held não declara realização')
    records=extra['records'];require(isinstance(records,list),'Registros lendários ausentes')
    rt.unique_records(runtime_state,'legendary',records)
    names=active_names(old,s,p);new_names={q.norm(x['name']) for x in s['characters']}-{q.norm(x['name']) for x in old['characters']}
    # Restoring already confirmed contacts to an incremental snapshot is not a new introduction.
    previously_known={q.norm(x['name']) for x in p['director']['unified_memory']['people'] if x['active_contact_record']}
    new_names-=previously_known
    previous_ids={x['id'] for x in st['history']};plans_by_id={x['id']:x for x in prep['brief']['legendary']['expedition_plans']}
    typed_actions={x['id']:x for x in audit['runtime']['domain_actions']}
    big=audit['guardian']['big_events'];linked=set();profiled=set()
    def evidence(x):return q.evidence(prose,x.get('evidence'))
    def person(x):
        n=q.norm(x.get('person'));require(n in names and n!=q.norm(p['protagonist_base']['name']),'Pessoa não encontrada ou sem contato ativo');return n
    def authorized(x):require(x.get('authorization')==choice['literal'],'Decisão material sem autorização literal')
    for x in records:
        kind=x.get('kind');require(kind in KINDS,'Registro lendário desconhecido');quote=evidence(x);nonempty(x.get('basis'));i=x['id']
        if kind=='profile':
            n=person(x);require(n not in profiled,'Perfil duplicado no capítulo');profiled.add(n)
            fields=x.get('fields');require(isinstance(fields,dict) and fields and set(fields)<=FIELDS,'Ficha visual inválida')
            prior=st['profiles'].get(n,{}).get('fields',{});merged={**deepcopy(prior),**deepcopy(fields)}
            for k,v in fields.items():
                if k=='age_years':require(v is None or (type(v) is int and v>=0),'Idade inválida')
                elif k=='adult':require(v is None or type(v) is bool,'Adultez inválida')
                elif k in ('goals','skills','boundaries'):require(isinstance(v,list) and all(isinstance(a,str) and a.strip() for a in v),'Dados pessoais inválidos')
                else:require(v is None or isinstance(v,str) and v.strip(),'Traço visual inválido')
                if k in ('age_years','adult','species','origin') and prior.get(k) is not None and prior[k]!=v:
                    require(x.get('correction') is True,'Identidade de perfil protegida');authorized(x)
            age=merged.get('age_years');adult=merged.get('adult')
            require(age is None or adult is None or adult==(age>=18),'Idade e adultez inconsistentes')
            # Compare exact known ages in active snapshot or recovered source where available.
            ages=[a.get('age') for a in s['characters'] if q.norm(a['name'])==n and type(a.get('age')) is int]
            for row in p['director']['unified_memory']['people']:
                if q.norm(row['name'])==n:
                    ages.extend(r['data']['age'] for r in row['records'] if r['classification'] in ('confirmed','active_draft') and type(r['data'].get('age')) is int)
            require(age is None or not ages or all(a==age for a in ages),'Idade contradiz fonte ativa')
            st['profiles'][n]={'name':names[n],'fields':merged,'evidence':quote,'chapter':ch}
        elif kind=='company':
            n=person(x);status=x.get('status');require(status in ('joined','departed'),'Estado de companhia inválido')
            before=st['company'].get(n,{}).get('status')
            require((status=='joined' and before!='joined') or (status=='departed' and before=='joined'),'Transição de companhia inválida')
            nonempty(x.get('goal'));nonempty(x.get('boundary'))
            if status=='joined':
                authorized(x);require(x.get('mutual_agreement') is True,'Companhia sem acordo mútuo')
                require(n in st['profiles'],'Companheiro recorrente exige perfil de apresentação')
                a=q.evidence(prose,x.get('npc_agreement'));b=q.evidence(prose,x.get('player_agreement'));require(a!=b,'Acordos devem mostrar as duas iniciativas')
            st['company'][n]={'name':names[n],'status':status,'goal':x['goal'],'boundary':x['boundary'],'chapter':ch,'record':i}
        elif kind=='romance':
            n=person(x);stage=x.get('stage');require(stage in ROMANCE_STAGES,'Vínculo inválido')
            fields=st['profiles'].get(n,{}).get('fields',{});age=fields.get('age_years')
            require(type(age) is int and age>=18 and fields.get('adult') is True,'Romance exige idade adulta explicitamente estabelecida')
            before=st['romance'].get(n,{}).get('stage')
            if stage=='interest':
                require(before in (None,'interest','separation'),'Interesse não reescreve vínculo existente')
                require(x.get('direction') in ('npc','player'),'Interesse precisa de direção')
                if x['direction']=='player':authorized(x)
            elif stage=='separation':
                require(before in ('courtship','partnership','intimacy'),'Separação sem vínculo anterior')
                require(x.get('direction') in ('npc','player'),'Separação precisa de iniciativa')
                if x['direction']=='player':authorized(x)
            else:
                require(before in ({'interest','courtship'} if stage=='courtship' else {'courtship','partnership'} if stage=='partnership' else {'courtship','partnership','intimacy'}),'Progressão romântica sem construção anterior')
                authorized(x);require(x.get('mutual_consent') is True,'Romance sem reciprocidade')
                a=q.evidence(prose,x.get('npc_consent'));b=q.evidence(prose,x.get('player_consent'));require(a!=b,'Consentimento exige evidências distintas das duas pessoas')
                if stage=='intimacy':require(x.get('non_graphic') is True,'Intimidade deve ser não gráfica')
                others={k for k,v in st['romance'].items() if k!=n and v['stage'] in ('courtship','partnership','intimacy')}
                if others:
                    cons=x.get('other_partner_agreements');require(isinstance(cons,dict) and set(cons)==others,'Vínculos simultâneos exigem acordo de todos os envolvidos')
                    for ev in cons.values():q.evidence(prose,ev)
            st['romance'][n]={'name':names[n],'stage':stage,'chapter':ch,'record':i,'direction':x.get('direction')}
        elif kind=='invention':
            phase=x.get('phase');require(phase in ('idea','created','demonstrated','deployed'),'Fase de invenção inválida');project=ident(x.get('project_id'))
            prior=st['inventions'].get(project);nonempty(x.get('name'));nonempty(x.get('function'));nonempty(x.get('consequence'))
            require(prior is None or prior['name']==x['name'],'Identidade de invenção alterada')
            if phase=='created':
                act=typed_actions.get(x.get('power_action_id'));require(act and act['kind']=='power_use' and act['data']['skill']=='CREATION','Criação sem manifestação tipada');authorized(x)
            if phase in ('demonstrated','deployed'):require(prior and prior['phase'] in ('created','demonstrated','deployed'),'Invenção usada sem existência registrada')
            require(not (phase=='idea' and prior and prior['phase']!='idea'),'Invenção existente não volta a ideia')
            st['inventions'][project]={'name':x['name'],'phase':phase,'function':x['function'],'consequence':x['consequence'],'chapter':ch,'record':i}
        elif kind=='expedition':
            eid=ident(x.get('expedition_id'));phase=x.get('phase');prior=st['expeditions'].get(eid)
            require(phase in ('entered','progress','completed','withdrawn'),'Fase de expedição inválida')
            if phase=='entered':
                require(prior is None and eid in plans_by_id,'Expedição revelada sem plano prévio');authorized(x);plan=plans_by_id[eid]
            else:
                require(prior and prior['phase'] in ('entered','progress'),'Expedição não aberta');plan=prior['plan']
            nonempty(x.get('outcome'));st['expeditions'][eid]={'plan':deepcopy(plan),'phase':phase,'outcome':x['outcome'],'chapter':ch,'record':i}
        elif kind=='epic_event':
            j=x.get('guardian_index');require(type(j) is int and 0<=j<len(big) and j not in linked,'Acontecimento épico sem vínculo único');linked.add(j)
            require(x.get('event_type')==big[j]['type'],'Tipo de acontecimento divergente');nonempty(x.get('impact'))
            if x['event_type']=='dungeon':require(x.get('expedition_id') in st['expeditions'],'Dungeon sem expedição preparada')
        elif kind=='setup':
            nonempty(x.get('promise'));st['setups'][i]={'promise':x['promise'],'status':'open','chapter':ch}
        elif kind=='payoff':
            target=x.get('setup_id');require(target in previous_ids and target in st['setups'] and st['setups'][target]['status']=='open','Payoff sem preparação anterior aberta')
            nonempty(x.get('result'));st['setups'][target].update(status='paid_off',payoff=i)
        elif kind=='reputation':
            require(x.get('channel') in ('witness','report'),'Reputação exige canal de propagação')
            for k in ('witness','place','claim','reaction','source'):nonempty(x.get(k))
            at=x.get('at');require(type(at) is int and q.scene_minute(old['last_scene'])<=at<=q.scene_minute(s['last_scene']),'Notícia fora do intervalo')
            st['reputation'].append({**deepcopy(x),'chapter':ch})
        else:
            nonempty(x.get('impact'));st['moments'].append({**deepcopy(x),'chapter':ch})
        st['history'].append({**deepcopy(x),'chapter':ch})
    require(new_names<=profiled,'Novo personagem de continuidade sem apresentação registrada')
    require(linked==set(range(len(big))),'Acontecimentos épicos sem revisão lendária')
    st['through_chapter']=ch
    st['last_review']={'chapter':ch,'reviews':deepcopy(reviews),'semantic':'OPERATOR_REVIEW_NOT_INDEPENDENT'}
    return st

def activate(root,baseline=None):
    """Verify old checkout, then seal only explicitly approved source changes."""
    from . import github_store as g,runtime as r
    root=Path(root);baseline=Path(baseline) if baseline else root
    g.verify(baseline);before,_,_,snap,_,_=g.load_head(baseline)
    require(before['editorial_version']=='1.6.2','Base exigida 1.6.2')
    for path in (g.HEAD,g.MOTOR,g.RESUME):require(g.read(root,path)==g.read(baseline,path),'Estado mudou durante preparação da versão')
    # Current release is at a clean cursor; future migration with outstanding requests needs explicit handling.
    for path in (r.REQUEST,r.PREP,g.INBOX):
        require(not list((root/path).glob('cap*.json')),'Migração exige rodada limpa')
    h=deepcopy(before);h['sources']['editorial_1_6_2']=h['sources']['editorial'];h['sources']['editorial']=g.ref(root,POLICY)
    allowed={'runtime_runtime_module','runtime_store_module','runtime_instructions','runtime_workflow'}
    for k,v in before['sources'].items():
        if k in allowed:h['sources'][k]=g.ref(root,v['path'])
        else:g.read_ref(root,v)
    for k,path in [('legendary_code',MODULE),('legendary_plan',PLAN),('legendary_operations',OPS),('legendary_schema',SCHEMA)]:h['sources'][k]=g.ref(root,path)
    h.update(previous_head_sha256=before['head_sha256'],editorial_version=VERSION,engine_version=ENGINE,legendary_activation={'chapter_after':snap['chapter']['id'],'canon_advanced':False})
    m=g.obj(root,g.MOTOR);m.update(editorial_version=VERSION,engine_version=ENGINE,legendary_module='eidoryn.legendary',legendary_reviews=list(MODULES))
    g.put(root,g.MOTOR,g.encode(m),True);h=g.sealed(h);g.put(root,g.HEAD,g.encode(h),True);g.put(root,g.RESUME,g.encode(g.packet(root)),True)
    for k in ('resume_cursor','canonical','revision','drafts_not_canon','checkpoint_sha256','editorial_activation','guardian_activation','runtime_activation'):require(h[k]==before[k],'Ativação alterou história')
    return g.verify(root)
