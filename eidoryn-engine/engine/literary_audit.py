"""Editorial preflight for Eidoryn: deterministic canonical skills check and advisory literary signals.

Does not score prose mechanically or auto-retcon scenes. No API, no side effects.
"""
from __future__ import annotations
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_IDS = {'skill_sky','skill_gap','skill_bond','skill_matter','skill_vault'}

class PolicyError(ValueError): pass

def audit_power_sources(root:Path=ROOT) -> dict:
    """Block publication when a rebuild source still contradicts an inaugural power."""
    policy=json.loads((root/'data/policies/power_contract_v4_2.json').read_text(encoding='utf8'))
    pack=json.loads((root/'data/worldpack_v3.json').read_text(encoding='utf8'))
    seed=json.loads((root/'data/world_seed_v2.json').read_text(encoding='utf8'))
    errors=[]
    if len(policy.get('skills',[]))!=5 or {x['id'] for x in policy['skills']} !=SKILL_IDS:
        errors.append('A política deve conter exatamente os cinco poderes inaugurais.')
    if {x['id'] for x in pack['skills']}!=SKILL_IDS:
        errors.append('O pack ativo tem poderes diferentes do pacto.')
    dragon_pack=next((s for s in pack['skills'] if s['id']=='skill_bond'),{})
    dragon_seed=next((e for e in seed['entities'] if e['id']=='skill_bond'),{})
    regen=(root/'scripts/rebuild_seed_and_pack.py').read_text(encoding='utf8')
    text=(' '.join([str(dragon_pack.get('promise','')),str(dragon_pack.get('rule','')),
                    str(dragon_seed.get('lore',{}).get('summary',''))])).lower()
    if 'comand' not in text or 'comand' not in regen.lower():
        errors.append('DRAGON LORD não garante comando efetivo em todas as fontes.')
    bad=['candidato ao seu comando','não à obediência incondicional','cooperação permanente pode exigir vínculo']
    if any(x in text or x in regen.lower() for x in bad):
        errors.append('Um arquivo-fonte ainda introduz condição para comandar dragões.')
    for source in ['engine/director.py','engine/runner.py']:
        s=(root/source).read_text(encoding='utf8')
        if '09_DIRECAO_LITERARIA_OP_V4_2.md' not in s:
            errors.append(f'{source} não carrega o adendo OP.')
    return {'passed':not errors,'errors':errors,'version':policy['policy_version']}

def review_scene(prose:str, *, options:list[str]|None=None, skill_id:str|None=None)->dict:
    """Soft editorial audit: highlights for a human editor; never declares scene canon."""
    if not isinstance(prose,str): raise TypeError('prose must be str')
    options=options or []
    warnings=[]
    if len(prose.strip())<500: warnings.append('Cena curta: verificar se a ação foi vivida em vez de resumida.')
    if len(options)>5: warnings.append('Muitas escolhas: verificar se realmente correspondem a bifurcações.')
    stripped=[re.sub(r'^\s*[-*0-9.]+\s*','',a.strip().lower()) for a in options]
    if len(set(stripped))<len(stripped):warnings.append('Opções duplicadas ou indistinguíveis.')
    if prose.count('—') == 0 and len(prose)>1200:
        warnings.append('Sem diálogo direto: conferir se a cena depende de pessoas que deveriam falar.')
    repeticoes={k:len(re.findall(re.escape(k),prose.lower())) for k in
               ['ele sorriu','houve um silêncio','o mundo prendeu a respiração','por algum motivo']}
    if any(v>=3 for v in repeticoes.values()):
        warnings.append('Repetições de expressões pouco específicas: revisão de estilo recomendada.')
    if skill_id=='skill_bond' and re.search(r'precis(?:ava|a) (?:ganhar a confiança|provar seu valor) (?:dos|aos) dragões para comand',prose.lower()):
        warnings.append('Possível nerf de DRAGON LORD: comando não exige confiança nem prova.')
    return {'warnings':warnings,'passed_preflight':not any('Possível nerf' in x for x in warnings),
            'note':'Sinais editoriais não substituem leitura humana; não confirmam salvamento.'}
