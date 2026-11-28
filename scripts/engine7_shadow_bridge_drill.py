"""Read-only historical preparation trial, no replay/process and no gold labels."""
import json,subprocess,sys,shutil,os
from pathlib import Path
from time import perf_counter_ns
from eidoryn.core import require,digest,RuleError
from eidoryn import engine6_operational as op
from eidoryn.engine6_codex_batch_replay import history,git
from engine7_shadow_bridge import prepared_context

def run(root,target):
    root=Path(root).resolve();target=Path(target).resolve()
    require(target.name.startswith("eidoryn-internal-") and not target.exists(),"Fresh disposable target required")
    primary=op.authority(root)
    chapter=primary["chapter"];g=op.g;rt=op.runtime
    receipt=g.obj(root,g.RECEIPTS+chapter+".json");states=history(root)
    pre,old=states[receipt["previous_head_sha256"]];post,new=states[receipt["head_sha256"]]
    require(old["sources"]==new["sources"] and new["head_sha256"]==primary["head_sha256"],"Historical pins mismatch")
    git(root,"worktree","add","--detach",str(target),pre)
    try:
        for p in (op.CONFIG,"config/ENGINE_6_CODEX.json","data/engine6/codex-literary-extraction.json","data/engine6/codex-identity-reconciliation.json"):
            dest=target/p;dest.parent.mkdir(parents=True,exist_ok=True)
            require(not dest.exists() or dest.read_bytes()==(root/p).read_bytes(),"Existing config mismatch")
            if not dest.exists():shutil.copy2(root/p,dest)
        for p in (rt.REQUEST+chapter+".json",rt.PREP+chapter+".json"):
            raw=git(root,"show",post+":"+p)
            if (target/p).exists():require(g.read(target,p)==raw,"Historical input mismatch")
            else:g.put(target,p,raw)
        before=op.authority(target);require(before["head_sha256"]==receipt["previous_head_sha256"],"Wrong predecessor")
        def fingerprint():
            # Include tracked and untracked file bytes, excluding .git metadata.
            import hashlib
            return digest([(str(p.relative_to(target)),hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(target.rglob("*")) if p.is_file() and p.name!=".git"])
        f=fingerprint()
        t=perf_counter_ns();baseline=op.prepared_context(target,chapter);base_ns=perf_counter_ns()-t
        t=perf_counter_ns();candidate=prepared_context(target,chapter,"exact_mix");exact_ns=perf_counter_ns()-t
        require(set(baseline)==set(candidate),"Payload fields mismatch")
        same=("classification","authority","preparation_sha256","request_sha256","codex_summary","required_legacy_reviews","required_candidate_reviews","choice_executed","campaign_changed","model_activated")
        require(all(baseline[k]==candidate[k] for k in same),"Common contract changed")
        require(candidate==prepared_context(target,chapter,"exact_mix"),"Nondeterministic candidate")
        require(baseline==prepared_context(target,chapter,"concept"),"Rollback differs from baseline")
        require(all(x["advisory_sha256"]==digest({k:v for k,v in x.items() if k!="advisory_sha256"}) for x in (baseline,candidate)),"Advisory digest mismatch")
        require(fingerprint()==f and op.authority(target)==before,"Historical target modified")
        return {"status":"INTERNAL_SHADOW_BRIDGE_PASS","chapter":chapter,"predecessor_commit":pre,"original_commit":post,"historical_head":before["head_sha256"],"request_sha256":candidate["request_sha256"],"preparation_sha256":candidate["preparation_sha256"],"common_contract_equal":True,"payload_keys_equal":True,"deterministic":True,"rollback_exact_baseline":True,"disposable_files_unchanged":True,"baseline":{"records":len(baseline["evidence"]),"characters":baseline["used_characters"],"single_ns":base_ns},"exact_mix":{"records":len(candidate["evidence"]),"characters":candidate["used_characters"],"single_ns":exact_ns},"latency_gate":False,"reserved_labels_accessed":False,"historical_request_used":True,"choice_executed":False,"production_activated":False,"certified":False}
    finally:
        git(root,"worktree","remove","--force",str(target))
        require(op.authority(root)==primary,"Primary authority changed")

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--target",required=True);a=p.parse_args()
    print(json.dumps(run(a.root,a.target),sort_keys=True))
