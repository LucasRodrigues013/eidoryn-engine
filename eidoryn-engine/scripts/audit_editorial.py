"""CLI to audit active Eidoryn source and optionally a draft scene, offline."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from literary_audit import audit_power_sources,review_scene
p=argparse.ArgumentParser(description='Audit Eidoryn v4.2 canonic powers and draft')
p.add_argument('--draft',type=Path,help='UTF-8 scene to review')
p.add_argument('--skill',choices=['skill_sky','skill_gap','skill_bond','skill_matter','skill_vault'])
a=p.parse_args()
result={'power_sources':audit_power_sources()}
if a.draft:result['draft_review']=review_scene(a.draft.read_text(encoding='utf8'),skill_id=a.skill)
print(json.dumps(result,ensure_ascii=False,indent=2))
sys.exit(0 if result['power_sources']['passed'] else 2)
