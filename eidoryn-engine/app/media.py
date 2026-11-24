"""Optional, paid image rendering for SAVED scenes only.

Image generation is OFF until explicitly enabled and API credentials configured.
A prompt is not an image. Stored images are never canon without review.
"""
from __future__ import annotations
import base64,hashlib,io,json,os,re,sqlite3,tempfile
from pathlib import Path
from PIL import Image
from chronicle import connect, RuleError

def saved_prompt(db,turn_id):
    with connect(db) as c:
        row=c.execute('''SELECT e.payload FROM events e JOIN turns t ON t.id=e.turn_id
               WHERE t.id=? AND e.kind='chronicle' ORDER BY e.seq DESC LIMIT 1''',(turn_id,)).fetchone()
    if not row:raise RuleError('Cena não existe ou ainda não foi confirmada no banco')
    return json.loads(row['payload']).get('image_prompt','').strip()

def render_bytes(prompt):
    from openai import OpenAI
    if not os.getenv('OPENAI_API_KEY'):raise RuleError('OPENAI_API_KEY não configurada')
    response=OpenAI(timeout=120,max_retries=0).images.generate(
        model=os.getenv('EIDORYN_IMAGE_MODEL','gpt-image-2.5-flare'),
        prompt='Original fantasy-anime epic scene illustration, consistent visual style, no text or logos. '+prompt,
        n=1,size='1536x1024',quality='medium',output_format='png')
    if not response.data or not response.data[0].b64_json:raise RuleError('Imagem não foi retornada')
    return base64.b64decode(response.data[0].b64_json)

def render_saved_scene(db,turn_id,storage_dir,renderer=None):
    if not os.getenv('EIDORYN_ALLOW_IMAGE_RENDER','').lower() in ('1','true','yes') and renderer is None:
        raise RuleError('Geração de imagem desabilitada: ative EIDORYN_ALLOW_IMAGE_RENDER=1')
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,120}',turn_id):raise RuleError('ID inválido')
    prompt=saved_prompt(db,turn_id)
    if not prompt:raise RuleError('Cena não requer ilustração')
    folder=Path(storage_dir);folder.mkdir(parents=True,exist_ok=True)
    output=folder/(turn_id+'.png')
    if output.exists():return {'rendered':True,'existing':True,'name':output.name,'sha256':hashlib.sha256(output.read_bytes()).hexdigest()}
    lock=folder/(turn_id+'.lock')
    try:
        fd=os.open(str(lock),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        os.close(fd)
    except FileExistsError:
        raise RuleError('Cena já tem uma renderização em andamento')
    try:
        raw=(renderer or render_bytes)(prompt)
        if not isinstance(raw,bytes) or len(raw)<100 or len(raw)>20_000_000:raise RuleError('Imagem inválida ou excessiva')
        img=Image.open(io.BytesIO(raw));img.verify()
        if Image.open(io.BytesIO(raw)).format!='PNG':raise RuleError('Imagem não é PNG')
        descriptor, temp=tempfile.mkstemp(prefix='image_',suffix='.png',dir=folder)
        with os.fdopen(descriptor,'wb') as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(temp,output)
        return {'rendered':True,'existing':False,'name':output.name,'sha256':hashlib.sha256(raw).hexdigest()}
    finally:
        lock.unlink(missing_ok=True)
