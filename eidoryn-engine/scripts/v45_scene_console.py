#!/usr/bin/env python3
"""Offline read-only scene plan. Nothing here writes to Drive or the canon.

Example:
 python scripts/v45_scene_console.py --checkpoint campaign/current_checkpoint.json \
   --chapter cap003 --location loc_dois_sinos --day 19 --minute 1268 \
   --intent 'Observar a hospedaria' --include-drafts
"""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from world_director_v45 import load_registry,check_registry_against_checkpoint,prepare_scene,wonder_candidates

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--checkpoint',required=True)
    p.add_argument('--registry',default=str(ROOT/'data/v45/world_registry.json'))
    p.add_argument('--chapter',required=True)
    p.add_argument('--location',required=True)
    p.add_argument('--day',type=int,required=True)
    p.add_argument('--minute',type=int,required=True)
    p.add_argument('--intent',required=True)
    p.add_argument('--include-drafts',action='store_true')
    p.add_argument('--view',choices=['director','player'],default='director')
    a=p.parse_args()
    cp=json.loads(Path(a.checkpoint).read_text(encoding='utf-8'))
    reg=load_registry(a.registry)
    check=check_registry_against_checkpoint(reg,cp)
    data=prepare_scene(reg,chapter=a.chapter,location_id=a.location,day=a.day,minute=a.minute,
                       player_intent=a.intent,include_drafts=a.include_drafts,view=a.view)
    if a.view=='director':data['discoverable_wonders']=wonder_candidates(reg,a.location,include_drafts=a.include_drafts)
    data['checkpoint_guard']=check
    print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
