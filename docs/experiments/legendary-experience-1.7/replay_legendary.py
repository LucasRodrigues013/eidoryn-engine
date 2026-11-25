"""Exact prose regression through 1.7.0, never official narrative."""
import json,tempfile
from pathlib import Path
import replay_runtime as prior
from eidoryn import github_store as g, runtime as r, legendary as l, guardian as q
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
prior.ROOT=ROOT;prior.HERE=HERE;prior.prior.ROOT=ROOT;prior.prior.HERE=HERE;prior.prior.prior.ROOT=ROOT;prior.prior.prior.HERE=HERE
def adapt(root,tag,builder):
    sub=prior.adapt(root,tag,builder);prose=sub['prose']
    def Q(anchor):return next(x.strip() for x in prose.splitlines() if anchor.casefold() in x.casefold())
    portraits={
      'A25':[('Merna','Chamava-se Merna',dict(distinctive_marks='mãos largas',attire='lenço cor de barro',bearing='olha os sapatos antes do rosto')),('Nilo','Nilo cantarolava enquanto',dict(skills=['canto doméstico'],age_years=None))],
      'A26':[('Adra','No balcão das cargas, uma mulher',dict(hair='grisalho',attire='avental com bolsos e barbante')),('Barek Dol','O responsável pelo moinho estava agachado',dict(species='dhorin',build='ombros largos',distinctive_marks='barba castanho-avermelhada rente e marca no nariz',attire='camisa azul e avental de couro')),('Edria','Chamava-se Edria',dict(personality='prática, concentrada no trabalho',goals=['terminar o ajuste antes do meio-dia']))],
      'A27':[('Tomel','O músico, que se apresentou como Tomel',dict(skills=['música','reparo de instrumentos'],goals=['preparar música para jantar de trabalhadores'])),('Luma','A menina pediu que ele mostrasse',dict(age_years=None,adult=False,goals=['ouvir uma canção estrangeira'])),('Ilva','Ela se apresentou como Ilva',dict(personality='não deseja título de guardiã',skills=['cuidado da inscrição por tradição familiar'])),('Remo','Um artífice de cabelos grisalhos',dict(hair='grisalho',skills=['trabalho de artífice']))],
      'B25':[('Varo','Um homem de ombros largos',dict(build='ombros largos',bearing='bate na borda dos potes antes de entregar'))]
    }[tag]
    records=[]
    for i,(name,anchor,fields) in enumerate(portraits):records.append(dict(id=tag+'_portrait_'+str(i),kind='profile',person=name,fields=fields,evidence=Q(anchor),basis='Traços efetivamente presentes na prosa experimental, idade desconhecida quando não declarada.'))
    daily={'A25':'Nilo cantarolava enquanto','A26':'Nilo perdeu. A galinha','A27':'Luma cantou uma das respostas','B25':'Um homem de ombros largos'}[tag]
    records.append(dict(id=tag+'_daily',kind='daily_life',impact='Convivência e vida cotidiana, sem compromisso automático.',evidence=Q(daily),basis='A cena apresenta interação humana, trabalho ou arte, sem impor vínculo.'))
    for i,x in enumerate(sub['audit']['guardian']['big_events']):
        records.append(dict(id=tag+'_epic_'+str(i),kind='epic_event',guardian_index=i,event_type=x['type'],impact=x['consequence'],evidence=x['evidence'],basis='Acontecimento já narrado e classificado pelo Guardian.'))
    reviews={k:dict(status='held',reason='A revisão desta amostra não declara realização adicional para '+k) for k in l.MODULES}
    reviews['companion_development']=dict(status='applied',reason='Convivência e voz individual existem sem recrutamento ou romance forçado.',evidence=Q(daily))
    if tag=='A27':reviews['wonder_fantasy']=dict(status='applied',reason='A demonstração de Cantaria produz fenômeno perceptível e experiência compartilhada.',evidence=Q('um halo surgiu ao redor da cerâmica'))
    sub['audit']['legendary']=dict(reviews=reviews,records=records)
    return sub
def main():
    before=g.verify(ROOT);results={}
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/'a';b=Path(tmp)/'b';prior.prior.prior.clone(a);prior.prior.prior.clone(b)
        for root,tag,builder in [(a,'A25',prior.prior.prior.make_a25),(a,'A26',prior.prior.prior.make_a26),(a,'A27',prior.prior.prior.make_a27),(b,'B25',prior.prior.prior.make_b25)]:
            s=adapt(root,tag,builder);g.put(root,g.INBOX+s['chapter']+'.json',g.encode(s));assert len(g.process(root))==1 and g.process(root)==[] and r.prepare_pending(root)==[]
            p=g.packet(root);st=p['legendary']['state'];assert p['last_literal']==s['prose'];assert st['company']=={} and st['romance']=={};g.verify(root)
            results[tag]=dict(words=p['current_story']['editorial_metrics']['narrative_words'],profiles=len(st['profiles']),moments=len(st['moments']),records=len(st['history']),menu=len(p['menu']['options']),front=p['director']['state']['fronts']['front_canais']['progress'])
        assert g.packet(a)['pacing']['rolling_mean']==5016
        assert results['A27']['profiles']==9 and results['B25']['profiles']==1
        assert results['A27']['front']==2 and results['B25']['front']==0
        assert g.verify(ROOT)==before
        out=dict(status='PASS_EXPERIMENT_ONLY',chapters=results,words=sum(v['words'] for v in results.values()),official=before,note='Exact prose from earlier experiment, no new romance, company, age, campaign facts or literary score. Portraits sourced only from prose. Recovered contacts are not reintroduced.')
        (HERE/'RESULTADO.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
