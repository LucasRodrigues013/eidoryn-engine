"""Private, token-protected local HTTP interface. NOT a hosted ChatGPT integration.
Start with: python -m uvicorn app.server:app --host 127.0.0.1 --port 8765
"""
from __future__ import annotations
import os,secrets,sys
from pathlib import Path
from typing import Optional
from fastapi import FastAPI,Header,HTTPException,Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from chronicle import info,RuleError,verify,connect
from continuity import scene_bundle,find_lore
from director import generate_and_commit
from media import render_saved_scene

TOKEN=os.getenv('EIDORYN_ACCESS_TOKEN','')
if len(TOKEN)<24:
    raise RuntimeError('EIDORYN_ACCESS_TOKEN must contain at least 24 chars; refuse to start unauthenticated server.')
DB=Path(os.getenv('EIDORYN_DB_PATH',str(ROOT/'private_data'/'eidoryn_v3.sqlite3')))
if not DB.exists():raise RuntimeError('Initialize campaign DB: python engine/chronicle.py init --db /path/to/data.sqlite3')
app=FastAPI(title='EIDORYN Engine v4 private gateway',docs_url=None,redoc_url=None,openapi_url=None)


def auth(authorization:Optional[str]=Header(None)):
    expected='Bearer '+TOKEN
    if not authorization or not secrets.compare_digest(authorization,expected):
        raise HTTPException(status_code=401,detail='Invalid bearer token')

class GenerateRequest(BaseModel):
    action:str=Field(min_length=1,max_length=4000)
    turn_id:Optional[str]=None
    skill_choice:Optional[str]=None
    protagonist_name:Optional[str]=None
    protagonist_profile:Optional[dict[str,str]]=None
    choices_count:int=Field(default=3,ge=0,le=8)

@app.get('/v1/status',dependencies=[Depends(auth)])
def status():return info(DB)

@app.get('/v1/context',dependencies=[Depends(auth)])
def context(q:str=''):return scene_bundle(DB,q,viewer='player')

@app.get('/v1/atlas',dependencies=[Depends(auth)])
def atlas(q:str=''):return find_lore(q,limit=20)

@app.get('/v1/verify',dependencies=[Depends(auth)])
def check():return verify(DB)

@app.get('/v1/turns/{turn_id}',dependencies=[Depends(auth)])
def get_turn(turn_id:str):
    with connect(DB) as c:
        r=c.execute('SELECT id,revision,day,minute,location,text,created_at FROM turns WHERE id=?',(turn_id,)).fetchone()
    if r is None:raise HTTPException(404,'No saved turn with this ID')
    return dict(r)

@app.get('/v1/turns/{turn_id}/image',dependencies=[Depends(auth)])
def get_image(turn_id:str):
    # A rendered image can only be accessed with bearer auth.
    from re import fullmatch
    if not fullmatch(r'[a-zA-Z0-9_-]{1,120}',turn_id):raise HTTPException(400,'Turn ID inválido')
    path=ROOT/'private_data'/'visual_assets'/(turn_id+'.png')
    if not path.exists():raise HTTPException(404,'Imagem não renderizada')
    return FileResponse(path,media_type='image/png')

@app.post('/v1/turns/{turn_id}/render',dependencies=[Depends(auth)])
def make_image(turn_id:str):
    try:return render_saved_scene(DB,turn_id,ROOT/'private_data'/'visual_assets')
    except RuleError as e:raise HTTPException(409,str(e))
    except Exception as e:raise HTTPException(503,'Falha ao renderizar: '+type(e).__name__)

@app.post('/v1/generate',dependencies=[Depends(auth)])
def generate(data:GenerateRequest):
    try:return generate_and_commit(DB,**data.model_dump(exclude={'action'}),action=data.action)
    except RuleError as ex:raise HTTPException(status_code=409,detail={'saved':False,'reason':str(ex),'message':'RASCUNHO NÃO SALVO; estado canônico inalterado'})
    except Exception as ex:
        # Never leak remote API errors, prompts or credentials to client.
        raise HTTPException(status_code=503,detail={'saved':False,'reason':type(ex).__name__,'message':'Falha de geração; nenhum turno foi confirmado'})

STATIC=ROOT/'app'/'static'
app.mount('/assets',StaticFiles(directory=str(STATIC)),name='assets')
@app.get('/')
def home():return FileResponse(STATIC/'index.html')
