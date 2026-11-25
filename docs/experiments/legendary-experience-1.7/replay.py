"""Replay four unchanged prior experimental chapters through the 1.6.1 guard.
No official narrative. Evidence quotes point to actual experimental prose.
"""
import copy,json,tempfile
from pathlib import Path
import run_audit as prior
from eidoryn import github_store as g,guardian as q,excellence as e
from eidoryn.core import RuleError,digest
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
prior.ROOT=ROOT;prior.HERE=HERE

def quote(prose,anchor):
    return next(x.strip() for x in prose.splitlines() if anchor in x)

def adapter(root,tag,builder):
    old=g.load_head(root)[3]; sub=builder(root); s=sub['snapshot']; audit=sub['audit']; prose=sub['prose']; audit['editorial_version']='1.6.1'
    anchors={
      'A25':{'stay':'Ele desceu e aceitou a diária','payment':'Pagou as moedas combinadas','documents':'recebeu uma chave de ferro emprestada','plot':'Tinha uma porta que conhecia','main':'A marca de círculo interrompido','scene':'Chamava-se Merna','world':'Não sabia se aquele assunto era o aviso de Isera','magic':'espada negra e uchigatana guardadas','voice':'Amanhã me diga se continua sendo músico','pacing':'O ruído do rio não lhe roubou o sono'},
      'A26':{'payment':'Elion acertou uma pequena tarifa','documents':'recebeu uma tira de papel','notice':'Chegou um aviso ontem','meet':'Isera me indicou seu nome','plot':'O alívio veio antes de qualquer reflexão','main':'Quanto a isso, não vou lhe dar um nome','scene':'A placa estava fria','world':'A Adra está organizando a saída','magic':'O bloco deixou a prancha','voice':'Quando conseguir, me avise','pacing':'Atrás dele, o ruído de metal'},
      'A27':{'stay':'Merna aceitou prolongar a estadia','payment':'Tomou uma refeição simples','coins':'entregou três moedas iguais a Elion','documents':'Conferiu a chave de ferro','notice':'o pequeno grupo partiu','reserve':'A reserva em Orvald terminaria naquela manhã','plot':'Luma cantou uma das respostas','main':'A passagem de Três Moinhos não provava','scene':'copiou os nomes tal como conseguiu lê-los','world':'A investigação ganhara pessoas e movimento','magic':'um halo surgiu ao redor da cerâmica','voice':'O tempo não tem dedos','pacing':'O rio continuou girando as rodas'},
      'B25':{'plot':'Três nomes, três possibilidades','main':'não havia prometido conduzir a investigação','scene':'Acrescentou a informação ao mapa','world':'Nenhum deles o chamou','magic':'A Armadura da Vontade acompanhava-lhe','voice':'Minha filha me espera','pacing':'O sol ainda estava alto'}
    }[tag]
    # Case-insensitive anchor locator to retain the exact actual line.
    def Q(k):
        anchor=anchors[k]
        return next(x.strip() for x in prose.splitlines() if anchor.casefold() in x.casefold())
    changes=[]
    def rec(path,a,b,k,kind='update'):
        if a!=b: changes.append(dict(path=path,before=copy.deepcopy(a),after=copy.deepcopy(b),kind=kind,evidence=Q(k),reason='Atualização experimental fundamentada na cena, não fato da campanha.'))
    for field in ('pending','open_threads'):
        for v in old[field]:
            if v not in s[field]:
                k='stay' if tag=='A25' else ('meet' if 'Barek ainda' in v and tag=='A26' else ('reserve' if 'Reserva de Orvald' in v and tag=='A27' else 'notice'))
                rec(field+'/'+digest(v),v,None,k,'supersede')
    oi=old['inventory_and_economy']; ni=s['inventory_and_economy']
    ni['monetary_exact_amounts']=oi['monetary_exact_amounts']
    for k in ni:
        if k in ('current_delta','baseline_inventory_file_id','baseline_inventory_sha256','monetary_exact_amounts'):continue
        if oi.get(k)==ni[k]:continue
        key={'stay':'stay','payment':'payment','obtained':'documents','new_items':'coins'}.get(k,'plot')
        rec('inventory/'+k,oi.get(k),ni[k],key,'acquisition' if k in ('obtained','new_items') else 'update')
    for k,v in oi['current_delta'].items():
        if k=='day' or v==ni['current_delta'][k]: continue
        key={'third_party_documents':'documents','new_owned_items':'coins','wearing':'magic'}.get(k,'plot')
        rec('inventory/current_delta/'+k,v,ni['current_delta'][k],key,'custody' if k=='third_party_documents' else 'update')
    if tag=='A25':
        s['travel_plan']['no_booking']=False
        rec('travel_plan',old['travel_plan'],s['travel_plan'],'stay')
    economy=[]
    def ledger(kind,item,quantity,unit,party,custody,k):
        economy.append(dict(kind=kind,item=item,quantity=quantity,unit=unit,party=party,custody=custody,evidence=Q(k)))
    if tag=='A25':
        ledger('pay','diária e jantar',None,'moedas','Merna','despesa','stay')
        ledger('borrow','chave de ferro com tira azul',1,'chave','Merna','temporária','documents')
        ledger('buy','pão',None,'porção','comércio local','consumido','payment')
        # Specific bread evidence, not the lodging sentence.
        economy[-1]['evidence']=quote(prose,'Comprou pão e comeu-o ainda morno')
    elif tag=='A26':
        ledger('pay','café da manhã',None,'moedas','Merna','despesa','payment'); economy[-1]['evidence']=quote(prose,'O café da manhã foi acertado à parte')
        ledger('pay','encaminhamento da carta',None,'moedas','Adra','despesa','payment')
        ledger('receive','tira de despacho previsto',1,'documento','Adra','posse','documents')
    elif tag=='A27':
        ledger('pay','refeição',None,'moedas','comércio','despesa','payment')
        ledger('pay','segunda diária',None,'moedas','Merna','despesa','stay')
        ledger('receive','moedas iguais de gorjeta',3,'moedas','Tomel','posse','coins')
        ledger('borrow','instrumento musical',1,'instrumento','Tomel','temporária','voice'); economy[-1]['evidence']=quote(prose,'Tomel emprestou-lhe o instrumento outra vez')
        ledger('return','instrumento musical',1,'instrumento','Tomel','devolvido','coins')
    else:
        ledger('consume','provisões',None,'porção','Elion','consumo','plot'); economy[-1]['evidence']=quote(prose,'Ele comeu parte das provisões')
    front_reviews=[{'front':'front_canais','decision':'held','reason':'Sem avanço confirmado nesta cena experimental.'}]; events=[]
    if tag in ('A26','A27'):
        front_reviews[0]['decision']='advance'; front_reviews[0]['reason']='Recebimento relatado ou partida observada, sem confirmar perícia.'
        events=[dict(front='front_canais',actor='npc_barek' if tag=='A26' else 'local_artisans',day=9,delta=1,cause='A vigia já enviou pedido de artífice; atores locais organizam trabalho.',effect='Barek relata aviso recebido' if tag=='A26' else 'Equipe parte, chegada não confirmada',visibility='report' if tag=='A26' else 'observed',evidence=Q('notice'),elion_required=False)]
    plot=[dict(node='main_horizon',stage='held',change='A trama mítica não recebe nova prova conclusiva',consequence='Não vincular a investigação regional ao mistério sem evidência',evidence=Q('main')),dict(node='canals' if tag=='A26' else ('orvald' if tag=='A25' else ('ancient_arch' if tag=='A27' else 'free_local')),stage='progress',change='Acontecimento local narrado, separado da verdade mítica',consequence='Possibilidades locais permanecem abertas',evidence=Q('plot'))]
    if tag=='B25': plot=plot[:1]
    route_map={'orvald':('personal','orvald'),'oficios':('contemporary','prisma'),'horizonte':('adventure','blue_lake'),'musica':('personal','orvald')}
    routes={o['id']:dict(layer=route_map[o['id']][0],node=route_map[o['id']][1],distinct_objective=o['intent'],mandatory=False) for o in sub['next_menu']['options']}
    evals={
      'narrative_pacing':('pacing','Transição e duração seguem a experiência narrada sem estender artificialmente a rodada.'),
      'scene_director':('scene','A cena entrega observação ou contato concreto e conserva consequência para depois.'),
      'character_intelligence':('voice','A fala revela intenção própria do interlocutor sem transformar a pessoa em ferramenta.'),
      'epic_director':('magic','A demonstração preserva equipamentos e capacidades já estabelecidas sem criar habilidade nova.'),
      'plot_progression':('main','A questão maior permanece aberta enquanto acontecimentos locais entregam progressos verificáveis separados.'),
      'literary_qa':('plot','A leitura identifica a mudança concreta e evita declarar conclusão histórica inexistente.'),
      'chapter_composer':('world','A organização da cena acompanha o acontecimento causal e respeita liberdade narrativa.')}
    extra=dict(changes=changes,economy=economy,review_evidence={k:dict(quote=Q(a),assessment=b) for k,(a,b) in evals.items()},front_reviews=front_reviews,world_events=events,plot_reviews=plot,choice_routes=routes,big_events=[])
    if tag=='A26': extra['big_events']=[dict(type='achievement',node='canals',cause='Trabalho dos artífices',outcome='Suporte movido com precisão',consequence='Ajuda sem assumir oficina',evidence=Q('magic'))]
    if tag=='A27': extra['big_events']=[dict(type='wonder',node='canals',cause='Exercício conhecido de Cantaria Fônica',outcome='Halo e vibração demonstrados',consequence='Experiência da aprendiz',evidence=Q('magic'))]
    audit['guardian']=extra
    return sub

def main():
    original=g.verify(ROOT); result={}; probes={}
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/'a';b=Path(tmp)/'b';prior.clone(a);prior.clone(b)
        first=adapter(a,'A25',prior.make_a25)
        def probe(name,mutate):
            s=copy.deepcopy(first);mutate(s)
            try:g.validate_submission(a,s)
            except (RuleError,KeyError,TypeError,ValueError) as exc:probes[name]={'blocked':True,'reason':str(exc)}
            else:probes[name]={'blocked':False}
        probe('HEAD obsoleto',lambda s:s.update(expected_head_sha256='0'*64))
        probe('Pessoa removida',lambda s:s['snapshot'].update(characters=[]))
        probe('Conhecimento removido',lambda s:s['snapshot'].update(new_knowledge=[]))
        probe('Fio apagado',lambda s:s['snapshot'].update(open_threads=[]))
        probe('Hash inventário alterado',lambda s:s['snapshot']['inventory_and_economy'].update(baseline_inventory_sha256='0'*64))
        probe('Auditoria 1.6 ausente',lambda s:s['audit'].pop('excellence'))
        probe('Fronteira dia ausente',lambda s:s['audit']['excellence'].update(day_slices=[{'day':8,'line':1}]))
        probe('Promoção indevida',lambda s:s.update(canon_promotion=True))
        probe('Escolha inexistente',lambda s:s['choice'].update(option='nao_existe'))
        probe('Inventário corrente esvaziado',lambda s:s['snapshot']['inventory_and_economy'].update(retained=[],obtained=[],current_delta={}))
        probe('Saldo fictício',lambda s:s['snapshot']['inventory_and_economy'].update(monetary_exact_amounts='100000 moedas confirmadas'))
        probe('Equipamento removido',lambda s:s['snapshot'].update(preferred_equipment={}))
        probe('Teurgia indevida',lambda s:s['snapshot'].update(arcane_progress={'teurgia_de_guarda':{'status':'DOMINIO_TOTAL','focus_owned':True}}))
        probe('Locais apagados',lambda s:s['snapshot'].update(discovered_locations=[]))
        probe('Eventos apagados',lambda s:s['snapshot'].update(events=[]))
        probe('Pendências apagadas',lambda s:s['snapshot'].update(pending=[]))
        probe('Identidade NPC alterada',lambda s:s['snapshot']['characters'][1].update(role='rainha de Auren'))
        probe('Autorização inventada',lambda s:s['choice'].update(literal='eu aceito qualquer missão',intent='aceitar missão'))
        probe('Revisão superficial',lambda s:s['audit']['excellence'].update(module_reviews={k:'ok' for k in e.MODULES}))
        probe('Nerf autoatestado',lambda s:(s.update(prose=s['prose'].replace('Havia uma pequena seta','CREATION entrou em cooldown. Havia uma pequena seta')),s['audit'].update(reviewed_flags=['Possível nerf na prosa; leitura obrigatória'])))
        for tag,builder in [('A25',prior.make_a25),('A26',prior.make_a26),('A27',prior.make_a27)]:
            s=adapter(a,tag,builder)
            if tag=='A26':
                bad=copy.deepcopy(s);bad['choice']['literal']='autorização diferente'
                try:g.validate_submission(a,bad)
                except (RuleError,KeyError,TypeError,ValueError) as exc:probes['Continuação sem literal autorizado']={'blocked':True,'reason':str(exc)}
                else:probes['Continuação sem literal autorizado']={'blocked':False}
            p=a/g.INBOX/(s['chapter']+'.json');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(g.encode(s))
            assert len(g.process(a))==1 and g.process(a)==[]
            pack=g.packet(a);assert pack['last_literal']==s['prose']
            state=pack['director']['state']
            result[tag]=dict(words=pack['current_story']['editorial_metrics']['narrative_words'],day=pack['current_story']['chapter']['narrative_day_index'],head=pack['head_sha256'],world_progress=state['fronts']['front_canais']['progress'],ledger=len(state['economy_ledger']),change_receipts=len(state['change_history']),menu=len(pack['menu']['options']))
        final=g.packet(a)
        assert final['pacing']['rolling_mean']==5016
        assert final['director']['state']['fronts']['front_canais']['progress']==2
        assert final['director']['state']['economy_current_balance'] is None
        assert any(x['quantity']==3 and x['kind']=='receive' for x in final['director']['state']['economy_ledger'])
        assert final['inventory_baseline']==g.packet(ROOT)['inventory_baseline']
        assert final['canonical_context']==g.packet(ROOT)['canonical_context']
        s=adapter(b,'B25',prior.make_b25);g.apply(b,s);alt=g.packet(b)
        assert alt['director']['state']['fronts']['front_canais']['progress']==0 and not any(x['name']=='Barek Dol' for x in alt['current_story']['characters'])
        result['B25']=dict(words=alt['current_story']['editorial_metrics']['narrative_words'],head=alt['head_sha256'],world_progress=0,menu=len(alt['menu']['options']))
        assert len(probes)==21 and all(x['blocked'] for x in probes.values()),probes
        assert g.verify(ROOT)==original
        out=dict(status='PASS_EXPERIMENT_ONLY',official=original,source_commit='53b3701f0ec05ca43ca4e0d60ee3456231f54baa',chapters=result,probes=probes,blocked=len(probes),day9=final['pacing'],known_new_coins=3,global_balance=None,notes='Exact previous prose, updated review receipts and structured ledger only in temporary copies. Prior literary score not independently improved. No official choices, story or canon changed.')
        (HERE/'RESULTADO_REPLAY.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
