"""Unified narrative runtime. GitHub snapshots remain the only campaign authority.
Preparation and validation are executable; prose generation and semantic review are operator tasks.
Legacy reducers are reused on disposable projections, never a second canonical ledger.
"""
from copy import deepcopy
from pathlib import Path
import argparse,json,re,sys
from .core import require,nonempty,digest,ident,exact_keys
from . import guardian as q, excellence as e, chronos, characters, context, world, arcane, conflict, direction, story, domain

VERSION='1.6.2'
ENGINE='5.0.0rc3+recovery-v1+github-store.4+editorial.1.6.2'
MODULE='src/eidoryn/runtime.py'
POLICY='campaign/editorial/DIRETRIZ_NARRATIVA_1_6_2.json'
OPS='docs/operations/UNIFIED_RUNTIME_1_6_2.md'
REQUEST='campaign/requests/'
PREP='campaign/preparations/'
MODULES={'runtime_module':'eidoryn.runtime','store_module':'eidoryn.github_store','editorial_module':'eidoryn.excellence','guardian_module':'eidoryn.guardian','calendar_module':'eidoryn.chronos','character_module':'eidoryn.characters','world_module':'eidoryn.world','arcane_module':'eidoryn.arcane','conflict_module':'eidoryn.conflict','direction_module':'eidoryn.direction','context_module':'eidoryn.context','domain_module':'eidoryn.domain','story_module':'eidoryn.story'}
STEPS=['recover','verify','intent','context','world','characters','arcane','conflict','adventure','editorial','prepare','generate_operator','audit','validate','persist','readback']
IDENTITY={'name','id','species','origin','age','role'}
LEAK_TERMS=re.compile(r'(?i)\b(?:CREATION|METEOR|TIME STOP|DRAGON LORD|INFINITE TREASURY)\b.{0,150}\b(?:deixou de funcionar|parou de funcionar|não (?:podia|pôde|conseguia) (?:ser usad[oa]|funcionar)|ficou (?:inoperante|bloquead[oa]|indisponível)|(?:foi|estava) (?:anulad[oa]|suprimid[oa]|selad[oa])|perdeu (?:o poder|a habilidade)|precisava recarregar|esgotou (?:a|sua) energia)\b',re.S)
def verify_manifest(root,m,h):
    from . import github_store as g
    require(m.get('runtime_steps')==STEPS and m.get('workflow')=='.github/workflows/eidoryn-autosave.yml' and m.get('chat_hook') is False and m.get('canon_promotion') is False,'Contrato de execução divergente')
    for key,mod in MODULES.items():
        require(m.get(key)==mod,'Módulo de execução divergente: '+key)
        require(h['sources'].get('runtime_'+key,{}).get('path')=='src/'+mod.replace('.','/')+'.py','Referência de módulo divergente: '+key)
        g.read_ref(root,h['sources']['runtime_'+key])
    for k,p in [('runtime_operations',OPS),('runtime_workflow',m['workflow']),('runtime_instructions','AGENTS.md'),('runtime_schema','schemas/runtime-round.example.json')]:
        require(h['sources'].get(k,{}).get('path')==p,'Fonte operacional divergente: '+k)
        g.read_ref(root,h['sources'][k])

def choice_intent(menu,choice):
    exact_keys(choice,('literal','source','receipt_type','menu_sha256','option','intent'))
    literal=nonempty(choice['literal']).strip(); nonempty(choice['source'])
    require(choice['receipt_type']=='OPERATOR_CAPTURE_ONLY','Recibo não é captura de operador')
    options=menu['options']; opt=choice['option']
    if opt=='free':
        require(choice['intent']==choice['literal'],'Ação livre deve preservar o literal integral; interpretação fica na preparação editorial')
    elif opt=='continue':
        require(not options and menu.get('authorization_literal')==choice['literal'] and choice['intent']==choice['literal'],'Continuação diverge da autorização')
    else:
        found=next(((i,x) for i,x in enumerate(options,1) if x['id']==opt),None); require(found is not None,'Escolha inexistente')
        i,x=found
        require(choice['intent']==x['intent'],'Intenção não corresponde à alternativa selecionada')
        require(q.norm(literal) in {q.norm(str(i)),q.norm('opção '+str(i)),q.norm('opcao '+str(i)),q.norm(opt),q.norm(x['intent'])},'Seleção numerada/ID/literal exato exigida; instrução em linguagem livre usa free')
    return choice['intent']

def fresh_state(old):
    return deepcopy(old.get('runtime_state',{'schema':'eidoryn/runtime-state/1.0','event_ids':[],'fingerprints':[],'facts':{},'knowledge':{},'relations':{},'powers':{},'agenda':{},'world_history':[],'conflicts':{},'routes':{},'known_item_deltas':{},'expeditions':{},'through_chapter':old['chapter']['id']}))

# Issue #3: a prepared opponent is not a witnessed opponent.
# Bridge the already-sealed observation in cap030 without rewriting it.
LEGACY_EXPEDITION_ADVERSARIES={
    'cap030_fact_12': {
        'expedition_id':'santuario_ultimo_alvorecer',
        'actor_name':'Guardião autômato de basalto e metal',
        'observed_name':'guardião em forma de dragão de basalto e metal',
        'observation_sha256':'6b5407d58105d4aa97c1d5922bc7c27c50e335ce281326b1be6781f9db2b1a69'
    }
}

def expedition_adversary_id(expedition_id,actor_name):
    return 'exp_'+digest({'expedition_id':expedition_id,'actor_name':actor_name})[:24]

def expedition_adversaries(rs):
    """Only confirmed, witnessed facts in an entered expedition grant a participant ID.
    No actor's current location, intention, or sapience is inferred from the plan.
    """
    expeditions=rs.get('legendary',{}).get('expeditions',{})
    result={}
    for fid,f in rs.get('facts',{}).items():
        meta=f.get('expedition_adversary')
        legacy=LEGACY_EXPEDITION_ADVERSARIES.get(fid)
        if meta is None and legacy and digest(f.get('text'))==legacy['observation_sha256']:
            meta={k:v for k,v in legacy.items() if k!='observation_sha256'}
        if meta is None:continue
        exact_keys(meta,('expedition_id','actor_name','observed_name'))
        exp=expeditions.get(meta['expedition_id'])
        k=rs.get('knowledge',{}).get('player',{}).get(fid,{})
        require(exp and exp.get('phase') in ('entered','progress','completed','withdrawn')
                and meta['actor_name'] in exp['plan']['actors'],'Adversário sem expedição efetivamente aberta')
        require(f.get('classification')=='observation' and f.get('audience')==['player']
                and k.get('classification')=='observation' and k.get('channel')=='witness'
                and k.get('text')==f.get('text')
                and q.norm(nonempty(meta['observed_name'])) in q.norm(f['text']),
                'Adversário sem observação testemunhada')
        aid=expedition_adversary_id(meta['expedition_id'],meta['actor_name'])
        result[aid]=characters.profile({'name':meta['observed_name']})
    return result

def projection(packet):
    old=packet['current_story']; rs=fresh_state(old); loc=old['last_scene']['location']; time=q.scene_minute(old['last_scene'])
    places={'current':{'name':loc}}
    for x in packet['director']['unified_memory']['places']['atlas']: places[x['id']]={'name':x.get('name',x['id'])}
    actors={'player':characters.profile({'name':packet['protagonist_base']['name'],'location':'current','personality':packet['protagonist_base']['personality'],'goals':packet['protagonist_base']['determinations']})}
    for row in packet['director']['unified_memory']['people']:
        if row['name']==actors['player']['name']:continue
        profile={'name':row['name']}
        for rec in row['records']:
            d=rec['data']
            if rec['source']=='social_dossiers_v46':
                life=d.get('life_outside_elion',{}); profile['goals']=life.get('goals',[])
                if d.get('voice_baseline'):profile['voice']=d['voice_baseline']
        # Do not infer presence from an old dossier.
        actors[row['id']]=characters.profile(profile)
    for f in packet['director']['front_definitions'].values():
        for a in f['actors']:actors.setdefault(a,characters.profile({'name':a}))
    actors.update(expedition_adversaries(rs))
    return dict(mode='campaign_projection',time=time,actors=actors,locations=places,routes=deepcopy(rs['routes']),institutions={},protagonist={'name':actors['player']['name'],'skill':packet['protagonist_base']['selected_skill']},facts=deepcopy(rs['facts']),knowledge=deepcopy(rs['knowledge']),relations=deepcopy(rs['relations']),powers=deepcopy(rs['powers']),agenda=deepcopy(rs['agenda']),world_history=deepcopy(rs['world_history']),conflicts=deepcopy(rs['conflicts']),inventory={},threads={},discovered={'player':['current']},status='ACTIVE',observer={},events_seen=list(rs['event_ids']),available_at={})

def brief(packet,choice):
    v=projection(packet); loc=packet['current_cursor']['location']; cards=[]
    for n in packet['director']['architecture']['nodes']:
        # Only currently plausible local nodes get shortlisted; all others remain atlas possibilities.
        if n['id']=='city' or any(t.casefold() in loc.casefold() for t in n['place'].split(' / ') if len(t)>5):
            cards.append(dict(id=n['id'],kind=n['layer'],location='current',actors=[],known_facts=[],threads=[],pitch=n['kind']+' — '+n['anchor'],consequences=[n['rewards'],n['limit']],priority=1,intent_tags=[n['kind'],n['place']]))
    # Três Moinhos is an exact active locality; composite place label is not an assertion of NPC presence.
    if 'Três Moinhos' in loc and not any(x['id']=='canals' for x in cards):
        n=next(n for n in packet['director']['architecture']['nodes'] if n['id']=='canals')
        cards.append(dict(id=n['id'],kind=n['layer'],location='current',actors=[],known_facts=[],threads=[],pitch=n['kind']+' — '+n['anchor'],consequences=[n['rewards'],n['limit']],priority=1,intent_tags=['Barek','oficinas','canais']))
    proposals=direction.prepare_campaign_projection(v,intent=choice['intent'],location='current',storylets=cards)
    require(v['protagonist']['skill'] in arcane.SKILLS and set(packet['protagonist_base']['skills_allowed'])==arcane.SKILLS,'Contrato inaugural divergente')
    people=[context.actor_view(v,a) for a in sorted(v['actors']) if a!='player']
    return {'classification':'PREPARATION_NOT_NARRATED_FACT','cursor':packet['current_cursor'],'intent':choice['intent'],'selected_power':v['protagonist']['skill'],'power_contract_digest':digest(packet['power_contract']),'memory_digest':digest(packet['director']['unified_memory']),'editorial_digest':digest(packet['editorial']),'pacing':packet['pacing'],'world_due':proposals['world_due'],'fronts_due':packet['director']['due_for_review'],'npc_profiles_not_presence':people,'adventure_proposals':proposals['storylets'],'conflict_policy':conflict.candidates('Preservar intenção e vantagem demonstrada',loc,[],True),'required_review_modules':list(e.MODULES),'prepare_steps':STEPS[:11],'operator_limits':'Leia RESUME integral e fontes do HEAD. As propostas não são fatos, não escolha ou gere sem autorização. Geração e revisão semântica são do operador, não serviço de IA do GitHub. Não expor bastidores.'}

def build_preparation(root,request):
    from . import github_store as g
    h,_,_,_,menu,_=g.load_head(root)
    exact_keys(request,('schema','chapter','expected_head_sha256','choice'),('legendary_plans',) if h['editorial_version']=='1.7.0' else ())
    require(h['editorial_version'] in (VERSION,'1.7.0') and request['schema']=='eidoryn/round-request/1.0','Versão de solicitação inválida')
    require(request['expected_head_sha256']==h['head_sha256'] and request['chapter']==f"cap{g.chapter_num(h['resume_cursor']['chapter'])+1:03}",'Solicitação obsoleta ou fora de ordem')
    c=request['choice']; require(c['menu_sha256']==h['resume_cursor']['menu']['sha256'],'Menu da solicitação divergente');choice_intent(menu,c)
    g.verify(root); p=g.packet(root)
    result={'schema':'eidoryn/round-preparation/1.0','chapter':request['chapter'],'head_sha256':h['head_sha256'],'request_sha256':digest(request),'source_manifest_sha256':digest(h['sources']),'brief':brief(p,c)}
    if h['editorial_version']=='1.7.0':
        from . import legendary
        result['brief']['legendary']={'policy':p['legendary']['policy'],'state':p['legendary']['state'],'candidates':p['legendary']['candidates'],'party_current':p['legendary']['party_current'],'required_reviews':p['legendary']['required_reviews'],'expedition_plans':legendary.plans(p,request.get('legendary_plans',[]))}
    result['preparation_sha256']=digest(result)
    return result

def verify_history(root,h,idx,allow_unreceipted=False):
    from . import github_store as g
    activation=g.chapter_num(h['runtime_activation']['chapter_after'])
    for d in idx['drafts']:
        ch=d['id']
        if g.chapter_num(ch)<=activation:continue
        snap=g.obj(root,g.DRAFT+d['continuity_file_name'],d['continuity_sha256'])
        x=snap['runtime_state']['last_execution']
        req=g.obj(root,REQUEST+ch+'.json');prep=g.obj(root,PREP+ch+'.json')
        require(digest(req)==x['request_sha256'] and digest(prep)==x['preparation_record_sha256'] and prep['preparation_sha256']==x['preparation_sha256'],'Histórico de preparação adulterado: '+ch)
        require(prep['preparation_sha256']==digest({k:v for k,v in prep.items() if k!='preparation_sha256'}) and prep['request_sha256']==digest(req),'Selo de preparação inválido: '+ch)
        require(x['prose_sha256']==d['sha256'] and req['choice']==snap['choice_receipt'],'Prosa ou escolha diverge da execução: '+ch)
        # apply() calls verify before writing its new receipt; allow only the cursor's receipt to
        # be absent during that private transaction. process/prepare enforce receipts externally.
        path=Path(root)/g.RECEIPTS/(ch+'.json')
        if path.exists():
            receipt=json.loads(path.read_bytes());require(receipt.get('runtime_execution')==x and receipt.get('runtime_request_sha256')==digest(req) and receipt.get('runtime_preparation_record_sha256')==digest(prep),'Recibo de execução adulterado: '+ch)
        else:require(allow_unreceipted and ch==h['resume_cursor']['chapter'],'Recibo histórico ausente: '+ch)

def check_pending_before_prepare(root):
    from . import github_store as g
    for path in sorted((Path(root)/g.INBOX).glob('cap*.json')):
        if not (Path(root)/g.RECEIPTS/path.name).exists():
            require((Path(root)/PREP/path.name).is_file(),'Entrada narrativa sem preparação anterior: '+path.name)

def prepare_pending(root):
    from . import github_store as g
    root=Path(root);g.verify(root);check_pending_before_prepare(root);done=[]
    for path in sorted((root/REQUEST).glob('cap*.json')):
        req=json.loads(path.read_bytes());require(path.name==req['chapter']+'.json','Nome de solicitação divergente')
        target=root/PREP/path.name
        if (root/g.RECEIPTS/path.name).exists():
            r=json.loads((root/g.RECEIPTS/path.name).read_bytes()); require(r.get('runtime_request_sha256')==digest(req),'Solicitação histórica alterada')
            require(target.is_file() and digest(json.loads(target.read_bytes()))==r.get('runtime_preparation_record_sha256'),'Preparação histórica alterada')
            continue
        p=build_preparation(root,req)
        if target.exists(): require(json.loads(target.read_bytes())==p,'Preparação divergente')
        else:g.put(root,PREP+path.name,g.encode(p));done.append(p['preparation_sha256'])
    return done

def unique_records(state,kind,records):
    require(isinstance(records,list),'Registros ausentes: '+kind)
    for r in records:
        ident(r.get('id')); require(r['id'] not in state['event_ids'],'Evento duplicado: '+r['id'])
        fp=digest({'kind':kind,**{k:v for k,v in r.items() if k not in ('id','basis')}})
        require(fp not in state['fingerprints'],'Efeito duplicado: '+kind)
        state['event_ids'].append(r['id']);state['fingerprints'].append(fp)

def validate_append(prose,old,s,extra,state,v,start,end):
    records=extra.get('facts');require(isinstance(records,list),'Novos fatos sem recibos')
    required=[(k,i,text) for k in ('new_knowledge','events','discovered_locations') for i,text in enumerate(s[k][len(old[k]):],len(old[k]))]
    require(len(records)==len(required),'Cada novo conhecimento, acontecimento e local exige recibo')
    seen=set(); unique_records(state,'fact',records)
    for r in records:
        key=(r.get('field'),r.get('index')); require(key not in seen and any((k,i)==key and text==r.get('text') for k,i,text in required),'Recibo de fato sem correspondência')
        seen.add(key);quote=q.evidence(prose,r.get('evidence'));classification=r.get('classification');require(classification in ('observation','rumor','suspicion','belief','incorrect','outdated'),'Classificação de conhecimento inválida')
        at=r.get('at');require(type(at) is int and start<=at<=end,'Fato fora de tempo')
        # Exact claims are still an editorial assessment; fact/learn enforce audience and provenance.
        factid=r['id'];characters.fact(v,dict(id=factid,text=r['text'],classification=classification,audience=['player']),dict(id=factid,actor='director',at=at))
        characters.learn(v,dict(knower='player',fact=factid,channel='witness',classification=classification,confidence=r.get('confidence')),dict(id=factid,actor='player',at=at))
        nonempty(r.get('source')); nonempty(r.get('basis'))
        if 'expedition_adversary' in r:
            meta=r['expedition_adversary']; exact_keys(meta,('expedition_id','actor_name','observed_name'))
            require(q.norm(nonempty(meta['observed_name'])) in q.norm(quote),'Adversário sem evidência literal de identidade')
            v['facts'][factid]['expedition_adversary']=deepcopy(meta)
    for k in ('facts','knowledge'):state[k]=v[k]
    v['actors'].update(expedition_adversaries(state))

def validate_moves(prose,old,s,extra,state,v,start,end):
    moves=extra.get('moves');require(isinstance(moves,list),'Registro de deslocamento ausente')
    origin=old['last_scene']['location'];dest=s['last_scene']['location']
    require(bool(moves) or origin==dest,'Mudança de local sem deslocamento')
    unique_records(state,'move',moves)
    last=start;place=origin
    for x in moves:
        require(x.get('from')==place and nonempty(x.get('to'))!=place,'Cadeia de viagem inválida')
        depart=x.get('depart');arrive=x.get('arrive');require(type(depart) is int and type(arrive) is int and last<=depart<arrive<=end,'Duração de viagem inválida')
        q.evidence(prose,x.get('evidence'));nonempty(x.get('source'));nonempty(x.get('route_description'))
        means=nonempty(x.get('means'));metrics=x.get('metrics')
        if metrics is not None:
            require(isinstance(metrics,dict) and set(metrics)=={'km','speed_kmh','source'},'Métricas de viagem inválidas')
            nonempty(metrics['source']);rid=x['id'];a='loc_'+digest(place)[:16];b='loc_'+digest(x['to'])[:16]
            mv=deepcopy(v);mv['time']=depart;mv['actors']['player']['location']=a;mv['locations'].update({a:{'name':place},b:{'name':x['to']}})
            mv['routes'][rid]={'ends':[a,b],'km':metrics['km'],'speeds':{means:metrics['speed_kmh']},'source':metrics['source']}
            world.move(mv,dict(entity='player',to=b,route=rid,means=means,depart=depart,arrive=arrive),dict(at=arrive))
        else:
            require(x.get('scope') in ('local','regional','intercontinental') and means!='exceptional','Sem métricas não autoriza transporte excepcional')
            # Unknown route metrics remain unknown. No invented universal travel speed.
            require(x['scope']!='intercontinental' or arrive-depart>=1440,'Travessia intercontinental sem duração comprovada suficiente')
        place=x['to'];last=arrive
    require(place==dest,'Destino do percurso diverge do cursor')

def validate_economy(prose,old,s,extra,state,audit):
    entries=audit['guardian']['economy']; records=extra.get('economy_links');require(isinstance(records,list) and len(records)==len(entries),'Cada operação econômica exige ID e vínculo')
    unique_records(state,'economy',records)
    paths={x['path'] for x in audit['guardian']['changes']}; used=set(); temporary={}
    for i,(x,r) in enumerate(zip(entries,records)):
        require(r.get('index')==i and r.get('entry_sha256')==digest(x),'Operação econômica divergente')
        path=r.get('path'); require(path in paths or (path=='consumption_only' and x['kind']=='consume') or (path=='temporary_custody' and x['kind'] in ('borrow','return')),'Operação sem alteração de inventário correspondente')
        if path=='temporary_custody':
            k=(r.get('item_id'),x['party']);old_count=temporary.get(k,0);require(x['kind']=='borrow' or old_count>0,'Devolução sem empréstimo correspondente');temporary[k]=old_count+(1 if x['kind']=='borrow' else -1)
        used.add(r.get('path'));q.evidence(prose,x['evidence']);nonempty(r.get('basis'))
        # For explicitly quantified transactions, require the quantity to appear in the literal evidence.
        if x['quantity'] is not None:
            n=x['quantity']; words={1:('um','uma'),2:('dois','duas'),3:('três','tres'),4:('quatro',),5:('cinco',),6:('seis',),7:('sete',),8:('oito',),9:('nove',),10:('dez',)}
            tokens=set(re.findall(r'\w+',x['evidence'].casefold()))
            singular_custody=n==1 and x['kind'] in ('borrow','return') and bool(tokens&{'o','a','um','uma'}) and bool(tokens&set(re.findall(r'\w+',x['item'].casefold())))
            require(str(n) in tokens or bool(tokens&set(words.get(n,()))) or singular_custody,'Quantidade não consta na evidência')
        key=nonempty(r.get('item_id'));ident(key)
        if x['kind'] in ('receive','buy','create','recover','gift','pay','sell','consume','lose') and x['quantity'] is not None:
            delta=x['quantity']*(1 if x['kind'] in ('receive','buy','create','recover','gift') else -1)
            state['known_item_deltas'][key]=state['known_item_deltas'].get(key,0)+delta
    require(all(v==0 for v in temporary.values()),'Custódia temporária sem devolução: registre posse atual')
    # Detect duplicates even if IDs differ; identical same-round transactions need separate evidence.
    require(len({digest(x) for x in entries})==len(entries),'Transação econômica duplicada')
    relevant={p for p in paths if p in ('inventory/obtained','inventory/new_items','inventory/payment','inventory/current_delta/new_owned_items','inventory/current_delta/removed_items','inventory/current_delta/third_party_documents')}
    require(not relevant or entries,'Delta econômico sem operação')
    require(not entries or used,'Livro econômico sem vínculo')

def validate_world(prose,extra,state,audit,v,start,end):
    events=audit['guardian']['world_events']; records=extra.get('world_links');require(isinstance(records,list) and len(records)==len(events),'Acontecimento mundial sem identidade')
    unique_records(state,'world_front',records)
    require(len({digest(x) for x in events})==len(events),'Avanço mundial duplicado')
    for i,(x,r) in enumerate(zip(events,records)):
        require(r.get('index')==i and r.get('entry_sha256')==digest(x),'Evento mundial divergente');nonempty(r.get('basis'))
        fp=digest({'world_effect':{k:x[k] for k in ('front','actor','day','effect')}})
        require(fp not in state['fingerprints'],'Efeito mundial já contabilizado');state['fingerprints'].append(fp)
    actions=extra.get('agenda_actions');require(isinstance(actions,list),'Agenda sem revisão')
    unique_records(state,'agenda',actions)
    for x in actions:
        at=x.get('at');require(type(at) is int and start<=at<=end,'Agenda fora de tempo')
        ev=dict(id=x['id'],actor=x['actor'],at=at);data=x['data'];nonempty(x.get('basis'))
        if x['kind']=='schedule':
            require(data['actor']==x['actor'],'Agenda de outro ator')
            world.schedule(v,data,ev)
        elif x['kind']=='world_effect':
            require(data['agenda_id'] in {p['data']['agenda_id'] for p in world.propose(v,at)},'Agenda sem pré-requisitos ou ainda não vencida')
            world.world_effect(v,data,ev)
        else:require(False,'Ação de agenda inválida')
    state['agenda']=v['agenda'];state['world_history']=v['world_history']

def validate_domain(prose,old,s,extra,state,v,start,end,choice):
    actions=extra.get('domain_actions');require(isinstance(actions,list),'Ações de domínio ausentes')
    unique_records(state,'domain',actions)
    last=start
    for x in actions:
        at=x.get('at');require(type(at) is int and last<=at<=end,'Ação fora de ordem');last=at
        q.evidence(prose,x.get('evidence'));data=x['data'];ev=dict(id=x['id'],actor=x['actor'],at=at)
        if x['kind']=='power_use':
            require(x['actor']=='player' and x.get('authorization')==choice['literal'],'Poder sem autorização capturada');arcane.demonstrate(v,data,ev)
        elif x['kind']=='relation':
            require(data['from']==x['actor'],'Relação atribuída a outro ator')
            if x['actor']=='player':require(x.get('authorization')==choice['literal'],'Vínculo sem autorização')
            characters.relation(v,data,ev)
        elif x['kind']=='conflict':
            nonempty(x.get('basis'))
            strategies=x.get('strategies');require(isinstance(strategies,list) and strategies,'Conflito sem estratégias')
            proposed=conflict.candidates(data['objective'],data['environment'],strategies,x.get('demonstrated_advantage',False))
            require(data['strategy'] in {p['name'] for p in proposed['strategies']},'Estratégia sem recursos disponíveis')
            domain._conflict(v,data,ev)
        else:require(False,'Ação de domínio inválida')
    for k in ('relations','powers','conflicts'):state[k]=v[k]

def validate_menu(menu,routes):
    # Structured route binding + advisory lexical detection of disguised compulsory missions.
    story.validate_new_options(menu['options'])
    for x in menu['options']:
        r=routes[x['id']]; require(r['distinct_objective']==x['intent'],'Objetivo de rota diverge da alternativa')
        require(not re.search(r'(?i)\b(?:obrigatoriamente|missão obrigatória|sem alternativa)\b',x['intent']+' '+x['consequence']),'Alternativa compulsória')
    if routes:
        # Different material objectives may occur at the same location/node. A common place is not a common mission.
        require(len({q.norm(r['distinct_objective']) for r in routes.values()})==len(routes),'Alternativas repetidas')

def validate(root,h,old,s,submission):
    from . import github_store as g
    verify_manifest(root,g.obj(root,g.MOTOR),h)
    extra=submission['audit'].get('runtime');require(isinstance(extra,dict),'Auditoria do runtime ausente')
    ch=submission['chapter'];req=g.obj(root,REQUEST+ch+'.json');prep=g.obj(root,PREP+ch+'.json')
    require(req['choice']==submission['choice'],'Escolha diverge da solicitação preparada')
    expected=build_preparation(root,req)
    require(prep==expected and extra.get('preparation_sha256')==prep['preparation_sha256'],'Preparação obrigatória divergente')
    require(extra.get('review_steps')==STEPS[11:14],'Etapas de geração/auditoria ausentes')
    prose=submission['prose'];require(not LEAK_TERMS.search(prose),'Possível nerf fora do vocabulário legado; revisar a prosa')
    require(s.get('runtime_state')==old.get('runtime_state'),'Estado derivado de runtime adulterado')
    state=fresh_state(old);require(state['through_chapter']==old['chapter']['id'],'Estado de runtime fora de sequência');v=projection(g.packet(root))
    start=q.scene_minute(old['last_scene']);end=q.scene_minute(s['last_scene'])
    for r in submission['audit']['guardian']['changes']:
        if r['path'].startswith('characters/') and r['path'].rsplit('/',1)[-1] in IDENTITY:
            require(r['kind']=='author_decision' and r.get('authorization')==submission['choice']['literal'] and isinstance(r['after'],str) and q.norm(r['after']) in q.norm(r['evidence']),'Identidade/ocupação protegida: correção autoral explícita e evidência específica')
    validate_append(prose,old,s,extra,state,v,start,end)
    validate_moves(prose,old,s,extra,state,v,start,end)
    validate_economy(prose,old,s,extra,state,submission['audit'])
    validate_world(prose,extra,state,submission['audit'],v,start,end)
    validate_domain(prose,old,s,extra,state,v,start,end,submission['choice'])
    if any(x['type']=='battle' for x in submission['audit']['guardian']['big_events']):require(any(x['kind']=='conflict' for x in extra['domain_actions']),'Batalha sem registro tipado de conflito')
    validate_menu(submission['next_menu'],submission['audit']['guardian']['choice_routes'])
    if h['editorial_version']=='1.7.0':
        from . import legendary
        state['legendary']=legendary.validate(root,h,old,s,submission,state,prep)
    state['through_chapter']=ch
    state['last_execution']={'preparation_sha256':prep['preparation_sha256'],'request_sha256':digest(req),'preparation_record_sha256':digest(prep),'validated_steps':STEPS[:14],'semantic_review':'OPERATOR_ATTESTATION_NOT_INDEPENDENT','prose_sha256':g.bytes_hash(prose.encode('utf-8'))}
    return state

def activate(root):
    from . import github_store as g
    g.verify(root);h,_,_,s,_,_=g.load_head(root);require(h['editorial_version']=='1.6.1','Base exigida 1.6.1')
    before=deepcopy(h);h['sources']['editorial_1_6_1']=h['sources']['editorial'];h['sources']['editorial']=g.ref(root,POLICY)
    for key,mod in MODULES.items():h['sources']['runtime_'+key]=g.ref(root,'src/'+mod.replace('.','/')+'.py')
    for k,p in [('runtime_operations',OPS),('runtime_workflow','.github/workflows/eidoryn-autosave.yml'),('runtime_instructions','AGENTS.md'),('runtime_schema','schemas/runtime-round.example.json')]:h['sources'][k]=g.ref(root,p)
    h.update(previous_head_sha256=h['head_sha256'],engine_version=ENGINE,editorial_version=VERSION,runtime_activation={'chapter_after':s['chapter']['id'],'canon_advanced':False})
    m=g.obj(root,g.MOTOR);m.update(MODULES);m.update(engine_version=ENGINE,editorial_version=VERSION,runtime_steps=STEPS)
    g.put(root,g.MOTOR,g.encode(m),True);h=g.sealed(h);g.put(root,g.HEAD,g.encode(h),True);g.put(root,g.RESUME,g.encode(g.packet(root)),True)
    for k in ('resume_cursor','canonical','revision','drafts_not_canon','checkpoint_sha256','editorial_activation','guardian_activation'):require(h[k]==before[k],'Ativação alterou história')
    return g.verify(root)

def main():
    from . import github_store as g
    p=argparse.ArgumentParser();p.add_argument('command',choices=['verify','prepare','process','resume']);p.add_argument('--root',default='.');a=p.parse_args()
    try:
        if a.command=='prepare':result=prepare_pending(a.root)
        elif a.command=='process':prepare_pending(a.root);result=g.process(a.root)
        elif a.command=='resume':g.verify(a.root);result=g.packet(a.root)
        else:result=g.verify(a.root)
        print(json.dumps(result,ensure_ascii=False))
    except (ValueError,KeyError,TypeError,OSError) as exc:print('EIDORYN runtime: '+str(exc),file=sys.stderr);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
