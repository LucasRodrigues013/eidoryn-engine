"""Route sanity checks for mundane movements, not a railroad for supernatural powers."""
from __future__ import annotations
import json
from pathlib import Path
from chronicle import ROOT,RuleError

ATLAS=json.loads((ROOT/'data/cartography_v2.json').read_text(encoding='utf8'))
ROUTES={(r['from'],r['to']):r['road_km'] for r in ATLAS['routes']}
ROUTES.update({(b,a):km for (a,b),km in list(ROUTES.items())})
# Distances known by road, do not equate map pixels with kilometers.
# Moving to unknown location requires a declared estimate; no invented teleportation.
DAY_KM={'a pé':25,'caminhando':25,'caminhada':25,'caravana':30,'carroça':35,'cavalo':65,'montaria':65,'navio':160,'barco':90}


def validate_travel(c,events,scene):
    for e in events:
        if e.get('kind')!='move':continue
        p=e['payload'];entity=p['entity_id']
        r=c.execute('SELECT value FROM state WHERE entity=? AND key=?',(entity,'location')).fetchone()
        from_id=json.loads(r['value']) if r else None
        to_id=p['to'];means=str(p.get('means','')).casefold().strip()
        duration=p['duration_minutes']
        if from_id==to_id:continue
        route=ROUTES.get((from_id,to_id))
        magic_terms=('portal','teleporte','magia','dragão','dragao','metamorfose','voo arcano','creation','time stop')
        if any(x in means for x in magic_terms):
            if not p.get('travel_evidence'):
                raise RuleError('Deslocamento sobrenatural requer travel_evidence narrativo específico')
            continue
        rate=DAY_KM.get(means)
        if rate is None:
            raise RuleError('Meio de deslocamento novo requer velocidade aprovada no cânone')
        if route is None:
            route=p.get('estimated_distance_km')
            if not isinstance(route,(int,float)) or route<=0 or not p.get('travel_evidence'):
                raise RuleError('Rota não cartografada requer estimativa positiva + evidência de trajeto')
        expected=route/rate*1440
        if duration < expected*0.75:
            raise RuleError('Viagem rápida demais para distância e meio declarados')
        if entity=='pc_main':
            # The clock must move far enough to cover a trip, including day rollover.
            now=c.execute("SELECT value FROM meta WHERE key='day'").fetchone()
            minute=c.execute("SELECT value FROM meta WHERE key='minute'").fetchone()
            available=(scene['day']-int(now['value']))*1440 + (scene['minute']-int(minute['value']))
            if duration>available:
                raise RuleError('Viagem do protagonista dura mais que o tempo transcorrido na cena')
