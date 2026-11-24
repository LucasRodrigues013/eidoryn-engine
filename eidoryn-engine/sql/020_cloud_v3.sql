-- EIDORYN CLOUD DESIGN v3.0: not applied (no Supabase project provisioned).
-- PostgreSQL / Supabase. Runtime must commit using one server-side transaction;
-- do not perform separate client writes to events or materialized state.
BEGIN;
CREATE SCHEMA IF NOT EXISTS eidoryn;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TABLE IF NOT EXISTS eidoryn.worlds (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id uuid NOT NULL REFERENCES auth.users(id),
    slug text NOT NULL,
    edition text NOT NULL DEFAULT '3.0.0',
    stage text NOT NULL DEFAULT 'PRE_GAME' CHECK(stage IN ('PRE_GAME','ACTIVE','PAUSED')),
    revision bigint NOT NULL DEFAULT 0 CHECK(revision>=0),
    day bigint NOT NULL DEFAULT 16,
    minute integer NOT NULL DEFAULT 440 CHECK(minute BETWEEN 0 AND 1439),
    last_hash text NOT NULL DEFAULT repeat('0',64),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(owner_id,slug)
);
CREATE INDEX IF NOT EXISTS eidoryn_world_owner_idx ON eidoryn.worlds(owner_id);
CREATE TABLE IF NOT EXISTS eidoryn.canon_facts (
    world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
    id text NOT NULL,
    kind text NOT NULL,
    name text NOT NULL,
    lore jsonb NOT NULL DEFAULT '{}'::jsonb,
    visibility text NOT NULL DEFAULT 'public' CHECK(visibility IN ('public','player','director')),
    base_revision bigint NOT NULL DEFAULT 0,
    PRIMARY KEY(world_id,id)
);
CREATE TABLE IF NOT EXISTS eidoryn.scene_turns (
    world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
    turn_id uuid NOT NULL,
    revision bigint NOT NULL CHECK(revision>0),
    day bigint NOT NULL,
    minute integer NOT NULL CHECK(minute BETWEEN 0 AND 1439),
    location_id text NOT NULL,
    title text NOT NULL,
    scene_text text NOT NULL,
    summary text NOT NULL,
    player_visible boolean NOT NULL DEFAULT true,
    image_status text NOT NULL DEFAULT 'PENDING',
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(world_id,turn_id),
    UNIQUE(world_id,revision)
);
CREATE INDEX IF NOT EXISTS eidoryn_scenes_revision_idx ON eidoryn.scene_turns(world_id,revision DESC);
CREATE TABLE IF NOT EXISTS eidoryn.immutable_events (
    world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
    seq bigint GENERATED ALWAYS AS IDENTITY,
    event_id text NOT NULL,
    turn_id uuid NOT NULL,
    kind text NOT NULL,
    payload jsonb NOT NULL,
    visibility text NOT NULL DEFAULT 'director' CHECK(visibility IN ('public','player','director')),
    previous_hash text NOT NULL,
    digest text NOT NULL,
    inserted_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(world_id,seq),
    UNIQUE(world_id,event_id),
    FOREIGN KEY(world_id,turn_id) REFERENCES eidoryn.scene_turns(world_id,turn_id)
);
CREATE TABLE IF NOT EXISTS eidoryn.entity_state (
    world_id uuid NOT NULL,
    entity_id text NOT NULL,
    key text NOT NULL,
    value jsonb NOT NULL,
    last_revision bigint NOT NULL DEFAULT 0,
    PRIMARY KEY(world_id,entity_id,key),
    FOREIGN KEY(world_id,entity_id) REFERENCES eidoryn.canon_facts(world_id,id)
);
CREATE TABLE IF NOT EXISTS eidoryn.knowledge (
    world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
    knower_id text NOT NULL,
    claim_id text NOT NULL,
    claim_text text NOT NULL,
    evidentiary_status text NOT NULL CHECK(evidentiary_status IN ('observed','reported','believed','refuted')),
    source_ref text NOT NULL,
    visibility text NOT NULL CHECK(visibility IN ('public','player','director')),
    last_revision bigint NOT NULL,
    PRIMARY KEY(world_id,knower_id,claim_id)
);
CREATE TABLE IF NOT EXISTS eidoryn.save_requests (
    world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
    request_id uuid NOT NULL,
    status text NOT NULL CHECK(status IN ('queued','generating','committed','failed')),
    input_digest text NOT NULL,
    turn_id uuid,
    error_code text,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(world_id,request_id)
);
CREATE TABLE IF NOT EXISTS eidoryn.visual_assets (
    world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
    asset_id uuid NOT NULL DEFAULT gen_random_uuid(),
    turn_id uuid,
    prompt text NOT NULL,
    object_storage_key text,
    render_state text NOT NULL CHECK(render_state IN ('prompt_only','rendering','rendered','rejected')),
    canonical boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(world_id,asset_id),
    FOREIGN KEY(world_id,turn_id) REFERENCES eidoryn.scene_turns(world_id,turn_id)
);
-- Deny by default. Do not grant players direct writes or secret visibility.
ALTER TABLE eidoryn.worlds ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.canon_facts ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.scene_turns ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.immutable_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.entity_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.knowledge ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.save_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.visual_assets ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON SCHEMA eidoryn FROM anon,authenticated;
REVOKE ALL ON ALL TABLES IN SCHEMA eidoryn FROM anon,authenticated;
-- Backend uses trusted server-side connection; if an API is exposed,
-- implement scoped read-only views with auth.uid() and RLS unit tests.
-- NEVER expose service-role keys in the browser.
COMMIT;
