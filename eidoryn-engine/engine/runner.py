#!/usr/bin/env python3
"""EIDORYN local text runtime (opt-in OpenAI API).

Authoritative rule: do NOT deliver a generated scene as 'saved' unless the engine
commits its scene+events. Images are best-effort, independent AFTER a text commit.
Not production auth, not a Supabase deployment, and not a ChatGPT automatic hook.
"""
from __future__ import annotations
import argparse, json, os, sqlite3, sys, uuid, pathlib, re, base64, hashlib
from typing import Callable
from chronicle import ROOT, RuleError, connect, db_session, info, get, scene_context, replay_verify
from safecommit import commit as guarded_commit

LORE = ROOT/'data'/'world_extension_v3.json'
PROMPT = ROOT/'docs'/'v4'/'07_PROMPT_MESTRE_V4.md'
CHOICES={'1':'skill_sky','2':'skill_gap','3':'skill_bond','4':'skill_matter','5':'skill_vault'}

# Model JSON consists of explicit fields; event list is JSON encoded in a string,
# then validated by the deterministic engine. No model can directly mutate DB.
STORY_SCHEMA={
 'type':'object','additionalProperties':False,
 'properties':{
  'title':{'type':'string'},
  'day':{'type':'integer'},
  'minute':{'type':'integer'},
  'location_id':{'type':'string'},
  'prose':{'type':'string'},
  'events_json':{'type':'string'},
  'choices':{'type':'array','items':{'type':'string'}},
  'illustration_prompt':{'type':'string'}
 },'required':['title','day','minute','location_id','prose','events_json','choices','illustration_prompt']
}

def retrieve_episodes(db, query:str, limit:int=6):
    """Rebuildable SQLite FTS search over committed scenes; ledger remains truth.
    Indexed from confirmed turns only. FTS contains no independent mutable canon.
    """
    terms=re.findall(r'[^\W\d_]{4,}',query.lower(),flags=re.UNICODE)
    if not terms:return []
    terms=[x for x in terms if x not in {'quero','para','onde','quando','porque','sobre','então','depois','agora','mais','uma','isso','aqui','comigo','fazer','vamos'}]
    if not terms:return []
    with db_session(db) as c:
        try:
            c.execute("CREATE VIRTUAL TABLE IF NOT EXISTS scene_search USING fts5(turn_id UNINDEXED, body, tokenize='unicode61')")
            seen={r[0] for r in c.execute('SELECT turn_id FROM scene_search')}
            for r in c.execute('SELECT id,text FROM turns'):
                if r['id'] not in seen:
                    c.execute('INSERT INTO scene_search(turn_id,body) VALUES(?,?)',(r['id'],r['text']))
            expr=' OR '.join('"'+x.replace('"','')+'"' for x in terms[:8])
            found=c.execute("""SELECT t.id,t.revision,t.day,t.minute,substr(t.text,1,1200) text
                                FROM scene_search f JOIN turns t ON t.id=f.turn_id
                                WHERE scene_search MATCH ? ORDER BY bm25(scene_search) LIMIT ?""",(expr,limit)).fetchall()
            return [dict(x) for x in found]
        except sqlite3.Error:
            # Safe read-only fallback if local SQLite lacks FTS5.
            frag='%' + terms[0] + '%'
            return [dict(r) for r in c.execute(
              'SELECT id,revision,day,minute,substr(text,1,1200) text FROM turns WHERE lower(text) LIKE ? ORDER BY revision DESC LIMIT ?',
              (frag,limit))]

def scene_memory(db, reader_input:str, *, director:bool=False) -> dict:
    data=json.loads(LORE.read_text(encoding='utf8'))
    ext4=json.loads((ROOT/'data'/'v4'/'world_extension_v4.json').read_text(encoding='utf8'))
    with db_session(db) as c:
        rev=int(get(c,'revision')); day=int(get(c,'day')); minute=int(get(c,'minute'))
        loc='loc_passagem'
        r=c.execute("SELECT value FROM state WHERE entity='pc_main' AND key='location'").fetchone()
        if r:loc=json.loads(r['value'])
        r=c.execute('SELECT text FROM turns ORDER BY revision DESC LIMIT 5').fetchall()
        scene_texts=[x['text'][-6000:] for x in r]
        chosen=c.execute("SELECT base FROM entities WHERE id='pc_main'").fetchone()
        chosen_skill=json.loads(chosen['base']).get('chosen_skill') if chosen else None
        # World extension contains 62 locations/factions with stable IDs.
        locs={x['id']:x for x in data['additional_entities'] if x['kind']=='location'}
        locs.update({x['id']:x for x in ext4['entities'] if x['kind']=='location' and x.get('visibility')=='public'})
        where=locs.get(loc)
        region=(where or {}).get('lore',{}).get('region_id')
        connected=[x for x in locs.values() if region and x.get('lore',{}).get('region_id')==region][:8]
        fronts=json.loads((ROOT/'data'/'fronts_v3.json').read_text(encoding='utf8'))['fronts']
        regional=[x for x in fronts if region and x['region_id']==region]
        regional.extend(x for x in ext4['situations'] if region and x['region_id']==region)
        if loc=='loc_passagem':
            region='reg_valemir'
            regional=[x for x in fronts if x['region_id']==region]
            regional.extend(x for x in ext4['situations'] if x['region_id']==region)
            connected=[x for x in locs.values() if x.get('lore',{}).get('region_id')==region][:8]
        # explicit player knowledge and known character context provided by ledger
        public=scene_context(db,reader_input[:120],viewer='player')
        director_clocks=[dict(x) for x in c.execute('SELECT id,name,owner,progress,total,completed FROM clocks ORDER BY id')] if director else []
    relevant_episodes=retrieve_episodes(db,reader_input)
    return {'revision':rev,'absolute_day':day,'minute':minute,'location_id':loc,
            'skill_id':chosen_skill,'latest_scenes':scene_texts,'relevant_past_scenes':relevant_episodes,
            'visible_knowledge':public['knowledge'],'local_place':where or data['opening'],
            'nearby_settlements':connected,'ongoing_regional_fronts':regional,
            'director_clocks':director_clocks,'choice_policy':{'default':3,'free_action':True}}

def from_llm(model_input:str, *, model:str|None=None)->dict:
    try:
        from openai import OpenAI
    except ImportError as e:
        raise RuntimeError('Instale o pacote oficial: pip install openai') from e
    if not os.getenv('OPENAI_API_KEY'):
        raise RuntimeError('OPENAI_API_KEY ausente; nenhuma conexão com modelo foi feita')
    client=OpenAI()
    response=client.responses.create(
        model=model or os.getenv('EIDORYN_TEXT_MODEL','gpt-6'),
        store=False,
        input=[{'role':'system','content':PROMPT.read_text(encoding='utf8') + '\n# PACTO EDITORIAL V4.2\n' + (ROOT/'docs/v4/09_DIRECAO_LITERARIA_OP_V4_2.md').read_text(encoding='utf8') + '\n# EIDORYN V4.4 MUNDO VIVO\n' + (ROOT/'docs/v4/11_EXPERIENCIA_MUNDO_VIVO_V4_4.md').read_text(encoding='utf8') + '\n# DIRETOR CENTRAL V4.5\n' + (ROOT/'docs/v4/12_DIRETOR_CENTRAL_V4_5.md').read_text(encoding='utf8')},
               {'role':'user','content':model_input}],
        text={'format':{'type':'json_schema','name':'eidoryn_scene_v4',
                        'strict':True,'schema':STORY_SCHEMA}}
    )
    if not response.output_text:raise RuntimeError('Modelo não devolveu texto estruturado')
    return json.loads(response.output_text)

def validate_generated(resp:dict, previous:dict, *, first:bool=False):
    if not isinstance(resp,dict):raise RuleError('Resposta estruturada ausente')
    if not all(k in resp for k in STORY_SCHEMA['required']):raise RuleError('Resposta estruturada incompleta')
    if len(resp['prose'].strip())<300:raise RuleError('Cena insuficiente: mínimo 300 caracteres')
    if not isinstance(resp['choices'],list) or len(resp['choices'])>8:raise RuleError('Escolhas inválidas')
    if first and len(resp['choices'])>3:raise RuleError('Abertura após escolha: até três opções narrativas')
    if not isinstance(resp['day'],int) or not isinstance(resp['minute'],int):raise RuleError('Data inválida')
    if resp['day']<previous['absolute_day'] or (resp['day']==previous['absolute_day'] and resp['minute']<previous['minute']):
        raise RuleError('O relógio retrocedeu')
    try:events=json.loads(resp['events_json'])
    except Exception as e:raise RuleError('events_json inválido') from e
    if not isinstance(events,list):raise RuleError('events_json deve conter lista')
    if first:
        if resp['location_id']!='loc_passagem' or resp['day']!=16:
            raise RuleError('Abertura deve permanecer em Orvald, 17 de Brotar')
        if any(x.get('kind')=='start_campaign' for x in events):
            raise RuleError('O modelo não pode redefinir a escolha inaugural')
    elif any(x.get('kind')=='start_campaign' for x in events):
        raise RuleError('Modelo tentou reiniciar campanha')
    if len(events)>20:raise RuleError('Mais de 20 eventos em um turno exigem revisão')
    # Reject raw secret leaks and strong editorial contradictions, independent of the model.
    if any(s in resp['prose'] for s in ('<gm_only>', '[SEGREDO DO DIRETOR]', 'GM_ONLY:')):
        raise RuleError('Marcador de segredo do diretor detectado em prosa')
    return events

def event_bundle(resp:dict, prev:dict, user:str, first:dict|None):
    events=validate_generated(resp,prev,first=first is not None)
    if first:
        events.insert(0, {'kind':'start_campaign','payload':{'name':first['name'],'skill_id':first['skill_id'],'location_id':resp['location_id']}})
    elapsed=resp['day']-prev['absolute_day']
    if elapsed and not any(x['kind']=='world_advance' for x in events):
        if elapsed>30:raise RuleError('Passagem >30 dias exige capítulos de transição')
        events.append({'kind':'world_advance','payload':{'days':elapsed}})
    events.append({'kind':'chronicle','payload':{'title':resp['title'][:160],
              'summary':f'Leitor: {user[:600]} / Cena: {resp["prose"][:400]}'}})
    return {'turn_id':str(uuid.uuid4()),'expected_revision':prev['revision'],
            'scene':{'day':resp['day'],'minute':resp['minute'],
                     'location_id':resp['location_id'],'text':resp['prose']},
            'events':events}

def optional_illustration(turn_id:str, prompt:str):
    """Create and record original visual asset AFTER the text event is committed.
    Never treats generated pixels as canon facts. Disabled by default to avoid charges.
    """
    if os.getenv('EIDORYN_ART_ENABLED','false').casefold() not in ('1','true','yes'):
        return {'generated':False,'reason':'arte desabilitada'}
    if len(prompt.strip())<12:
        return {'generated':False,'reason':'sem marco visual significativo'}
    if len(prompt)>1200:
        raise RuleError('Prompt visual excessivamente longo')
    try:
        from openai import OpenAI
    except ImportError as ex:
        raise RuntimeError('SDK da API de imagens não instalado') from ex
    client=OpenAI()
    model=os.getenv('EIDORYN_IMAGE_MODEL','gpt-image-2.5-flare')
    safe_prompt=('ORIGINAL cinematic anime-inspired high fantasy illustration, wide immersive scene, '
                 'coherent regional architecture and costumes. No established IP characters, no logos, '
                 'no lettering. Representation only, not world canon. SCENE: '+prompt)
    result=client.images.generate(model=model,prompt=safe_prompt,n=1)
    encoded=result.data[0].b64_json
    if not encoded:raise RuntimeError('Resposta da API de imagens sem conteúdo')
    binary=base64.b64decode(encoded)
    if len(binary)>30_000_000:raise RuntimeError('Imagem acima do limite local')
    sig=hashlib.sha256(binary).hexdigest()
    storage=ROOT/'assets'/'illustrations';storage.mkdir(parents=True,exist_ok=True)
    path=storage/(turn_id+'-'+sig[:12]+'.png')
    path.write_bytes(binary)
    # Each asset has immutable metadata alongside; never embed API credentials.
    metadata={'turn_id':turn_id,'sha256':sig,'prompt':safe_prompt,'model':model,'file':path.name,'world_canon':False}
    path.with_suffix('.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf8')
    return {'generated':True,'file':str(path.relative_to(ROOT)),'sha256':sig}

def generate_and_commit(db:str|pathlib.Path, user_text:str, *, choice:str|None=None,
                        name:str|None=None, generator:Callable[[str],dict]=from_llm)->dict:
    db=str(db)
    current=info(db)
    start=current['status']=='PRE_GAME'
    if start:
        if choice not in CHOICES:raise RuleError('Primeiro turno exige a escolha explícita 1–5')
        if not name or not name.strip():raise RuleError('Informe nome do personagem para abertura')
    elif choice is not None:raise RuleError('Poder inaugural já definido; não reescrever')
    previous=scene_memory(db,user_text,director=True)
    intro={'name':name.strip()[:80],'skill_id':CHOICES[choice]} if start else None
    contract={'user_input':user_text,'scene_context':previous,'first_choice':intro,
              'world_version':'4.0.0','instructions':'Retorne JSON conforme schema. Texto de 3ª pessoa, mundo vivo.\n'
                'Na abertura não avance antes da habilidade escolhida; registe só fatos concretos.\n'
                'A cena deve ter entre 1500 e 6500 caracteres de prosa quando apropriado; a escolha do leitor altera realmente o mundo.'}
    proposed=generator(json.dumps(contract,ensure_ascii=False))
    bundle=event_bundle(proposed,previous,user_text,intro)
    # Before returning, the engine checks revision, events, time and integrity.
    saved=guarded_commit(db,bundle)
    art={'generated':False,'reason':'não solicitado'}
    if os.getenv('EIDORYN_ART_ENABLED','false').casefold() in ('1','true','yes'):
        try:art=optional_illustration(saved['turn_id'],proposed.get('illustration_prompt',''))
        except Exception as ex:art={'generated':False,'reason':str(ex)[:160]}
    return {'saved':True,'revision':saved['revision'],'turn_id':saved['turn_id'],
            'hash':saved['hash'],'title':proposed['title'],'text':proposed['prose'],
            'choices':proposed['choices'],'illustration_prompt':proposed.get('illustration_prompt',''),
            'calendar':info(db)['calendar'],'illustration':art}

def resume(db):
    a=info(db)
    with db_session(db) as c:
        last=c.execute('SELECT id,text,revision FROM turns ORDER BY revision DESC LIMIT 1').fetchone()
    return {'edition':a['edition'],'status':a['status'],'revision':a['revision'],
            'time':a['calendar']['human'],'events':a['events'],'hash':a['hash'],
            'last_scene':dict(last) if last else None,'remote_sync':False}

def main():
    ap=argparse.ArgumentParser(description='EIDORYN narrador — texto salvo antes de exibir')
    ap.add_argument('action',choices=['resume','start','turn','verify'])
    ap.add_argument('text',nargs='?',default='')
    ap.add_argument('--choice',choices=list(CHOICES))
    ap.add_argument('--name')
    ap.add_argument('--db',default=str(ROOT/'eidoryn_live.sqlite3'))
    args=ap.parse_args()
    try:
        if args.action=='resume':result=resume(args.db)
        elif args.action=='verify':result=replay_verify(args.db)
        elif args.action=='start':result=generate_and_commit(args.db,args.text or 'Iniciar a história',choice=args.choice,name=args.name)
        else:result=generate_and_commit(args.db,args.text)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (RuleError,RuntimeError,ValueError,sqlite3.Error) as ex:
        print(json.dumps({'saved':False,'error':str(ex)},ensure_ascii=False),file=sys.stderr)
        sys.exit(1)
if __name__=='__main__':main()
