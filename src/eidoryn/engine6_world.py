"""World autonomy shadow planner: deterministic, inspectable, never a campaign mutation."""
from copy import deepcopy
import json
from .core import require, ident, nonempty, integer, exact_keys, digest
from . import world, guardian, chronos

def _agenda_order(agenda):
    # Verify dependency graph, even for blocked/not-yet-due work.
    visiting,done=set(),set()
    def visit(i):
        require(i not in visiting,"Agenda dependency cycle")
        if i in done:return
        visiting.add(i)
        for j in agenda[i].get("requires",[]):
            require(j in agenda,"Unknown agenda dependency")
            visit(j)
        visiting.remove(i);done.add(i)
    for i in agenda:visit(i)

def plan_world(state,target):
    """Propose existing agendas with chronological dependency/resource reservations.

    An absent balance is unknown in a campaign projection, not zero. In an
    explicitly synthetic state, absent stock is zero under the existing reducer.
    No new agendas, actor moves, facts, institutions or player actions are created.
    """
    now=integer(state["time"]);integer(target)
    require(target>=now and state["mode"] in ("synthetic","campaign_projection"),"Invalid planning interval/mode")
    require(not set(state["actors"]) & set(state["institutions"]),"Actor/institution collision")
    s=deepcopy(state);agenda=s["agenda"];_agenda_order(agenda)
    for i,a in agenda.items():
        ident(i);require(a["id"]==i and a["status"] in ("pending","done"),"Invalid agenda identity/status")
        require(a["actor"]!="player" and a["actor"] in s["actors"]|s["institutions"],"Invalid autonomous actor")
        integer(a["at"]);require(a["domain"] in world.DOMAINS,"Invalid domain")
        nonempty(a["cause"]);nonempty(a["effect"])
        if "stock_delta" in a:
            sd=a["stock_delta"];exact_keys(sd,("owner","item","delta"))
            require(sd["owner"]==a["actor"] and type(sd["delta"]) is int,"Invalid resource delta");ident(sd["item"])
        for f in a.get("known_facts",[]):require(f in s["facts"],"Unknown fact prerequisite")
    def blockers(a,t):
        why=[]
        if a["at"]>t:why.append("time")
        if any(agenda[j]["status"]!="done" for j in a.get("requires",[])):why.append("dependency")
        for f in a.get("known_facts",[]):
            k=s["knowledge"].get(a["actor"],{}).get(f)
            if not isinstance(k,dict) or type(k.get("at")) is not int or k["at"]>t or "director" in s["facts"][f].get("audience",[]):
                why.append("knowledge");break
        if "stock_delta" in a:
            sd=a["stock_delta"];inv=s["inventory"].get(sd["owner"],{})
            if sd["item"] not in inv and s["mode"]!="synthetic":why.append("unknown_resources")
            else:
                balance=inv.get(sd["item"],0)
                require(type(balance) is int and balance>=0,"Invalid opening stock")
                if balance+sd["delta"]<0:why.append("resources")
        return why
    timeline=sorted({now,target}|{max(now,a["at"]) for a in agenda.values() if a["status"]=="pending" and a["at"]<=target})
    result=[]
    for t in timeline:
        # Reconsider blocked work after each feasible completion at this minute.
        while True:
            eligible=[(i,a) for i,a in agenda.items() if a["status"]=="pending" and not blockers(a,t)]
            if not eligible:break
            i,a=min(eligible,key=lambda x:(x[1]["at"],x[0]))
            if "stock_delta" in a:world.stock(s,a["stock_delta"],{})
            a["status"]="done"
            result.append({"classification":"PROPOSTA","agenda":i,"actor":a["actor"],"domain":a["domain"],
                           "at":t,"scheduled_at":a["at"],"cause":a["cause"],"effect":a["effect"],
                           "dependencies":list(a.get("requires",[])),"source":a["source"],"player_required":False})
    blocked=[{"agenda":i,"reasons":blockers(a,target)} for i,a in sorted(agenda.items()) if a["status"]=="pending"]
    return {"classification":"PROPOSAL_ONLY","proposals":result,"blocked":blocked,
            "projected_inventory":s["inventory"],"clock_unchanged":True,"campaign_changed":False}

def npc_options(state,actor,candidates,target):
    """Goal/location/time/knowledge/resource-aware advisory ranking."""
    now=integer(state["time"]);integer(target)
    require(target>=now and actor!="player" and actor in state["actors"],"Invalid NPC or horizon")
    p=state["actors"][actor];stock=state["inventory"].get(actor,{});knowledge=state["knowledge"].get(actor,{})
    out=[];blocked=[];seen=set()
    for c in candidates:
        exact_keys(c,("id","goal","location","requires","known_facts","duration","risk","urgency","action"))
        i=ident(c["id"]);require(i not in seen,"Duplicate NPC option");seen.add(i)
        nonempty(c["goal"]);nonempty(c["action"]);integer(c["duration"],1);integer(c["risk"]);integer(c["urgency"])
        require(c["location"] in state["locations"],"Unknown location")
        require(isinstance(c["requires"],dict) and all(type(n) is int and n>=0 for n in c["requires"].values()),"Invalid resource requirement")
        require(isinstance(c["known_facts"],list) and all(f in state["facts"] for f in c["known_facts"]),"Invalid facts")
        why=[]
        if c["goal"] not in p.get("goals",[]):why.append("goal")
        if p.get("location")!=c["location"]:why.append("location")
        if now+c["duration"]>target:why.append("time")
        for k,n in c["requires"].items():
            if n and k not in stock and state["mode"]!="synthetic":why.append("unknown_resources")
            elif stock.get(k,0)<n:why.append("resources")
        if any(not isinstance(knowledge.get(f),dict) or type(knowledge[f].get("at")) is not int or knowledge[f]["at"]>now or "director" in state["facts"][f].get("audience",[]) for f in c["known_facts"]):why.append("knowledge")
        if why:blocked.append({"id":i,"reasons":sorted(set(why))})
        else:out.append({"id":i,"goal":c["goal"],"action":c["action"],"priority":c["urgency"]-c["risk"],"earliest_finish":now+c["duration"],"classification":"PROPOSTA"})
    return {"actor":actor,"options":sorted(out,key=lambda x:(-x["priority"],x["id"])),"blocked":blocked,"selected":None,"outcome":None}

def front_review(definitions,state,day):
    require(set(definitions)==set(state["fronts"]),"Front registry mismatch")
    due=set(guardian.due_fronts(state,day));rows=[]
    for i,f in sorted(definitions.items()):
        st=state["fronts"][i]
        require(type(st["progress"]) is int and 0<=st["progress"]<=f["total"],"Invalid front progress")
        require(st["status"] in ("open","resolved") and type(st["last_review_day"]) is int and st["last_review_day"]<=day,"Invalid front state")
        rows.append({"front":i,"region":f["region_id"],"actors":deepcopy(f["actors"]),
                     "progress":st["progress"],"total":f["total"],"status":st["status"],
                     "review_due":i in due,"next_effect":None,"classification":"DIRECTOR_REVIEW_ONLY"})
    return rows

def from_campaign(root):
    from . import github_store as g,runtime
    g.verify(root);h,_,_,snap,_,_=g.load_head(root);p=g.packet(root)
    v=runtime.projection(p);d=p["director"];day=snap["chapter"]["narrative_day_index"]
    atlas=g.json_ref(root,h["sources"]["atlas"])
    social=g.json_ref(root,h["sources"]["social_dossiers"])
    return {"classification":"DIRECTOR_ONLY_NOT_PLAYER_KNOWLEDGE","head_sha256":h["head_sha256"],
            "fronts":front_review(d["front_definitions"],d["state"],day),
            "agenda":plan_world(v,v["time"]),
            "political_authorities":deepcopy(atlas["separate_political_authorities"]),
            "atlas_hierarchy":deepcopy(atlas["hierarchy"]),
            "social_dossier_count":len(social["npcs"]),
            "economy":{"opening_balance":d["state"]["economy_opening_balance"],
                       "current_balance":d["state"]["economy_current_balance"],
                       "ledger_entries":len(d["state"]["economy_ledger"]),"unknown_balance_not_zero":True},
            "sources":{k:deepcopy(h["sources"][k]) for k in ("atlas","social_dossiers","world_fronts")},
            "campaign_changed":False,"semantic_review_required":True}

def summary(root):
    p=from_campaign(root)
    return {"status":"WORLD_SHADOW_READY","head_sha256":p["head_sha256"],"fronts":len(p["fronts"]),
            "reviews_due":sum(x["review_due"] for x in p["fronts"]),
            "agenda_proposals":len(p["agenda"]["proposals"]),"blocked_agendas":len(p["agenda"]["blocked"]),
            "political_authorities":len(p["political_authorities"]),"dossiers":p["social_dossier_count"],
            "campaign_changed":False,"semantic_review_required":True}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",default=".")
    print(json.dumps(summary(p.parse_args().root),ensure_ascii=False))
