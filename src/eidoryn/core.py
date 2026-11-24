"""Stable encoding and fail-closed validation primitives."""
import hashlib, json, re
class RuleError(ValueError): pass
class Conflict(RuleError): pass
class IntegrityError(RuleError): pass
PROJECT='eidoryn'
VERSION='5.0.0rc1'  # journal format remains unchanged
RELEASE='5.0.0rc2'
ZERO='0'*64

def require(condition, message):
    if not condition: raise RuleError(message)

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)

def digest(value): return hashlib.sha256(canonical(value).encode('utf-8')).hexdigest()
def bytes_hash(value): return hashlib.sha256(value).hexdigest()
def load(value): return json.loads(value)
def ident(value):
    require(isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}',value) is not None,'Identificador inválido')
    return value

def integer(value, minimum=0):
    require(type(value) is int and value>=minimum,'Inteiro fora do domínio')
    return value

def nonempty(value):
    require(isinstance(value,str) and bool(value.strip()),'Texto não vazio exigido')
    return value

def exact_keys(value, required, optional=()):
    require(isinstance(value,dict) and set(required)<=set(value)<=set(required)|set(optional),'Campos ausentes ou desconhecidos')
