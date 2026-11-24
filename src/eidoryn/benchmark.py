"""Synthetic time-scale benchmarks; each scenario independent and explicitly approved."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from .ledger import Ledger
from .chronos import DAY,encode,decode
from .core import require

def run(days, seed_number=None):
    require(days in (10,30,100,350,365),'Benchmark autorizado: 10, 30, 100, 350, 365 dias')
    import random
    rng=random.Random(seed_number);total=0
    with TemporaryDirectory() as tmp:
        t=encode(843,'Brotar',17,7,20);seed={'project':'eidoryn','mode':'synthetic','time':t,'locations':{'test_village':{'name':'Local sintético'}},'routes':{},'actors':{'test_worker':{'name':'Trabalhador sintético','location':'test_village','goals':['repair']}},'institutions':{'test_coop':{'name':'Cooperativa sintética'}}};l=Ledger.create(Path(tmp)/'bench.sqlite',seed);l.record_initial_intent({'id':'initial','source':'benchmark fixture','literal':'Criar personagem sintético para simulação'});review={'source':'benchmark fixture','approved':True,'notes':'Aprovação sintética, não campanha oficial'};n=0
        def event(kind,actor,data,at,private=False,intent=None):
            nonlocal n;n+=1;e={'id':f'e{n}','kind':kind,'actor':actor,'at':at,'data':data,'span':[0,20]}
            if private:e['channel']='director'
            if intent:e['intent_ref']=intent
            return e
        def commit(events,index):
            h=l.head();i=l.resume()['hot']['next_intent'];d={'id':f'd{index}','project':'eidoryn','base_revision':h['revision'],'base_hash':h['hash'],'classification':'RASCUNHO','prose':'Cena sintética para aferir continuidade. O relógio da ficção avança somente pelo comando de teste.','director_prose':'Registros sintéticos independentes: produção e decisões de conselho com causas explícitas.','events':events,'options':[],'intent_ref':i['id'] if i else None};l.archive(d);return l.promote(d['id'],{'id':f'choice{index}','source':'benchmark fixture','literal':'Aprovação de teste e avanço ficcional explícito','option':'continue','approve':True},review)
        begin=perf_counter();commit([event('start','player',{'name':'Protagonista de teste','skill':'CREATION','location':'test_village'},t,intent='initial')],0)
        # 10-day batches: one scheduled output per day, one political decision per batch.
        for block,offset in enumerate(range(0,days,10),1):
            count=min(10,days-offset);now=t+offset*DAY;agenda=[]
            for j in range(1,count+1):
                ix=offset+j;amount=1 if seed_number is None else rng.randint(0,3);total+=amount;agenda.append(event('schedule','test_coop',{'id':f'harvest{ix}','actor':'test_coop','at':t+ix*DAY,'domain':'economy','cause':'turno de produção sintético','effect':'uma unidade produzida','stock_delta':{'owner':'test_coop','item':'grain','delta':amount}},now,True))
            commit(agenda,block*2-1);target=t+(offset+count)*DAY;props=l.plan_world(target);require(len(props)==count,'Agenda não recuperada')
            ev=[event('world_effect',x['actor'],x['data'],x['at'],True) for x in props];ev.append(event('institution_change','test_coop',{'id':'test_coop','field':'politics','value':f'Reunião sintética {block}','cause':'agenda regular da cooperativa'},target,True));commit(ev,block*2)
        state=l.state();a=l.audit();b=l.backup(Path(tmp)/'restored.sqlite');require(b['audit']==a,'Backup divergente');require(state['time']==t+days*DAY and len(state['world_history'])==days and state['inventory']['test_coop']['grain']==total,'Simulação divergente');require(Ledger(Path(tmp)/'restored.sqlite').resume()['head']==l.resume()['head'],'Retomada restaurada divergente');return {'days':days,'seed':seed_number,'revisions':a['revision'],'events':a['events'],'world_events':len(state['world_history']),'grain_units':state['inventory']['test_coop']['grain'],'end':decode(state['time']),'snapshots':a['snapshots'],'state_hash':a['state_hash'],'journal_hash':a['hash'],'replay':'OK','restoration':'OK','elapsed_seconds':round(perf_counter()-begin,3),'official_campaign_changed':False}
