"""Authenticated localhost API; do NOT expose directly to the public internet.

Install optional dependencies: pip install -r requirements.txt
Start: uvicorn integrations.local_api:app --host 127.0.0.1 --port 8765
"""
from __future__ import annotations
import os,sys,pathlib,secrets
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from runner import resume, generate_and_commit
from chronicle import RuleError
app=FastAPI(title='EIDORYN local API',version='3.0',docs_url=None,redoc_url=None)
DB=os.getenv('EIDORYN_DB',str(ROOT/'eidoryn_live.sqlite3'))

def require_token(authorization:str|None=Header(default=None)):
    token=os.getenv('EIDORYN_API_TOKEN')
    if not token or not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(401,'Autenticação não configurada')
    if not secrets.compare_digest(authorization[7:],token):raise HTTPException(401,'Credencial inválida')

class Message(BaseModel):message:str=Field(min_length=1,max_length=16000)
class Begin(Message):
    choice:str=Field(pattern='^[1-5]$')
    name:str=Field(min_length=1,max_length=80)

@app.get('/health')
def health():return {'service':'eidoryn-local','remote_persistence':False,'ready':bool(os.getenv('EIDORYN_API_TOKEN'))}
@app.get('/resume',dependencies=[Depends(require_token)])
def status():return resume(DB)
@app.post('/start',dependencies=[Depends(require_token)])
def start(data:Begin):
    try:return generate_and_commit(DB,data.message,choice=data.choice,name=data.name)
    except (RuleError,RuntimeError,ValueError) as e:raise HTTPException(409,str(e))
@app.post('/turn',dependencies=[Depends(require_token)])
def turn(data:Message):
    try:return generate_and_commit(DB,data.message)
    except (RuleError,RuntimeError,ValueError) as e:raise HTTPException(409,str(e))

@app.get('/',include_in_schema=False)
def home():return FileResponse(ROOT/'app'/'index.html')
@app.get('/map/{map_id}',include_in_schema=False)
def map_image(map_id:str):
    mapping={'world':'EIDORYN_ATLAS_CONHECIDO.png','starting':'ORVALD_REGIAO_INICIAL.png'}
    if map_id not in mapping:raise HTTPException(404,'Mapa inexistente')
    return FileResponse(ROOT/'maps'/mapping[map_id],media_type='image/png')
