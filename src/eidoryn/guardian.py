"""Continuity guardian and epic director overlay. Only narrated submissions advance state.
Structural checks and exact evidence citations are not a semantic oracle.
"""
from copy import deepcopy
import re, unicodedata
from .core import require, nonempty, digest
from . import excellence, chronos

VERSION='1.6.1'
PLAN='campaign/editorial/ARQUITETURA_EPICA_1_6_1.json'
POLICY='campaign/editorial/DIRETRIZ_NARRATIVA_1_6_1.json'
OPS='docs/operations/EPOPEIA_1_6_1.md'
FRONTS='eidoryn-engine/data/fronts_v3.json'
ENVELOPES='eidoryn-engine/director/ENVELOPES_NAO_EXPLORADOS.json'
MODULE='src/eidoryn/guardian.py'
LAYERS={'ancestral','contemporary','adventure','personal'}
CHANGE_KINDS={'update','resolve','supersede','custody','consumption','acquisition','loss','correction','learning','author_decision'}
ECON_KINDS={'receive','pay','buy','sell','create','consume','borrow','return','lose','recover','gift','observe'}
PLOT_STAGES={'promise','progress','payoff','held','resolved'}
EVENT_TYPES={'battle','dungeon','treasure','quest','wonder','achievement','loss'}

def norm(name):
    return ' '.join(unicodedata.normalize('NFKC',nonempty(name)).casefold().split())

def evidence(prose, quote):
    q=nonempty(quote).strip()
    require(len(excellence.WORD.findall(q))>=4 and q in prose,'Evidência literal ausente ou breve demais')
    return q

def prefix(old,new,label):
    require(isinstance(new,list) and new[:len(old)]==old,'Histórico cumulativo reescrito: '+label)

def definitions(root,h):
    from . import github_store as g
    plan=g.json_ref(root,h['sources']['epic_architecture'])
    fronts=deepcopy(g.json_ref(root,h['sources']['world_fronts'])['fronts'])
    fronts.append({'id':'front_canais','name':'O aviso dos canais','region_id':'reg_valemir','actors':['npc_isera_vigia_canais','npc_neren_vigia_canais','npc_darel_canais','npc_barek','local_artisans'],'progress':0,'total':6,'question':'Recebimento, perícia e causas serão esclarecidos?','clues':['aviso enviado','cunha','placa verde','testemunhos'],'outcomes':['perícia parcial','reparo e esclarecimento','questão aberta'],'source':'CAP024_CONTINUIDADE.json; aviso enviado, sem recebimento confirmado'})
    require(len({x['id'] for x in fronts})==len(fronts),'Frentes duplicadas')
    require({x['layer'] for x in plan['nodes']}<=LAYERS and {x['id'] for x in plan['layers']}==LAYERS,'Arquitetura inválida')
    require(len({x['id'] for x in plan['nodes']})==len(plan['nodes']),'Nós duplicados')
    require(all(x['node'] in {n['id'] for n in plan['nodes']} and x['status']=='DIRECTOR_PREPARATION_ONLY' and x['optional'] is True for x in plan['adventure_envelopes']),'Preparação de expedição inválida')
    return plan,{x['id']:x for x in fronts}

def memory_index(cp,snap,mem,inv,social,atlas):
    """Derive multi-source view, never turn historical contacts into active encounters."""
    known={}
    def add(name,source,classification,data):
        key=norm(name); row=known.setdefault(key,{'id':None,'name':name,'records':[]})
        if row['id'] is None and (data.get('npc_id') or data.get('id')):
            row['id']=data.get('npc_id') or data.get('id')
        row['records'].append({'source':source,'classification':classification,'data':deepcopy(data)})
    for x in cp['player_relationships']: add(x['name'],'checkpoint:cap001','confirmed',x)
    for x in snap['characters']: add(x['name'],'current_story:'+snap['chapter']['id'],'active_draft',x)
    for x in social['npcs']: add(x['name'],'social_dossiers_v46',x['source']['class'],x)
    for name,x in mem['characters'].items(): add(name,'recovery:'+x['source'],'historical_route_pending',x)
    for key,x in known.items():
        if x['id'] is None: x['id']='name_'+digest(key)[:16]
        x['active_contact_record']=any(r['classification'] in ('confirmed','active_draft') and (r['source'].startswith('checkpoint:') or r['source'].startswith('current_story:')) for r in x['records'])
    return {'people':list(known.values()),'places':{'checkpoint':cp['discovered_locations'],'active':snap['discovered_locations'],'atlas':atlas['hierarchy']},'inventory':{'baseline':inv['items'],'current':snap['inventory_and_economy']},'knowledge':{'checkpoint':cp['player_knowledge'],'active':snap['new_knowledge'],'recovery':mem['knowledge']},'route_conflicts':mem['route_conflicts'],'policy':'Conservar proveniência. Registros sociais/lore e ramos históricos não provam contato, posse, visita ou conhecimento. Estado ativo e recuperação compatível prevalecem sobre resumo antigo; contradições permanecem explícitas.'}

def initial_state(h,snap,fronts):
    day=h['guardian_activation']['day']
    return {'schema':'eidoryn/guardian-state/1.0','fronts':{k:{'progress':v['progress'],'last_review_day':day,'status':'open'} for k,v in fronts.items()},'world_events':[],'plot_history':[],'big_events':[],'economy_ledger':[],'economy_opening_balance':None,'economy_current_balance':None,'change_history':[],'last_review_day':day,'through_chapter':snap['chapter']['id']}

def current_state(h,snap,fronts):
    if 'guardian_state' in snap:
        s=deepcopy(snap['guardian_state'])
        require(s['schema']=='eidoryn/guardian-state/1.0' and set(s['fronts'])==set(fronts) and s['through_chapter']==snap['chapter']['id'],'Estado de direção divergente')
        require(s['economy_opening_balance'] is None and s['economy_current_balance'] is None,'Saldo global histórico não foi estabelecido')
        for k,x in s['fronts'].items():
            require(type(x['progress']) is int and 0<=x['progress']<=fronts[k]['total'],'Progresso de frente inválido')
        return s
    require(snap['chapter']['id']==h['guardian_activation']['chapter_after'],'Estado de direção perdido')
    return initial_state(h,snap,fronts)

def due_fronts(state,day):
    return [k for k,x in state['fronts'].items() if x['status']!='resolved' and (k=='front_canais' or day-x['last_review_day']>=3)]

def director_packet(root,h,cp,snap,mem,inv):
    from . import github_store as g
    plan,fronts=definitions(root,h); state=current_state(h,snap,fronts)
    day=snap['chapter']['narrative_day_index']
    return {'classification':'DIRECTOR_ONLY_NOT_PLAYER_KNOWLEDGE','architecture':plan,'unexplored_envelopes':g.json_ref(root,h['sources']['unexplored_envelopes']),'front_definitions':fronts,'state':state,'due_for_review':due_fronts(state,day),'opportunities':[n['id'] for n in plan['nodes']],'unified_memory':memory_index(cp,snap,mem,inv,g.json_ref(root,h['sources']['social_dossiers']),g.json_ref(root,h['sources']['atlas'])),'note':'Nenhuma oportunidade ou relógio é evento ocorrido. Prosa só apresenta o que Elion pode perceber; segredos e dossiês ficam fora do texto.'}

def validate_changes(prose,old,s,receipts,choice):
    require(isinstance(receipts,list),'Recibos de mudanças ausentes')
    require(set(old)-{'prose_drive_id','source_chat_url'}<=set(s),'Campo de continuidade perdido')
    expected={}
    def changed(path,a,b,authorized=False):
        if a!=b: expected[path]=(a,b,authorized)
    for k in ('events','discovered_locations'): prefix(old[k],s[k],k)
    # Pending entries are not a transient scratchpad. Supersession/resolution is individually evidenced.
    for k in ('pending','open_threads'):
        require(isinstance(s[k],list) and len(s[k])==len(set(s[k])),'Pendências duplicadas')
        for v in old[k]:
            if v not in s[k]: changed(k+'/'+digest(v),v,None)
    previous={norm(x['name']):x for x in old['characters']}
    now={norm(x['name']):x for x in s['characters']}
    require(len(now)==len(s['characters']) and set(previous)<=set(now),'Identidades duplicadas ou removidas')
    for key,a in previous.items():
        b=now[key]
        require(a['name']==b['name'] and a.get('id')==b.get('id'),'Identidade anterior alterada')
        for field,v in a.items():
            require(field in b,'Atributo de NPC apagado')
            changed('characters/'+key+'/'+field,v,b[field])
    inv=old['inventory_and_economy']; new=s['inventory_and_economy']
    require(set(inv)<=set(new),'Campo de inventário apagado')
    for k in ('retained','obtained'): prefix(inv[k],new[k],'inventory/'+k)
    require(new['monetary_exact_amounts']==inv['monetary_exact_amounts'],'Saldo histórico imutável; registre deltas no livro econômico')
    for k in ('baseline_inventory_sha256','baseline_inventory_file_id'):
        require(new.get(k)==inv.get(k),'Identidade da base de inventário alterada')
    require(isinstance(new['current_delta'],dict) and set(inv['current_delta'])<=set(new['current_delta']),'Inventário corrente esvaziado')
    for k,v in inv['current_delta'].items():
        if k=='day': continue
        if k in ('reviewed_confirmed','removed_items'): prefix(v,new['current_delta'][k],'inventory/current_delta/'+k)
        changed('inventory/current_delta/'+k,v,new['current_delta'][k])
    for k in set(new)-{'current_delta','baseline_inventory_sha256','baseline_inventory_file_id','monetary_exact_amounts'}:
        changed('inventory/'+k,inv.get(k),new[k])
    for k in ('preferred_equipment','arcane_progress'):
        require(isinstance(s.get(k),dict) and set(old.get(k,{}))<=set(s[k]),'Equipamento ou domínio arcano apagado: '+k)
        for name,v in s[k].items():
            changed(k+'/'+name,old.get(k,{}).get(name),v,True)
    # Restore metadata such as recovery facts and previous receipt history without silent rewrites.
    if 'travel_plan' in old: changed('travel_plan',old['travel_plan'],s['travel_plan'])
    for k in ('recovery_context','continuity_correction','prior_choice_receipts'):
        if k in old: require(s.get(k)==old[k],'Fonte histórica reescrita: '+k)
    seen=set()
    for r in receipts:
        require(isinstance(r,dict),'Recibo inválido')
        path=r.get('path'); require(path in expected and path not in seen,'Recibo sem alteração ou duplicado')
        a,b,authorized=expected[path]
        require(r.get('before')==a and r.get('after')==b and r.get('kind') in CHANGE_KINDS,'Antes/depois divergente: '+path)
        evidence(prose,r.get('evidence')); nonempty(r.get('reason'))
        if b is None: require(r['kind'] in ('resolve','supersede') and (path.startswith('pending/') or path.startswith('open_threads/')),'Remoção não autorizada')
        if authorized:
            require(r['kind'] in ('learning','author_decision') and nonempty(r.get('authorization')) in choice['literal'],'Mudança protegida requer autorização literal')
        seen.add(path)
    require(seen==set(expected),'Alteração sem recibo: '+', '.join(sorted(set(expected)-seen)))
    return deepcopy(receipts)

def review_quality(prose,audit,extra):
    flags=excellence.literary_qa(prose)['legacy_flags']
    require(not any('nerf' in flag.casefold() for flag in flags),'Nerf sinalizado: revisar prosa; não basta autoatestar')
    reviews=extra.get('review_evidence')
    require(isinstance(reviews,dict) and set(reviews)==set(excellence.MODULES),'Revisão sem evidência dos sete módulos')
    original=audit['excellence']['module_reviews']
    require(len({norm(v) for v in original.values()})==len(excellence.MODULES),'Revisões repetidas ou genéricas')
    require(len({norm(v.get('assessment')) for v in reviews.values()})==len(excellence.MODULES),'Avaliações repetidas ou genéricas')
    for k,v in reviews.items():
        require(isinstance(v,dict),'Revisão inválida')
        evidence(prose,v.get('quote'))
        require(len(set(excellence.WORD.findall(nonempty(v.get('assessment')).casefold())))>=8,'Avaliação superficial: '+k)
        require(len(set(excellence.WORD.findall(nonempty(original[k]).casefold())))>=6,'Atestação superficial: '+k)
    return True

def update_world(prose,state,extra,fronts,start,end,ch):
    reviews=extra.get('front_reviews')
    require(isinstance(reviews,list),'Revisão de frentes ausente')
    seen=set()
    for r in reviews:
        key=r.get('front'); require(key in fronts and key not in seen,'Frente desconhecida ou repetida')
        nonempty(r.get('reason')); require(r.get('decision') in ('held','advance','setback','resolve'),'Revisão de frente inválida')
        seen.add(key)
    require(set(due_fronts(state,end))<=seen,'Frentes em atraso não revisadas')
    records=extra.get('world_events'); require(isinstance(records,list),'Eventos autônomos ausentes')
    touched={}
    for event in records:
        key=event.get('front'); require(key in seen and key in fronts,'Evento sem frente revisada')
        f=fronts[key]; st=state['fronts'][key]
        require(st['status']!='resolved' and event.get('actor') in f['actors'],'Ator/frente sem base')
        day=event.get('day'); require(type(day) is int and start<=day<=end,'Data de evento fora da rodada')
        delta=event.get('delta'); require(type(delta) is int and delta!=0 and 0<=st['progress']+delta<=f['total'],'Progresso causal inválido')
        nonempty(event.get('cause')); nonempty(event.get('effect'))
        visibility=event.get('visibility')
        require(visibility in ('observed','report','director_only'),'Visibilidade inválida')
        if visibility=='director_only':
            require(event.get('source')==key and len(nonempty(event.get('basis')).split())>=8,'Evento privado sem base causal declarada')
        else: evidence(prose,event.get('evidence'))
        require(event.get('elion_required') is False,'Frente não depende de participação obrigatória')
        st['progress']+=delta
        if event.get('resolved') is True: st['status']='resolved'
        touched.setdefault(key,[]).append(delta)
        state['world_events'].append({**deepcopy(event),'chapter':ch,'classification':'DRAFT_WORLD_NOT_CANON'})
    for r in reviews:
        key=r['front']; decision=r['decision']; ds=touched.get(key,[])
        require((decision=='held' and not ds) or (decision=='advance' and ds and sum(ds)>0) or (decision=='setback' and ds and sum(ds)<0) or (decision=='resolve' and ds and state['fronts'][key]['status']=='resolved'),'Revisão não corresponde ao evento')
        state['fronts'][key]['last_review_day']=end
    state['last_review_day']=end

def update_plot(prose,state,extra,plan,ch,end,menu):
    nodes={n['id']:n for n in plan['nodes']}; keys=set(nodes)|{'main_horizon'}
    reviews=extra.get('plot_reviews'); require(isinstance(reviews,list) and reviews,'Revisão de trama ausente')
    seen=set()
    for r in reviews:
        node=r.get('node'); require(node in keys and node not in seen and r.get('stage') in PLOT_STAGES,'Revisão de nó inválida')
        require(not (node=='main_horizon' and r['stage']=='resolved'),'Verdade mítica requer ratificação editorial separada')
        evidence(prose,r.get('evidence')); nonempty(r.get('change')); nonempty(r.get('consequence')); seen.add(node)
        state['plot_history'].append({**deepcopy(r),'chapter':ch,'day':end})
    require('main_horizon' in seen,'Horizonte central não revisado')
    routes=extra.get('choice_routes'); require(isinstance(routes,dict) and set(routes)=={o['id'] for o in menu['options']},'Rotas de escolha divergentes')
    for r in routes.values():
        require(isinstance(r,dict) and r.get('layer') in LAYERS and r.get('node') in keys|{'free_local'} and r.get('mandatory') is False,'Escolha compulsória ou rota inválida')
        nonempty(r.get('distinct_objective'))
    if routes:
        require(len({norm(r['distinct_objective']) for r in routes.values()})==len(routes),'Escolhas convergem ao mesmo objetivo')
        require(any(r['node']!='main_horizon' for r in routes.values()),'Todas as escolhas obrigam a trama central')
    big=extra.get('big_events'); require(isinstance(big,list),'Registro de acontecimentos ausente')
    for x in big:
        require(x.get('type') in EVENT_TYPES and x.get('node') in keys,'Tipo/nó épico inválido')
        evidence(prose,x.get('evidence')); nonempty(x.get('cause')); nonempty(x.get('outcome')); nonempty(x.get('consequence'))
        state['big_events'].append({**deepcopy(x),'chapter':ch,'day':end})

def update_economy(prose,state,entries,changes,ch,end):
    require(isinstance(entries,list),'Livro econômico ausente')
    physical=any(r['path'].startswith('inventory/') and r['path'] not in ('inventory/stay','inventory/creation_usage','inventory/current_delta/notes','inventory/current_delta/wearing','inventory/current_delta/carrying','inventory/current_delta/reviewed_confirmed','inventory/current_delta/pending_location') for r in changes)
    require(not physical or entries,'Alteração de posse/custódia/pagamento sem livro econômico')
    for x in entries:
        require(isinstance(x,dict) and x.get('kind') in ECON_KINDS,'Operação econômica inválida')
        for k in ('item','unit','party','custody'): nonempty(x.get(k))
        qty=x.get('quantity')
        require(qty is None or (type(qty) is int and qty>0),'Quantidade deve ser positiva ou desconhecida')
        evidence(prose,x.get('evidence'))
        state['economy_ledger'].append({**deepcopy(x),'chapter':ch,'day':end})
    require(state['economy_current_balance'] is None,'Não inventar saldo global')

def scene_minute(scene):
    m=re.fullmatch(r'(\d{1,2}) de (\S+) de (\d{1,6})',scene['fictional_date'])
    t=re.fullmatch(r'(\d{2}):(\d{2})',scene['local_time'])
    require(m is not None and t is not None,'Data/hora precisa exigida para cursor prospectivo')
    return chronos.encode(int(m[3]),m[2],int(m[1]),int(t[1]),int(t[2]))

def validate_calendar(old,s):
    a=scene_minute(old['last_scene']); b=scene_minute(s['last_scene'])
    require(b>=a and b//1440-a//1440==s['chapter']['narrative_day_index']-old['chapter']['narrative_day_index'],'Calendário e dia narrativo divergentes')
    cal=s['chapter']['fictional_calendar']
    require(chronos.encode(cal['year'],cal['month'],cal['day'])//1440==a//1440,'Data inicial do capítulo divergente')
    episode=s.get('episode_timing')
    require(isinstance(episode,dict) and episode.get('opening')==old['last_scene'] and episode.get('closing')==s['last_scene'] and episode.get('day')==s['chapter']['narrative_day_index'] and episode.get('date')==s['last_scene']['fictional_date'],'Janela de episódio divergente')
    require(s['inventory_and_economy']['current_delta']['day']==s['last_scene']['fictional_date'].replace(' de ',' ')+' '+s['last_scene']['local_time'],'Data do delta de inventário divergente')

def validate(root,h,old,s,submission):
    plan,fronts=definitions(root,h); state=current_state(h,old,fronts)
    require(s.get('guardian_state')==old.get('guardian_state'),'Estado derivado não pode ser fornecido ou reescrito')
    extra=submission['audit'].get('guardian'); require(isinstance(extra,dict),'Auditoria de continuidade 1.6.1 ausente')
    prose=submission['prose']; ch=submission['chapter']; start=old['chapter']['narrative_day_index']; end=s['chapter']['narrative_day_index']
    validate_calendar(old,s)
    changes=validate_changes(prose,old,s,extra.get('changes'),submission['choice'])
    review_quality(prose,submission['audit'],extra)
    update_economy(prose,state,extra.get('economy'),changes,ch,end)
    update_world(prose,state,extra,fronts,start,end,ch)
    update_plot(prose,state,extra,plan,ch,end,submission['next_menu'])
    for x in state['world_events']:
        if x['visibility']=='director_only': require(x['effect'] not in s['new_knowledge'][len(old['new_knowledge']):],'Segredo de diretor lançado como conhecimento')
    state['change_history'].extend({**r,'chapter':ch} for r in changes)
    state['through_chapter']=ch
    return state

def activate(root):
    from . import github_store as g
    g.verify(root); h,_,_,s,_,_=g.load_head(root)
    require(h['editorial_version']=='1.6','Base exigida 1.6')
    before=deepcopy(h)
    h['sources']['editorial_1_6']=h['sources']['editorial']
    for k,p in [('editorial',POLICY),('epic_architecture',PLAN),('guardian_code',MODULE),('guardian_operations',OPS),('world_fronts',FRONTS),('unexplored_envelopes',ENVELOPES)]: h['sources'][k]=g.ref(root,p)
    h['previous_head_sha256']=h['head_sha256']; h['editorial_version']=VERSION
    h['engine_version']='5.0.0rc3+recovery-v1+github-store.3+editorial.1.6.1'
    h['guardian_activation']={'chapter_after':s['chapter']['id'],'day':s['chapter']['narrative_day_index'],'canon_advanced':False}
    m=g.obj(root,g.MOTOR); m.update(editorial_version=VERSION,engine_version=h['engine_version'],guardian_module='eidoryn.guardian')
    g.put(root,g.MOTOR,g.encode(m),True); h=g.sealed(h); g.put(root,g.HEAD,g.encode(h),True); g.put(root,g.RESUME,g.encode(g.packet(root)),True)
    for k in ('resume_cursor','canonical','revision','checkpoint_sha256','drafts_not_canon','editorial_activation'): require(h[k]==before[k],'Ativação alterou história: '+k)
    return g.verify(root)
