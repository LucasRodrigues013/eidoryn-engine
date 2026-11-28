"""Historical submission replay using each original runtime in its own Git checkout."""
import json,os,sys,subprocess,shutil
from pathlib import Path
from .core import require,digest
from . import github_store as g,runtime

def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args])
def history(root):
    result={}
    for sha in git(root,"log","--format=%H","--",g.HEAD).decode().splitlines():
        h=json.loads(git(root,"show",sha+":"+g.HEAD))
        result.setdefault(h["head_sha256"],(sha,h))
    return result

def run_original(root,target,chapter,states):
    receipt=g.obj(root,g.RECEIPTS+chapter+".json");submission=g.obj(root,g.INBOX+chapter+".json")
    require(digest(submission)==receipt["submission_sha256"],"Original submission mismatch")
    previous=receipt["previous_head_sha256"];expected=receipt["head_sha256"]
    require(previous in states and expected in states,"Original Git state unavailable")
    pre,old=states[previous];post,new=states[expected]
    require(old["sources"]==new["sources"],"Runtime changed inside original submission")
    require(old["resume_cursor"]["chapter"]==f"cap{g.chapter_num(chapter)-1:03}" and new["resume_cursor"]["chapter"]==chapter,"Chapter sequence mismatch")
    git(root,"worktree","add","--detach",str(target),pre)
    try:
        for path in ("config/ENGINE_6_CODEX.json","data/engine6/codex-literary-extraction.json","data/engine6/codex-identity-reconciliation.json","src/eidoryn/engine6_codex.py","src/eidoryn/engine6_codex_history.py"):
            dest=target/path;require(not dest.exists(),"Candidate file collision with historical runtime")
            dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(root/path,dest)
        for path in (runtime.REQUEST+chapter+".json",runtime.PREP+chapter+".json",g.INBOX+chapter+".json"):
            # Inputs come from actual output commit, not subsequently edited records.
            raw=git(root,"show",post+":"+path)
            if (target/path).exists():require(g.read(target,path)==raw,"Historical input mismatch")
            else:g.put(target,path,raw)
        env={**os.environ,"PYTHONPATH":str(target/"src"),"PYTHONDONTWRITEBYTECODE":"1"}
        script="import json; from eidoryn import github_store as g; from eidoryn.engine6_codex_history import process_checked; print(json.dumps({'before':g.verify('.'),'result':process_checked('.'),'after':g.verify('.'),'repeat':process_checked('.')}))"
        p=subprocess.run([sys.executable,"-c",script],cwd=target,env=env,text=True,capture_output=True,check=False)
        require(p.returncode==0,"Historical runtime/gate failed: "+p.stderr[-1800:])
        x=json.loads(p.stdout);require(x["before"]["head_sha256"]==previous and x["after"]==receipt["verification"],"Replay HEAD mismatch")
        require(len(x["result"])==1 and x["result"][0]["chapter"]==chapter and x["repeat"]==[],"Gate/idempotence mismatch")
        paths=[g.HEAD,g.RESUME,g.RECEIPTS+chapter+".json",*(new["resume_cursor"][k]["path"] for k in ("prose","continuity","menu","index"))]
        for path in paths:require(g.read(target,path)==git(root,"show",post+":"+path),"Byte mismatch: "+path)
        return {"chapter":chapter,"status":"PASS","predecessor_commit":pre,"original_result_commit":post,"head_sha256":expected,"files_byte_identical":len(paths),"gate":True,"idempotent":True}
    finally:
        git(root,"worktree","remove","--force",str(target))

def run(root,target):
    root=Path(root).resolve();target=Path(target).resolve()
    require(target.name.startswith("eidoryn-codex-") and not target.exists(),"Fresh disposable worktree required")
    before=g.verify(root);states=history(root);rows=[]
    for i in range(25,34):
        ch=f"cap{i:03}"
        try:rows.append(run_original(root,target,ch,states))
        except (ValueError,OSError,KeyError,subprocess.CalledProcessError) as e:rows.append({"chapter":ch,"status":"HOLD","reason":str(e)})
    require(g.verify(root)==before,"Primary campaign changed")
    return {"status":"HISTORICAL_SUBMISSIONS_PASS" if all(x["status"]=="PASS" for x in rows) else "HISTORICAL_SUBMISSIONS_HOLD","cases":rows,"passed":sum(x["status"]=="PASS" for x in rows),"campaign_changed":False,"certified":False}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",default=".");p.add_argument("--target",required=True)
    a=p.parse_args();x=run(a.root,a.target);print(json.dumps(x,ensure_ascii=False,sort_keys=True));sys.exit(0 if x["status"]=="HISTORICAL_SUBMISSIONS_PASS" else 1)
