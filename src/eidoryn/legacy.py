"""Read-only bridge to the original v4.6 archive; never promotes historical drafts."""
import json,sys
from pathlib import Path
from .core import bytes_hash,require

def recover(root):
    root=Path(root).resolve(); engine=root/'eidoryn-engine'; manifest=json.loads((root/'MANIFESTO_SHA256_V4_6.json').read_text()); verified=[]
    for entry in manifest['files']:
        p=(root/entry['path']).resolve();require(p.is_relative_to(root) and p.is_file(),'Arquivo de base ausente/inseguro: '+entry['path']);require(p.stat().st_size==entry['bytes'] and bytes_hash(p.read_bytes())==entry['sha256'],'Base alterada: '+entry['path']);verified.append(entry['path'])
    head=json.loads((root/'checkpoints/HEAD.json').read_text()); checkpoint=(root/'checkpoints/09_CHECKPOINT_CANONICO.json').read_bytes(); cp=json.loads(checkpoint);require(head['revision']==cp['revision'] and head['checkpoint_sha256']==cp['checkpoint_sha256'] and head['file_hashes']['checkpoint_bytes_sha256']==bytes_hash(checkpoint),'Checkpoint divergente')
    idx=json.loads((root/'docs/05_INDICE_RASCUNHOS_V4_5.json').read_text()); require(idx['canon_revision']==head['revision'] and idx['checkpoint_sha256']==head['checkpoint_sha256'],'Índice divergente'); drafts=[]
    for d in idx['drafts']:
        require(d['status']=='DRAFT_NON_CANON','Classificação histórica alterada'); p=engine/'campaign/drafts'/d['file_name'];require(bytes_hash(p.read_bytes())==d['sha256'],'Rascunho histórico adulterado'); drafts.append({'id':d['id'],'path':str(p.relative_to(root)),'sha256':d['sha256'],'classification':'RASCUNHO','end_scene':d['end_scene']})
    cap=engine/'campaign/drafts'/idx['drafts'][-1]['continuity_file_name'];require(bytes_hash(cap.read_bytes())==idx['drafts'][-1]['continuity_sha256'],'Continuidade histórica divergente')
    prose=root/'campaign/confirmed/capitulo_cap001.md';require(bytes_hash(prose.read_bytes())==head['file_hashes']['cap001_md_sha256'],'Capítulo canônico adulterado')
    events=root/'campaign/confirmed/eventos_cap001.json';require(bytes_hash(events.read_bytes())==head['file_hashes']['cap001_events_sha256'],'Eventos históricos adulterados')
    sys.path.insert(0,str(engine/'engine'))
    try:
        from epic_memory_v46 import load_campaign,layered_view
        campaign=load_campaign(); layers=layered_view(campaign)
    finally: sys.path.pop(0)
    sources=[('world_seed_v2.json','entities'),('worldpack_v3.json','additional_entities'),('world_extension_v3.json','additional_entities'),('v4/world_extension_v4.json','entities')]; entities={}
    for f,key in sources:
        for e in json.loads((engine/'data'/f).read_text())[key]:
            require(e['id'] not in entities,'ID histórico duplicado');entities[e['id']]={'source':f,'kind':e['kind'],'name':e['name']}
    contract=json.loads((engine/'data/policies/power_contract_v4_2.json').read_text());from .arcane import SKILLS
    require({x['name'] for x in contract['skills']}==SKILLS,'Contrato de poderes divergente')
    return {'power_contract':contract,'schema':'eidoryn/legacy-recovery/5','official_campaign_locked':True,'historical_authority':'Drive HEAD/checkpoint verified against frozen v4.6 package; refresh remote before future use','manifest_verified':len(verified),'entity_count':len(entities),'entity_registry':entities,'head':head,'canon':{'checkpoint':cp,'literal_path':str(prose.relative_to(root)),'literal_sha256':bytes_hash(prose.read_bytes()),'events_path':str(events.relative_to(root))},'drafts':drafts,'latest_draft_context':layers,'not_promoted':True,'external_persistence':'PENDENTE'}
