"""Create PRE_GAME local DB without overwriting an existing campaign."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from chronicle import start_db,info,RuleError
DB=ROOT/'private_data'/'eidoryn_v3.sqlite3'
if DB.exists():
    print('Banco existente preservado. Nenhum reset executado. Estado atual:')
    print(json.dumps(info(DB),ensure_ascii=False,indent=2))
else:
    DB.parent.mkdir(parents=True,exist_ok=True)
    print(json.dumps(start_db(DB),ensure_ascii=False,indent=2))
