#!/usr/bin/env python3
"""EIDORYN WORLD PULSE v2.0 — propostas causais para o mundo fora da cena.

Determinístico; NÃO gera fatos canônicos nem roda em background.
Consulta a data e o estado local e propõe situações plausíveis para narrador
selecionar/validar antes de gravar alterações no ledger.
"""
from __future__ import annotations
import argparse, json, hashlib
from pathlib import Path
from chronicle import connect, db_session, get, PACK, SEED, EXTENSION, calendar_display

PALETTE={
 'Primavera':['chuva suave no fim da madrugada','vento de rio e céu claro','manhã úmida com neblina','ar ameno e nuvens altas'],
 'Verão':['sol forte de manhã','trovoadas isoladas ao longe','calor seco entre nuvens','vento quente'],
 'Outono':['folhas secas ao longo das ruas','bruma leve no amanhecer','tarde com vento frio','céu nublado e ar agradável'],
 'Inverno':['ar gelado e céu azul','nuvens baixas','geada nos campos','chuva fria ao amanhecer'],
 'Interstício':['uma luz dourada de fim de ciclo','silêncio incomum no amanhecer','vento com odor de mar','nuvens que percorrem as duas luas']
}
LOCAL_COLOR={
 'reg_valemir':['carroças se acumulam perto da alfândega','uma padaria testa uma receita nova','um ferreiro conserta eixos de carroça','uma escola de escrita abre as portas'],
 'reg_caldria':['marinheiros discutem condições de vento','pescadores separam redes','carregadores negociam pagamento','um farol pede manutenção'],
 'reg_letha':['jardineiros cuidam das pontes de raiz','uma assembleia discute direitos de água','crianças aprendem nomes de pássaros','uma família prepara uma festa do bosque'],
 'reg_dravun':['uma equipe testa uma nova bigorna','mensageiros descem do passo de neve','mineiros discutem segurança','artesãos organizam uma feira'],
 'reg_novacria':['estudantes esperam na porta de uma academia','um bonde de cristal atrasa','artífices discutem uma patente','trabalhadores organizam uma assembleia'],
 'reg_namar':['caravanas ajustam o horário pelo calor','astrônomos medem as posições das luas','um mercado de tecidos muda de rua','uma equipe limpa um aqueduto'],
 'reg_talassar':['pequenos barcos cruzam os canais','pescadores negociam marés com vizinhos','um coral é protegido por mergulhadores','estaleiros tratam madeira'],
 'reg_asterfall':['um observatório compara mapas do céu','viandantes discutem a estrada antiga','a torre recebe visitantes curiosos','uma equipe cataloga fragmentos de pedra'],
 'reg_veil':['cartógrafos admitem que não sabem o que há além da rota']
}

def pick(key, arr):
    h=int(hashlib.sha256(key.encode('utf8')).hexdigest()[:16],16)
    return arr[h%len(arr)]

def pulse(db,location_id='loc_passagem'):
    pack=json.loads(PACK.read_text(encoding='utf8'))
    seed=json.loads(SEED.read_text(encoding='utf8'))
    extension=json.loads(EXTENSION.read_text(encoding='utf8'))
    entries=seed['entities']+pack['additional_entities']+extension['additional_entities']
    idx={e['id']:e for e in entries}
    if location_id not in idx or idx[location_id]['kind']!='location':
        raise ValueError('Local de cena inexistente')
    region=idx[location_id]['lore'].get('region_id')
    with db_session(db) as c:
        day=int(get(c,'day'))
        minute=int(get(c,'minute'))
        revision=int(get(c,'revision'))
        state=get(c,'status')
        clocks=[dict(r) for r in c.execute('SELECT * FROM clocks WHERE completed=0 ORDER BY id')]
    date=calendar_display(day,minute)
    dk=f'EIDORYN|{day}|{location_id}|{revision}'
    weather=pick(dk+'weather',PALETTE[date['season']])
    street=pick(dk+'street',LOCAL_COLOR.get(region,LOCAL_COLOR['reg_valemir']))
    # Favor causally plausible agendas over random plot twists.
    public_clocks=[x for x in clocks if x['visibility']=='public']
    faction_suggestions=[]
    for x in public_clocks:
        # World pulse is an editorial hint only. No timer advancement, no NPC facts.
        faction_suggestions.append({'thread_id':x['id'],'thread':x['name'],
             'possible_development':'reunião, resposta ou negociação motivada por acontecimento anterior',
             'requires':'confirmação de causalidade, deslocamento e tempo antes de registrar',
             'current_progress':x['progress'],'total':x['total']})
    return {'world':'EIDORYN','revision':revision,'status':state,'date':date,'location_id':location_id,'region_id':region,
       'scene_color':{'weather_suggestion':weather,'everyday_life_suggestion':street},
       'faction_agendas':faction_suggestions[:3],
       'authority':'PROPOSAL_ONLY: nenhuma atividade sugerida é fato canônico até ser observada/validada em cena e gravada no ledger.',
       'does_not_change_state':True}

if __name__=='__main__':
    pa=argparse.ArgumentParser()
    pa.add_argument('--db',default=str(Path(__file__).resolve().parents[1]/'eidoryn_v2.sqlite3'))
    pa.add_argument('--location',default='loc_passagem')
    args=pa.parse_args()
    print(json.dumps(pulse(args.db,args.location),ensure_ascii=False,indent=2))
