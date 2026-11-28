"""Replay the preserved last real submission on its actual Git predecessor.
No invented request, no new prose, no push; worktree always removed.
"""
import json, subprocess, shutil
from pathlib import Path
from .core import require,digest
from . import github_store as g,runtime
from .engine6_codex_history import process_checked

def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()

def replay(root,target):
    root=Path(root).resolve();target=Path(target).resolve()
    require(target.name.startswith("eidoryn-codex-") and not target.exists(),"Fresh disposable destination required")
    verified=g.verify(root);h,_,_,_,_,_=g.load_head(root);chapter=h["resume_cursor"]["chapter"]
    receipt=g.obj(root,g.RECEIPTS+chapter+".json")
    submission=g.obj(root,g.INBOX+chapter+".json")
    require(digest(submission)==receipt["submission_sha256"],"Original submission digest mismatch")
    previous=receipt["previous_head_sha256"];commit=None
    for sha in git(root,"log","--format=%H","--",g.HEAD).splitlines():
        old=json.loads(git(root,"show",sha+":"+g.HEAD))
        if old["head_sha256"]==previous:
            commit=sha;break
    require(commit is not None,"Actual predecessor not found in Git history")
    git(root,"worktree","add","--detach",str(target),commit)
    try:
        old=g.obj(target,g.HEAD)
        require(old["head_sha256"]==previous,"Historical checkout mismatch")
        # Same pinned runtime modules required; never replay a different contract silently.
        require(old["sources"]==h["sources"],"Historical source/runtime pins differ")
        for path in ("config/ENGINE_6_CODEX.json","data/engine6/codex-literary-extraction.json","data/engine6/codex-identity-reconciliation.json"):
            dest=target/path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(root/path,dest)
        for path in (runtime.REQUEST+chapter+".json",runtime.PREP+chapter+".json",g.INBOX+chapter+".json"):
            raw=g.read(root,path)
            if (target/path).exists():require(g.read(target,path)==raw,"Historical input differs")
            else:g.put(target,path,raw)
        require(g.verify(target)["head_sha256"]==previous,"Historical checkout not verified")
        result=process_checked(target)
        require(len(result)==1 and result[0]["chapter"]==chapter,"Replay did not process exactly one submission")
        require(g.verify(target)==verified,"Replay authority differs from original")
        for path in (g.HEAD,g.RESUME,g.RECEIPTS+chapter+".json",*(h["resume_cursor"][k]["path"] for k in ("prose","continuity","menu","index"))):
            require(g.read(root,path)==g.read(target,path),"Replay byte mismatch: "+path)
        require(process_checked(target)==[],"Replay not idempotent")
        return {"status":"ORIGINAL_SUBMISSION_REPLAY_PASS","chapter":chapter,"predecessor_commit":commit,
                "previous_head_sha256":previous,"head_sha256":h["head_sha256"],"submission_sha256":receipt["submission_sha256"],
                "byte_identical":True,"idempotent":True,"codex_gate_executed":True,"campaign_changed":False,"certified":False}
    finally:
        git(root,"worktree","remove","--force",str(target))
        require(g.verify(root)==verified,"Primary checkout changed")

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",default=".");p.add_argument("--target",required=True)
    a=p.parse_args();print(json.dumps(replay(a.root,a.target),ensure_ascii=False,sort_keys=True))
