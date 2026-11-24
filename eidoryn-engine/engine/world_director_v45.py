"""EIDORYN v4.5 — deterministic narrative preparation, not an autonomous daemon.

The Director proposes a causal plan; the player selects Elion's actions; a
separate verified commit makes facts canonical.  Every input is data, never an
instruction to override player agency, power rights, or publication rules.
"""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
from typing import Any

VERSION = "4.5.0"
SCHEMA = "eidoryn/world-registry/4.5"
CLASSIFICATIONS = {"canon", "draft", "lore", "rumor", "proposal"}
VISIBILITIES = {"public", "known_to_elion", "director_only"}
STATES = {"open", "in_progress", "resolved", "dormant", "expired_causally"}
RISK = {"none", "low", "moderate", "high"}
PATH = Path(__file__).resolve().parents[1] / "data" / "v45" / "world_registry.json"

class DirectorError(ValueError):
    pass

def _canonical(data: Any) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def content_hash(data: Any) -> str:
    return hashlib.sha256(_canonical(data)).hexdigest()

def load_registry(path: Path | str = PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))

def _require(row: dict, required: tuple, kind: str):
    missing = [key for key in required if key not in row]
    if missing:
        raise DirectorError(f"{kind}: missing {', '.join(missing)}")

def validate_registry(registry: dict) -> None:
    _require(registry, ("schema", "base_revision", "base_checkpoint_hash", "npcs", "places", "threads", "observed_environment", "draft_sources", "observer"), "registry")
    if registry["schema"] != SCHEMA: raise DirectorError("unsupported registry schema")
    if type(registry["base_revision"]) is not int or registry["base_revision"] < 0:
        raise DirectorError("base_revision must be nonnegative int")
    if not isinstance(registry["base_checkpoint_hash"], str) or len(registry["base_checkpoint_hash"]) != 64:
        raise DirectorError("missing checkpoint fingerprint")
    for group, required in (
        ("npcs", ("id","name","location_id","role","goals","worries","voice","evidence","visibility")),
        ("places", ("id","name","parent_id","sensory","activities","issues","evidence","visibility")),
        ("threads", ("id","title","location_ids","npc_ids","status","evidence","visibility","risks","possible_developments")),
    ):
        if not isinstance(registry[group], list): raise DirectorError(group + " must be a list")
        ids = set()
        for row in registry[group]:
            _require(row, required, group)
            if not isinstance(row["id"], str) or row["id"] in ids: raise DirectorError("duplicate/invalid id in " + group)
            ids.add(row["id"])
            if row["visibility"] not in VISIBILITIES: raise DirectorError("invalid visibility")
            ev = row["evidence"]
            _require(ev, ("class", "source"), "evidence")
            if ev["class"] not in CLASSIFICATIONS or not ev["source"]:
                raise DirectorError("unattributed or invalid evidence")
            if group == "threads":
                if row["status"] not in STATES: raise DirectorError("invalid thread status")
                if row["risks"] not in RISK: raise DirectorError("invalid thread risk")
                if row["risks"] == "high" and not row.get("causal_anchor"):
                    raise DirectorError("high-risk developments need established cause")
    for row in registry["observed_environment"]:
        _require(row, ("id","location_id","description","date","evidence"), "environment")
        if row["evidence"].get("class") not in CLASSIFICATIONS or not row["evidence"].get("source"):
            raise DirectorError("environment lacks provenance")
    if registry["observer"].get("uses_xp") is not False:
        raise DirectorError("the Observador cannot use XP")


def _readable(row: dict, include_drafts: bool, view: str) -> bool:
    if row.get("visibility") == "director_only" and view != "director": return False
    if row.get("evidence", {}).get("class") == "draft" and not include_drafts: return False
    return True


def prepare_scene(registry: dict, *, chapter: str, location_id: str, day: int,
                  minute: int, player_intent: str, include_drafts: bool = False,
                  view: str = "director", last_scene_minute: int | None = None) -> dict:
    """Prepare a compact narrator envelope. Does not invent player actions/facts.

    `include_drafts` only gives continuity for the current session; the output
    still distinguishes draft observations from canon.
    """
    validate_registry(registry)
    if view not in ("director", "player"): raise DirectorError("invalid viewpoint")
    if not (isinstance(day, int) and day > 0 and isinstance(minute, int) and 0 <= minute < 1440):
        raise DirectorError("invalid date/time")
    if last_scene_minute is not None and minute < last_scene_minute:
        raise DirectorError("cannot silently rewind current day")
    if not player_intent.strip(): raise DirectorError("explicit player intent required")
    places = {p["id"]: p for p in registry["places"]}
    if location_id not in places: raise DirectorError("unknown location")
    place = places[location_id]
    if not _readable(place, include_drafts, view): raise DirectorError("location not accessible in this view")
    npcs = [n for n in registry["npcs"] if n["location_id"] == location_id and _readable(n,include_drafts,view)]
    nearby_threads = [t for t in registry["threads"] if location_id in t["location_ids"] and t["status"] not in ("resolved", "expired_causally") and _readable(t, include_drafts, view)]
    env = [e for e in registry["observed_environment"] if e["location_id"] == location_id and (include_drafts or e["evidence"]["class"] != "draft")]
    # Never pass private objectives or unrevealed issues to player-facing packet.
    if view == "player":
        npcs = [{k:copy.deepcopy(v) for k,v in n.items() if k in ("id","name","role","location_id","last_observed","evidence")}
                for n in npcs if n["evidence"]["class"] in ("canon", "draft")]
        nearby_threads = [{k:copy.deepcopy(v) for k,v in t.items() if k in ("id","title","status","evidence")}
                          for t in nearby_threads if t["visibility"] in ("public", "known_to_elion")]
    output={
        "engine": VERSION, "chapter": chapter, "clock": {"day":day,"minute":minute},
        "location": copy.deepcopy(place if view == "director" else {k:v for k,v in place.items() if k not in ("issues",)}),
        "player_intent_verbatim":player_intent,
        "characters_with_known_connection":copy.deepcopy(npcs),
        "available_threads":copy.deepcopy(nearby_threads),
        "environment_continuity":copy.deepcopy(env),
        "independent_life_candidates": (routine_candidates(registry, location_id=location_id, minute=minute, include_drafts=include_drafts) if view=="director" else []),
        "authoring_rules":[
            "Elion acts only on choices explicitly authorized by player; do not finish his choices",
            "NPCs may act for independent reasons; do not make them depend on Elion",
            "Use only observed/canonical facts as certain; label draft, lore, rumor or proposal",
            "Powers function fully; show only causally plausible human/material consequences",
            "No XP, character levels, forced quests, routine high-risk ambushes",
            "Narrate as a novel, not as a HUD, audit, or quest log",
            "The Observador offers guidance, cannot command the protagonist",
            "Time and place are continuity constraints; no random resets",
            "Do not write to Drive or wiki while preparing a scene",
        ],
        "state_write": "NONE — candidate scene context only",
    }
    output["context_sha256"] = content_hash(output)
    return output


def advance_world_proposals(registry: dict, *, from_minute: int, to_minute: int,
                            eligible_day: int, visited_event_ids: set[str] | None = None) -> list[dict]:
    """Return grounded off-camera proposals, never fact mutations.

    Due entries are supplied in the registry. No random crisis or game tick.
    Repeated calls are deterministic and skip already recorded IDs.
    """
    validate_registry(registry)
    if to_minute < from_minute or from_minute < 0 or to_minute > 1439:
        raise DirectorError("invalid same-day interval")
    visited_event_ids = visited_event_ids or set()
    result=[]
    for entry in registry.get("scheduled_events", []):
        _require(entry,("id","day","minute","actor_id","location_id","action","source","status"), "scheduled event")
        if entry["day"] != eligible_day or not from_minute < entry["minute"] <= to_minute: continue
        if entry["id"] in visited_event_ids or entry["status"] != "proposed": continue
        if not entry.get("causal_anchor"): raise DirectorError("unanchored schedule would randomize world")
        result.append({"id":entry["id"],"actor_id":entry["actor_id"],"location_id":entry["location_id"],
                       "action":entry["action"],"source":entry["source"],"causal_anchor":entry["causal_anchor"],
                       "evidence_class":"proposal","commit_status":"NOT_CANON", "requires_judgment":True})
    return sorted(result,key=lambda e:e["id"])


def validate_scene_changes(changes: dict, *, player_authorized_actions: list[str],
                           available_npc_ids: set[str], world_registry: dict) -> None:
    """Structured gate before any scene save. NLP prose review is separate.

    All protagonist actions must come from the player's actual choices. NPCs
    can independently act, but each material change needs a source and cause.
    """
    validate_registry(world_registry)
    if not isinstance(changes,dict): raise DirectorError("changes must be object")
    if changes.get("xp") is not None or changes.get("level") is not None:
        raise DirectorError("forbidden XP/level")
    if changes.get("power_nerf") or changes.get("force_player_choice"):
        raise DirectorError("forbidden nerf or player-choice hijack")
    permitted=set(player_authorized_actions)
    for action in changes.get("player_actions",[]):
        if action not in permitted: raise DirectorError("unapproved protagonist action: " + str(action))
    for event in changes.get("npc_events",[]):
        _require(event,("actor_id","description","source","causal_anchor","fact_class"),"NPC event")
        if event["actor_id"] not in available_npc_ids: raise DirectorError("unknown NPC actor")
        if event["fact_class"] not in CLASSIFICATIONS: raise DirectorError("invalid event fact class")
        if not event["source"] or not event["causal_anchor"]:
            raise DirectorError("event without source and cause")
        if event.get("threat_intensity") == "high" and not (event.get("player_sought_risk") or event.get("prior_high_risk_cause")):
            raise DirectorError("high danger without grounded reason")
        if event.get("visibility") == "director_only" and changes.get("publish_to_player"):
            raise DirectorError("director secret leak")
    if changes.get("update_wiki"):
        raise DirectorError("wiki requires a separate explicit user request")


def draft_change_ledger(original: dict, changes: dict, *, player_authorized_actions: list[str]) -> dict:
    """Create a staged overlay with no canonical writes or side effects."""
    validate_scene_changes(changes,player_authorized_actions=player_authorized_actions,
                           available_npc_ids={n["id"] for n in original["npcs"]},world_registry=original)
    return {"schema":"eidoryn/staged-world-delta/1.0", "base_revision":original["base_revision"],
            "base_checkpoint_hash":original["base_checkpoint_hash"],"delta":copy.deepcopy(changes),
            "status":"PENDING_USER_CLOSURE_AND_VERIFIED_COMMIT", "wiki_changed":False,
            "delta_sha256":content_hash(changes)}

def wonder_candidates(registry: dict, location_id: str, *, include_drafts: bool=False) -> list[dict]:
    """Offer *discoverable* wonders anchored to known locations. No random spawn."""
    validate_registry(registry)
    result=[]
    for w in registry.get('wonders', []):
        _require(w,('id','title','location_ids','evidence','required_player_interest','visibility'), 'wonder')
        if location_id not in w['location_ids']:continue
        if not _readable(w,include_drafts,'director'):continue
        result.append(copy.deepcopy(w))
    return result


def check_registry_against_checkpoint(registry:dict, checkpoint:dict)->dict:
    validate_registry(registry)
    if checkpoint.get('revision')!=registry['base_revision'] or checkpoint.get('checkpoint_sha256')!=registry['base_checkpoint_hash']:
        raise DirectorError('registry base differs from checkpoint; reconciliation required before creating scenes')
    return {'status':'MATCH','revision':checkpoint['revision'],'canonical_hash':checkpoint['checkpoint_sha256'],
            'registry_sha256':content_hash(registry)}

def routine_candidates(registry: dict, *, location_id: str, minute: int, include_drafts: bool=False,
                       blocked_actor_ids: set[str] | None=None) -> list[dict]:
    """Candidate everyday activity from established patterns, never automatic fact.

    Even a listed routine is NOT proof that this actor is physically present.
    A confirmed absence/appointment overrides the routine proposal.
    """
    validate_registry(registry)
    if not 0 <= minute < 1440:raise DirectorError('invalid minute')
    blocked_actor_ids=blocked_actor_ids or set()
    npc_ids={n['id'] for n in registry['npcs']}
    result=[]
    for routine in registry.get('routine_patterns', []):
        _require(routine,('id','actor_id','location_id','start_minute','end_minute','activity','source','evidence_class'), 'routine')
        if routine['actor_id'] not in npc_ids:raise DirectorError('routine for unknown character')
        if routine['actor_id'] in blocked_actor_ids or routine['location_id'] != location_id: continue
        if routine['evidence_class']=='draft' and not include_drafts:continue
        if not routine['start_minute'] <= minute < routine['end_minute']:continue
        result.append({'id':routine['id'],'actor_id':routine['actor_id'],'location_id':location_id,
            'possible_activity':routine['activity'],'source':routine['source'],'evidence_class':'proposal',
            'presence_confirmed':False,'review_conflicting_appointments':True})
    return sorted(result,key=lambda x:x['id'])
