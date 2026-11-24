#!/usr/bin/env python3
"""Print a read-only epic scene context. Not a ChatGPT autohook or scene writer."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from epic_scene_v46 import prepare_adventure_scene

def main():
 p=argparse.ArgumentParser(description='EIDORYN v4.6 epic director (read-only)')
 p.add_argument('--chapter',default='cap005')
 p.add_argument('--location',default='loc_dois_sinos')
 p.add_argument('--day',type=int,default=21)
 p.add_argument('--minute',type=int,default=450)
 p.add_argument('--intent',required=True)
 p.add_argument('--view',choices=['director','player'],default='director')
 p.add_argument('--recent-genres',default='',help='comma separated genres, for advisory signal')
 a=p.parse_args()
 data=prepare_adventure_scene(chapter=a.chapter,location_id=a.location,day=a.day,minute=a.minute,
       player_intent=a.intent,scene_genres=[x for x in a.recent_genres.split(',') if x],public_view=a.view=='player')
 print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
