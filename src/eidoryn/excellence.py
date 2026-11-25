"""Editorial 1.6: measured diagnostics and review receipts, not a prose generator."""
from collections import Counter
import re
from .core import require, nonempty
from .story import literary_review

VERSION='1.6'
MODULES=('narrative_pacing','scene_director','character_intelligence','epic_director','plot_progression','literary_qa','chapter_composer')
MODES=('COMPRESSAO','NATURAL','IMERSAO','EPICO')
WORD=re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*",re.UNICODE)
DIMENSIONS={'knowledge','relationships','world','inventory','emotion','goal','plot','skill','location','rest'}
STOP={'material_choice','natural_end','authorized_continuation'}

def narrative_lines(prose):
    # Prose-only submission. Menus and receipts are separate. Strip presentation metadata,
    # not italic thought or dialogue. Date/location lines are identified conservatively.
    out=[]
    for line in prose.splitlines():
        s=line.strip()
        if s.startswith('#') or re.match(r'^\*?(?:Livro [IVX]+|LIVRO [IVX]+|✦ LIVRO|EIDORYN\s*[—-]|A SEXTA LEI\b)',s): continue
        if s.startswith('*') and ('·' in s or '›' in s) and (re.search(r'\d{1,2}(?:h\d{2}|:\d{2})|\bBrotar\b|\bDia \d+\b',s)): continue
        if s.startswith('*') and re.match(r'^\*\d{1,2}(?:h\d{2}|:\d{2})\b',s): continue
        if s: out.append(s)
    return out

def narrative_words(prose):
    return sum(len(WORD.findall(s)) for s in narrative_lines(prose))

def narrative_pacing(prose, slices, start, end):
    lines=prose.splitlines()
    require(type(start) is int and type(end) is int and 1<=start<=end,'Dias editoriais inválidos')
    require(isinstance(slices,list) and bool(slices),'Fatias por dia ausentes')
    previous_line=0; previous_day=start-1; counts={}
    for x in slices:
        require(isinstance(x,dict) and set(x)=={'day','line'},'Fatia inválida')
        d,l=x['day'],x['line']
        require(type(d) is int and type(l) is int and start<=d<=end and previous_day<d and previous_line<l<=len(lines),'Fatia fora de ordem')
        if previous_line:
            counts[str(previous_day)]=narrative_words('\n'.join(lines[previous_line-1:l-1]))
        else: require(d==start and l==1,'Primeira fatia deve começar na linha 1')
        previous_day,previous_line=d,l
    require(previous_day==end,'Última fatia não corresponde ao dia final')
    counts[str(previous_day)]=narrative_words('\n'.join(lines[previous_line-1:]))
    require(sum(counts.values())==narrative_words(prose) and sum(counts.values())>0,'Contagem de prosa inválida')
    return {'narrative_words':sum(counts.values()),'day_words':counts,'start_day':start,'end_day':end,'day_slices':slices}

def scene_director(scenes):
    require(isinstance(scenes,list) and bool(scenes),'Cenas sem revisão')
    for s in scenes:
        require(isinstance(s,dict),'Cena inválida')
        for k in ('title','objective','change','repercussion','mode'): nonempty(s.get(k))
        require(s['mode'] in MODES,'Modo de cena inválido')
    return len(scenes)

def character_intelligence(review): return nonempty(review)
def epic_director(review): return nonempty(review)

def plot_progression(threads):
    require(isinstance(threads,list),'Fios sem registro')
    for t in threads:
        require(isinstance(t,dict),'Fio inválido')
        for k in ('thread','evidence','change'): nonempty(t.get(k))
        require(t.get('stage') in ('promise','progress','payoff','held','resolved'),'Etapa de fio inválida')
    return len(threads)

def literary_qa(prose):
    lines=narrative_lines(prose)
    repeated=Counter(re.sub(r'\s+',' ',s.casefold()) for s in lines if len(WORD.findall(s))>=8)
    return {'legacy_flags':literary_review(prose)['flags'],
            'repeated_long_paragraphs':sum(n-1 for n in repeated.values() if n>1),
            'paragraphs':len(lines),
            'dialogue_line_words':sum(len(WORD.findall(s)) for s in lines if s.startswith('—')),
            'grade':None,'semantic_review_required':True}

def chapter_composer(stop, menu, dimensions):
    require(stop in STOP,'Motivo editorial de parada inválido')
    require((stop=='authorized_continuation')==(not menu['options']),'Parada não corresponde ao menu')
    require(isinstance(dimensions,list) and bool(dimensions) and all(d in DIMENSIONS for d in dimensions),'Transformação não registrada')
    return {'stop_kind':stop,'dimensions':dimensions,'menu_options':len(menu['options'])}

def validate_excellence(prose,audit,old,snapshot,menu):
    x=audit.get('excellence')
    require(isinstance(x,dict),'Revisão 1.6 ausente')
    reviews=x.get('module_reviews')
    require(isinstance(reviews,dict) and set(reviews)==set(MODULES),'Sete módulos exigem revisão')
    for v in reviews.values(): nonempty(v)
    require(x.get('mode') in MODES,'Modo editorial inválido')
    nonempty(x.get('revision_notes'))
    start=old.get('editorial_metrics',{}).get('end_day',old['chapter']['narrative_day_index'])
    end=snapshot['chapter']['narrative_day_index']
    m=narrative_pacing(prose,x.get('day_slices'),start,end)
    m.update(chapter_composer(x.get('stop_kind'),menu,x.get('dimensions')))
    m['scene_count']=scene_director(x.get('scenes'))
    character_intelligence(reviews['character_intelligence']); epic_director(reviews['epic_director'])
    m['thread_count']=plot_progression(x.get('plot_threads'))
    m['qa']=literary_qa(prose); m['mode']=x['mode']
    # Warnings do not block short or long chapters.
    m['advisories']=[]
    if m['narrative_words']<1000 and x['mode']!='COMPRESSAO': m['advisories'].append('Capítulo breve: revisar se há fragmentação, sem exigir expansão.')
    if m['narrative_words']>4000: m['advisories'].append('Capítulo longo: conferir unidade dramática, sem exigir corte.')
    if m['qa']['repeated_long_paragraphs']: m['advisories'].append('Parágrafos longos repetidos: revisar.')
    return m

def pacing_summary(index,first_complete_day,current_day):
    totals=Counter(); starts=Counter()
    for d in index['drafts']:
        m=d.get('editorial_metrics')
        if m:
            totals.update({int(k):v for k,v in m['day_words'].items()})
            starts[m['start_day']]+=1
    # Include skipped/compressed days as zero, exclude the activation and current partial days.
    days=[{'day':d,'words':totals[d],'chapters_started':starts[d],'no_prose':d not in totals}
          for d in range(first_complete_day,current_day)]
    recent=days[-3:]
    average=round(sum(d['words'] for d in recent)/len(recent),1) if recent else None
    return {'target':[5000,6000],'first_complete_day':first_complete_day,'current_day':current_day,
            'complete_days':len(days),'last_three_complete_days':recent,'rolling_mean':average,
            'current_partial_words_since_activation':totals[current_day],
            'longitudinal_ready':len(days)>=3,'grade':None,'quota_enforced':False,
            'note':'Dias atribuídos por fatias de prosa declaradas; conferir datas e fronteiras na leitura editorial. Sem nota literária automática.'}

def activate(root):
    from . import github_store as g
    g.verify(root)
    h,_,_,s,_,_=g.load_head(root)
    require(h['editorial_version']=='1.5','Ativação só sobre a base 1.5')
    old_cursor=h['resume_cursor'].copy(); old_canonical=h['canonical'].copy()
    h['sources']['editorial_1_5']=h['sources']['editorial']
    h['sources']['editorial']=g.ref(root,'campaign/editorial/DIRETRIZ_NARRATIVA_1_6.json')
    h['sources']['excellence_code']=g.ref(root,'src/eidoryn/excellence.py')
    h['sources']['excellence_operations']=g.ref(root,'docs/operations/EXCELENCIA_1_6.md')
    h['previous_head_sha256']=h['head_sha256']
    h['editorial_version']=VERSION
    h['engine_version']='5.0.0rc3+recovery-v1+github-store.2+editorial.1.6'
    h['editorial_activation']={'chapter_after':h['resume_cursor']['chapter'],'first_complete_day':s['chapter']['narrative_day_index']+1,'canon_advanced':False}
    m=g.obj(root,g.MOTOR); m['editorial_version']=VERSION; m['engine_version']=h['engine_version']; m['editorial_module']='eidoryn.excellence'
    g.put(root,g.MOTOR,g.encode(m),True)
    h=g.sealed(h); g.put(root,g.HEAD,g.encode(h),True)
    g.put(root,g.RESUME,g.encode(g.packet(root)),True)
    require(h['resume_cursor']==old_cursor and h['canonical']==old_canonical,'Ativação alterou história')
    return g.verify(root)
