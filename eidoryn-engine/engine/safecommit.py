"""Production-oriented local commit gate around the v3 chronicle.

A write is atomic only inside the local SQLite database; distributed/cloud
exactly-once semantics still require a backend deployment and integration tests.
"""
from __future__ import annotations
import json,hashlib
from pathlib import Path
from chronicle import submit,connect,get,RuleError,calendar_display,info,replay_verify
from travel import validate_travel

FORBIDDEN=('system_prompt','api_key','service_role','password','token','credential')

def normalize(payload):
    if not isinstance(payload,dict):raise RuleError('Turno deve ser objeto')
    if not isinstance(payload.get('scene'),dict):raise RuleError('Cena ausente')
    if not isinstance(payload.get('events'),list):raise RuleError('Lista events inválida')
    if len(json.dumps(payload,ensure_ascii=False))>350000:raise RuleError('Payload maior que o limite')
    for e in payload['events']:
        if not isinstance(e,dict):raise RuleError('Evento deve ser objeto')
        if e.get('kind')=='new_entity':
            ent=e.get('payload',{}).get('entity',{})
            if not isinstance(ent,dict) or not ent.get('id','').startswith(('loc_','npc_','fac_','item_')):
                raise RuleError('Nova entidade exige prefixo persistente')
    # Avoid leaking credential-looking keys through the event payload.
    if any(k in json.dumps(payload['events']).lower() for k in FORBIDDEN):
        raise RuleError('Evento contém marcador de credencial bloqueado')
    return payload

def commit(db,payload):
    normalize(payload)
    # chronicle.submit validates travel inside its BEGIN IMMEDIATE transaction.
    return submit(db,payload)
