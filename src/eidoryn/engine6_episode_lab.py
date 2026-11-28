"""Public, noncanonical episode laboratory. Never runs process or saves a chapter."""
import json
from pathlib import Path
from copy import deepcopy
from .core import require, RuleError, digest
from .engine6 import Evidence, EvidenceIndex, text_hash
from .engine6_ai import rank, context_pack
from .engine6_narrative import diagnostics, compare_metrics, review_packet, DIMENSIONS
from .engine6_design import model,render
from . import arcane, github_store as g, engine6_operational as op, runtime

LAB="experiments/engine6-episode-lab/"
def load(root):
    m=g.obj(root,LAB+"manifest.json")
    require(m["classification"]=="NON_CANON_OPERATOR_GENERATED_PUBLIC_DEVELOPMENT","Lab only")
    require({x["skill"] for x in m["episodes"]}==arcane.SKILLS and len(m["episodes"])==5,"Power coverage")
    require({x["type"] for x in m["episodes"]}=={"transicao","regular","imersivo","epico","especial"},"Class coverage")
    return m

def reject(fn):
    try:fn()
    except (RuleError, OSError, KeyError, TypeError, ValueError):return True
    raise RuleError("Expected refusal did not occur")

def evaluate(root):
    before=op.authority(root);m=load(root);results=[]
    # The experiments are pinned to the original cursor; never silently rebase.
    require(before["head_sha256"]==m["base_head"],"Lab requires pinned campaign")
    for x in m["episodes"]:
        raw=g.read(root,x["path"]).decode("utf-8");sha=text_hash(raw)
        require(raw.count(x["quote"])==1,"Literal evidence missing")
        diag=compare_metrics(raw)["candidate"]
        require(not diag["legacy_flags"],"Literary flags in lab episode")
        menu={"options":x["options"],"status":"PROPOSTA_NAO_SELECIONADA","selected":None,"free_action":True,"basis_sha256":sha}
        # Every literal scene covered, including divider; no claim of independent review.
        cuts=[0]+[a+5 for a in __import__("re").finditer(r"\n\*\*\*\n",raw) for a in [a.start()]]+[len(raw)]
        scenes=[{"id":x["id"]+"_s"+str(i),"start":a,"end":b,"mode":x["mode"],"objective":x["auth"],
                 "change":"Progressão da cena experimental revisada pelo operador",
                 "consequence":"Consequência registrada na prosa; revisão semântica pendente","authorization":x["auth"]}
                for i,(a,b) in enumerate(zip(cuts,cuts[1:]))]
        reviews={d:{"status":"held","reason":"Revisão semântica independente ainda não realizada neste episódio experimental"} for d in DIMENSIONS}
        reviews["immersion"]={"status":"applied","reason":"Trecho literal demonstra descrição concreta do ambiente e situação","evidence":x["quote"]}
        review=review_packet(raw,scenes,reviews,"material_choice",menu,x["auth"])
        a={"fictional_date":x["date"],"local_time":x["opening"],"location":x["place"]}
        b={**a,"local_time":x["closing"]}
        html=render(model(x["chapter"],x["title"],raw,sha,a,b,menu))
        require(html.count('<li class="choice">')==4 and "nenhum salvamento declarado" in html,"Design/agency regression")
        state={"protagonist":{"skill":x["skill"]},"powers":{}}
        payload={"skill":x["skill"],"capability":x["capability"],"effect":x["effect"],"outcome":"success"}
        if x["skill"]=="TIME STOP":payload["interaction_rule"]="Deslocamento por contato, repouso temporal até liberação voluntária."
        arcane.demonstrate(state,payload,{"id":x["id"]+"_power","at":10})
        for restriction in ("mana","cooldown","hidden_cost"):
            reject(lambda:arcane.demonstrate(deepcopy(state),{**payload,"restriction":restriction},{"id":"bad","at":11}))
        wrong=next(k for k in sorted(arcane.SKILLS) if k!=x["skill"])
        reject(lambda:arcane.demonstrate(deepcopy(state),{**payload,"skill":wrong},{"id":"bad","at":11}))
        reject(lambda:arcane.demonstrate(deepcopy(state),{**payload,"outcome":"failed"},{"id":"bad","at":11}))
        # Evidence query on exact prose span; separate synthetic future/secret records.
        pos=raw.index(x["quote"]);sources={"episode":raw,"future":x["query"]+" futuro exclusivo","secret":x["query"]+" segredo exclusivo"}
        rows=[Evidence("observed","episode",sha,pos,pos+len(x["quote"]),x["quote"],"draft","episodic",("player","director"),(),10)]
        for id,aud,t in (("future",("player",),20),("secret",("director",),5)):
            s=sources[id];rows.append(Evidence(id,id,text_hash(s),0,len(s),s,"draft","episodic",aud,(),t))
        index=EvidenceIndex(rows,sources)
        scores={}
        for mode in ("lexical","bm25","concept"):
            r=rank(index,x["query"],"player",10,mode=mode)
            require(all(z.id not in ("future","secret") for z in r),"Epistemic leak")
            scores[mode]=bool(r and r[0].id=="observed")
            require(not rank(index,"futuro exclusivo","player",10,mode=mode),"Future/secret leak")
        require(rank(index,x["query"],"player",9)==(),"Premature observation")
        pack=context_pack(rank(index,x["query"],"player",10),len(x["quote"]))
        require(pack["used_characters"]<=len(x["quote"]) and not pack["truncated_evidence"],"Context budget")
        results.append({"id":x["id"],"type":x["type"],"skill":x["skill"],"words":diag["words"],"characters":diag["characters"],
                        "sha256":sha,"scenes":len(scenes),"review_sha256":review["review_sha256"],
                        "html_sha256":text_hash(html),"retrieval_exact":scores,"power_rejections":5,
                        "review_type":"SELF_REVIEW_ONLY","canonical":False})
    require(op.authority(root)==before,"Campaign changed")
    return {"status":"LAB_STRUCTURAL_PASS","episodes":results,"head_sha256":before["head_sha256"],
            "full_length_certified":False,"independent_review":False,"production_activated":False,
            "campaign_changed":False,"qualification":"HOLD"}

def recovery_drill(root):
    """A disposable Git worktree only, prepared by workflow. No process/inbox."""
    root=Path(root).resolve()
    require(root.name=="eidoryn-episode-lab" and (root/".git").is_file(),"Disposable worktree required")
    before=op.authority(root)
    h,_,_,_,menu,_=g.load_head(root)
    chapter=f"cap{g.chapter_num(before['chapter'])+1:03}"
    literal="SIMULACAO NAO CANONICA: permanecer na praca e conferir o mapa sem escolher destino"
    request={"schema":"eidoryn/round-request/1.0","chapter":chapter,"expected_head_sha256":before["head_sha256"],
             "choice":{"literal":literal,"source":"isolated_episode_lab","receipt_type":"OPERATOR_CAPTURE_ONLY",
                       "menu_sha256":h["resume_cursor"]["menu"]["sha256"],"option":"free","intent":literal}}
    request_path=runtime.REQUEST+chapter+".json";prep_path=runtime.PREP+chapter+".json"
    require(not (root/request_path).exists() and not (root/prep_path).exists(),"Lab cannot overwrite request")
    config_raw=g.read(root,op.CONFIG);prose_path=h["resume_cursor"]["prose"]["path"];prose=g.read(root,prose_path)
    try:
        g.put(root,request_path,g.encode(request))
        require(len(runtime.prepare_pending(root))==1,"Preparation not generated")
        require(runtime.prepare_pending(root)==[],"Preparation not idempotent")
        context=op.prepared_context(root,chapter)
        require(context["choice_executed"] is False and context["campaign_changed"] is False,"Unexpected execution")
        bad=deepcopy(request);bad["expected_head_sha256"]="0"*64
        reject(lambda:runtime.build_preparation(root,bad))
        cfg=op.config(root);cfg["mode"]="legacy";g.put(root,op.CONFIG,g.encode(cfg),True)
        require(op.resume(root)["mode"]=="legacy","Rollback did not disable supplements")
        reject(lambda:op.prepared_context(root,chapter))
        g.put(root,op.CONFIG,config_raw,True)
        require(op.resume(root)["mode"]=="shadow","Shadow recovery failed")
        g.put(root,prose_path,prose+b"\nTAMPER_LAB",True)
        reject(lambda:op.authority(root))
    finally:
        g.put(root,prose_path,prose,True);g.put(root,op.CONFIG,config_raw,True)
        for p in (request_path,prep_path):
            (root/p).unlink(missing_ok=True)
    require(op.authority(root)==before,"Recovery drill changed authority")
    return {"status":"RECOVERY_DRILL_PASS","preparation_idempotent":True,"stale_request_rejected":True,
            "rollback_legacy":True,"shadow_recovered":True,"tampered_prose_rejected":True,
            "advisory_sha256":context["advisory_sha256"],"evidence_count":len(context["evidence"]),
            "head_sha256":before["head_sha256"],"campaign_changed":False,"narrative_submission_executed":False}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",default=".");p.add_argument("--drill",action="store_true")
    a=p.parse_args();print(json.dumps(recovery_drill(a.root) if a.drill else evaluate(a.root),ensure_ascii=False,sort_keys=True))
