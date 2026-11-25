"""Re-run unchanged experimental literature through prepared runtime rounds.
No official narrative, choices, dates, or items are created. Synthetic timing windows only.
"""
import copy,json,tempfile
from pathlib import Path
import replay as prior
from eidoryn import github_store as g, runtime as r, guardian as q
from eidoryn.core import digest
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
prior.ROOT=ROOT;prior.HERE=HERE;prior.prior.ROOT=ROOT;prior.prior.HERE=HERE
def adapt(root,tag,builder):
    old=g.load_head(root)[3];sub=prior.adapter(root,tag,builder);s=sub['snapshot'];audit=sub['audit'];prose=sub['prose'];audit['editorial_version']='1.7.0'
    sub['choice']['intent']=sub['choice']['literal']
    req=dict(schema='eidoryn/round-request/1.0',chapter=sub['chapter'],expected_head_sha256=sub['expected_head_sha256'],choice=copy.deepcopy(sub['choice']))
    g.put(root,r.REQUEST+sub['chapter']+'.json',g.encode(req))
    assert len(r.prepare_pending(root))==1 and r.prepare_pending(root)==[]
    prep=g.obj(root,r.PREP+sub['chapter']+'.json')
    start=q.scene_minute(old['last_scene']);end=q.scene_minute(s['last_scene'])
    def Q(anchor):
        return next(x.strip() for x in prose.splitlines() if anchor.casefold() in x.casefold())
    anchors={
      'A25':{'new_knowledge':['Nilo cantarolava enquanto','Não sabia se aquele assunto era o aviso de Isera'],'events':['Ele desceu e aceitou a diária','O ruído do rio não lhe roubou o sono'],'discovered_locations':['A casa que encontrou tinha','À tarde, atravessou o comércio']},
      'A26':{'new_knowledge':['Chegou um aviso ontem','A sua cópia é útil, mas não é a peça','O Anel de Aprendizado relacionou','Orvald, provavelmente amanhã'],'events':['Elion acertou uma pequena tarifa','Isera me indicou seu nome','O bloco deixou a prancha'],'discovered_locations':['O responsável pelo moinho estava agachado','No balcão das cargas']},
      'A27':{'new_knowledge':['Meu pai também dizia','Ilva limpou outra letra','um halo surgiu ao redor da cerâmica','o pequeno grupo partiu'],'events':['Tomel emprestou-lhe o instrumento outra vez','copiou os nomes tal como conseguiu lê-los','o pequeno grupo partiu','entregou três moedas iguais a Elion','A luz clara atravessou a janela'],'discovered_locations':['Seguiu o som até uma pequena praça','Perto de uma passarela','No pátio da oficina']},
      'B25':{'new_knowledge':['Ele indicou a saída pública',''],'events':['Ele comeu parte das provisões'],'discovered_locations':['Havia um pequeno recuo gramado']}
    }[tag]
    facts=[]
    for field in ('new_knowledge','events','discovered_locations'):
        for j,text in enumerate(s[field][len(old[field]):]):
            anchor=anchors[field][j];classification='observation'
            if field=='new_knowledge' and ((tag=='A25' and j==1) or (tag=='A26' and j in (0,1,3)) or (tag=='A27' and j in (0,1)) or tag=='B25'):classification='rumor'
            facts.append(dict(id=tag+'_'+field+'_'+str(j),field=field,index=len(old[field])+j,text=text,classification=classification,confidence='medium' if classification=='rumor' else 'high',at=end,evidence=Q(anchor),source=tag+' prosa experimental, registro no encerramento',basis='Trecho da cena; relato permanece relato, registro no encerramento não é horário exato do acontecimento.'))
    moveanchor={'A25':'A casa que encontrou tinha','A26':'O responsável pelo moinho estava agachado','A27':'Ele guardou a informação e voltou para o salão de Merna','B25':'Perto do fim da rua, encontrou a saída'}[tag]
    # For this historical replay we only know endpoint windows, not exact walk times.
    moves=[dict(id=tag+'_move',**{'from':old['last_scene']['location'],'to':s['last_scene']['location']},depart=start,arrive=end,means='a pé',source='janela do episódio experimental, não duração medida do percurso',route_description='Deslocamento local narrado em Três Moinhos; horários-limite do capítulo',scope='local',metrics=None,evidence=Q(moveanchor))]
    economy=audit['guardian']['economy'];links=[]
    for i,x in enumerate(economy):
        kind=x['kind'];item=x['item'];path='inventory/payment'
        if tag=='B25':path='consumption_only'
        elif kind=='borrow' and 'chave' in item:path='inventory/current_delta/third_party_documents'
        elif kind=='receive' and 'tira' in item:path='inventory/obtained'
        elif kind=='receive' and 'moedas' in item:path='inventory/new_items'
        elif kind in ('borrow','return') and 'instrumento' in item:
            path='temporary_custody'
            if kind=='return':x['evidence']=Q('Elion aceitou-as, agradeceu e devolveu o instrumento ao proprietário')
        links.append(dict(id=tag+'_econ_'+str(i),index=i,entry_sha256=digest(x),basis='Operação descrita na cena experimental; sem saldo global.',item_id='item_'+digest(item)[:16],path=path))
    worldlinks=[dict(id=tag+'_world_'+str(i),index=i,entry_sha256=digest(x),basis='Relato ou observação de ação dos responsáveis locais, não conclusão da perícia.') for i,x in enumerate(audit['guardian']['world_events'])]
    audit['runtime']=dict(preparation_sha256=prep['preparation_sha256'],review_steps=r.STEPS[11:14],facts=facts,moves=moves,economy_links=links,world_links=worldlinks,agenda_actions=[],domain_actions=[])
    return sub
def main():
    original=g.verify(ROOT);res={}
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/'a';b=Path(tmp)/'b';prior.prior.clone(a);prior.prior.clone(b)
        for root,tag,builder in [(a,'A25',prior.prior.make_a25),(a,'A26',prior.prior.make_a26),(a,'A27',prior.prior.make_a27),(b,'B25',prior.prior.make_b25)]:
            s=adapt(root,tag,builder);g.put(root,g.INBOX+s['chapter']+'.json',g.encode(s))
            assert len(g.process(root))==1 and g.process(root)==[] and r.prepare_pending(root)==[]
            p=g.packet(root);st=p['runtime']['state'];assert p['last_literal']==s['prose'];g.verify(root)
            res[tag]=dict(head=p['head_sha256'],words=p['current_story']['editorial_metrics']['narrative_words'],runtime_events=len(st['event_ids']),typed_facts=len(st['facts']),ledger_entries=len(p['director']['state']['economy_ledger']),world_progress=p['director']['state']['fronts']['front_canais']['progress'],menu_options=len(p['menu']['options']),prep=st['last_execution']['preparation_sha256'])
        final=g.packet(a);alt=g.packet(b)
        assert final['pacing']['rolling_mean']==5016 and final['director']['state']['fronts']['front_canais']['progress']==2
        assert final['director']['state']['economy_current_balance'] is None
        assert final['inventory_baseline']==g.packet(ROOT)['inventory_baseline'] and final['canonical_context']==g.packet(ROOT)['canonical_context']
        assert alt['director']['state']['fronts']['front_canais']['progress']==0 and not any(x['name']=='Barek Dol' for x in alt['current_story']['characters'])
        assert g.verify(ROOT)==original
        out=dict(status='PASS_EXPERIMENT_ONLY',base=original,chapters=res,words=sum(x['words'] for x in res.values()),note='Same experimental prose, reconstructed audit receipts only; endpoint windows are not exact walking durations. No independent literary score. No official story modified.')
        (HERE/'RESULTADO.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
