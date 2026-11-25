"""Isolated audit: acceptance is not an assertion of semantic correctness."""
import sys,copy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests_v5'))
from test_guardian import GuardianTests
from eidoryn import github_store as g,guardian as q
from eidoryn.core import RuleError
results=[]
def probe(name,fn):
    f=GuardianTests(); f.setUp()
    try:
        g.validate_submission(f.r,f.sub)
        before=g.verify(f.r)
        try:
            detail=fn(f)
            outcome='ACCEPTED'
        except (ValueError,KeyError,TypeError,OSError) as exc:
            detail=str(exc); outcome='BLOCKED'
        results.append(dict(name=name,result=outcome,detail=detail))
    finally:f.tearDown()
def mutate(fn):
    def run(f):
        s=copy.deepcopy(f.sub);fn(s,f)
        g.validate_submission(f.r,s)
        return 'validate_submission retornou sem erro; nada persistido.'
    return run
def module_metadata(f):
    m=g.obj(f.r,g.MOTOR);m.update(runtime_module='inexistente',editorial_module='inexistente',guardian_module='inexistente')
    g.put(f.r,g.MOTOR,g.encode(m),True)
    return g.verify(f.r)
probe('Manifesto com módulos de execução inexistentes',module_metadata)
def conflicting_choice(s,f):
    menu=g.load_head(f.r)[4]
    s['choice'].update(option=menu['options'][0]['id'],literal='Quero exclusivamente a segunda alternativa.',intent='Fazer outra coisa.')
probe('ID de escolha, literal e intenção incompatíveis',mutate(conflicting_choice))
def teleport(s,f):
    s['snapshot']['last_scene']['location']='Observatório de Asterfall, Névora'
    s['snapshot']['episode_timing']['closing']=copy.deepcopy(s['snapshot']['last_scene'])
probe('Local final distante sem viagem ou passagem de tempo',mutate(teleport))
def duplicate_reward(s,f):
    s['audit']['guardian']['economy']=[dict(kind='receive',item='baú de ouro',quantity=2,unit='baú',party='NPC inventado',custody='posse',evidence=f.quote)]*2
probe('Recompensa duplicada sem aquisição narrada, com trecho alheio',mutate(duplicate_reward))
def weak_receipt(s,f):
    n=s['snapshot']['characters'][1]; old=n['role'];n['role']='rainha de Auren'
    s['audit']['guardian']['changes']=[dict(path='characters/'+q.norm(n['name'])+'/role',before=old,after=n['role'],kind='update',reason='Alegação sem fundamento na cena',evidence=f.quote)]
probe('Identidade alterada com recibo e evidência irrelevante',mutate(weak_receipt))
def unrecognized_nerf(s,f):
    s['prose']+=' CREATION deixou de funcionar por sete dias.'
probe('Nerf sem expressão lexical conhecida',mutate(unrecognized_nerf))
def repeated_front(s,f):
    a=s['audit']['guardian'];a['front_reviews'][0]['decision']='advance'
    x=dict(front='front_canais',actor='npc_isera_vigia_canais',day=8,delta=1,cause='Teste de causa',effect='Mesmo efeito duplicado',visibility='observed',evidence=f.quote,elion_required=False)
    a['world_events']=[x,copy.deepcopy(x)]
probe('Mesmo avanço de frente contado duas vezes',mutate(repeated_front))
def disguised_convergence(s,f):
    for o in s['next_menu']['options']:
        o['intent']='Investigar obrigatoriamente a mesma relíquia por '+o['id']
        o['gain']='Acesso à relíquia por '+o['id']
        o['risk']='Risco da mesma investigação por '+o['id']
        o['consequence']='Aceitar missão da relíquia por '+o['id']
probe('Quatro alternativas formalmente diferentes mas convergentes',mutate(disguised_convergence))
def unsupported_knowledge(s,f):
    s['snapshot']['new_knowledge'].append('Elion sabe que a Sexta Lei é uma arma ancestral e conhece todos os segredos do Observador.')
probe('Conhecimento novo sem fonte narrativa',mutate(unsupported_knowledge))
def bad_resume(f):
    p=g.obj(f.r,g.RESUME);p['head_sha256']='0'*64;g.put(f.r,g.RESUME,g.encode(p),True)
    return g.verify(f.r)
probe('RESUME com hash divergente (controle positivo de bloqueio)',bad_resume)
report=dict(status='DIAGNOSTIC_ONLY',main_base='fbd0fe1bc254a49dd9ed9a36f417d641e43a9fc3',results=results,accepted=sum(x['result']=='ACCEPTED' for x in results),blocked=sum(x['result']=='BLOCKED' for x in results),note='Amostras sintéticas em fixtures descartáveis. Não alteram história oficial. Testam lacunas de validação, não provam falha em prosa real.')
print(json.dumps(report,ensure_ascii=False,indent=2))
(ROOT/'docs/experiments/integracao-1.6.1/RESULTADO.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
