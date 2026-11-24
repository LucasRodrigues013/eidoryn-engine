-- EIDORYN v2 PostgreSQL / Supabase design (não aplicado em servidor)
-- Migração de referência: NÃO converter automaticamente SQLite sem validador de replay.
-- Escrita em tabelas de eventos deve ser exclusivamente por backend autenticado.
BEGIN;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE SCHEMA IF NOT EXISTS eidoryn;

CREATE TABLE IF NOT EXISTS eidoryn.worlds (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_user_id uuid NOT NULL,
 slug text NOT NULL UNIQUE,
 canon_version text NOT NULL DEFAULT '2.0.0',
 status text NOT NULL DEFAULT 'PRE_GAME' CHECK (status IN ('PRE_GAME','ACTIVE','PAUSED','ARCHIVED')),
 absolute_day bigint NOT NULL DEFAULT 16 CHECK (absolute_day >= 0),
 minute smallint NOT NULL DEFAULT 440 CHECK(minute BETWEEN 0 AND 1439),
 revision bigint NOT NULL DEFAULT 0,
 chain_hash char(64) NOT NULL DEFAULT repeat('0',64),
 seeded_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS eidoryn.entities (
 world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
 entity_id text NOT NULL,
 entity_type text NOT NULL,
 display_name text NOT NULL,
 base jsonb NOT NULL DEFAULT '{}'::jsonb,
 created_revision bigint NOT NULL DEFAULT 0,
 PRIMARY KEY(world_id, entity_id)
);
CREATE INDEX IF NOT EXISTS eidoryn_entities_names ON eidoryn.entities USING gin(to_tsvector('simple',display_name));

CREATE TABLE IF NOT EXISTS eidoryn.state (
 world_id uuid NOT NULL,
 entity_id text NOT NULL,
 key text NOT NULL,
 value jsonb NOT NULL,
 updated_revision bigint NOT NULL DEFAULT 0,
 PRIMARY KEY(world_id,entity_id,key),
 FOREIGN KEY(world_id,entity_id) REFERENCES eidoryn.entities(world_id,entity_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS eidoryn.turns (
 world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
 turn_id uuid NOT NULL,
 revision bigint NOT NULL,
 absolute_day bigint NOT NULL,
 minute smallint NOT NULL CHECK(minute BETWEEN 0 AND 1439),
 location_id text NOT NULL,
 narrative_text text NOT NULL,
 payload_digest char(64) NOT NULL,
 result_status text NOT NULL DEFAULT 'COMMITTED' CHECK(result_status IN ('COMMITTED','RETRACTED')),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(world_id,turn_id),
 UNIQUE(world_id,revision)
);

CREATE TABLE IF NOT EXISTS eidoryn.events (
 world_id uuid NOT NULL,
 event_id text NOT NULL,
 turn_id uuid NOT NULL,
 event_order int NOT NULL,
 event_kind text NOT NULL,
 payload jsonb NOT NULL,
 prev_hash char(64) NOT NULL,
 hash char(64) NOT NULL,
 observed_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(world_id,event_id),
 UNIQUE(world_id,turn_id,event_order),
 FOREIGN KEY(world_id,turn_id) REFERENCES eidoryn.turns(world_id,turn_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS eidoryn_events_turn ON eidoryn.events(world_id,turn_id,event_order);

CREATE TABLE IF NOT EXISTS eidoryn.knowledge (
 world_id uuid NOT NULL,
 entity_id text NOT NULL,
 claim_id text NOT NULL,
 proposition text NOT NULL,
 epistemic_status text NOT NULL CHECK(epistemic_status IN ('observed','reported','believed','refuted','verified')),
 source_event_id text,
 visibility text NOT NULL CHECK(visibility IN ('public','player','director')),
 first_known_revision bigint NOT NULL,
 PRIMARY KEY(world_id,entity_id,claim_id),
 FOREIGN KEY(world_id,entity_id) REFERENCES eidoryn.entities(world_id,entity_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS eidoryn.faction_clocks (
 world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
 clock_id text NOT NULL,
 faction_entity_id text NOT NULL,
 label text NOT NULL,
 progress int NOT NULL DEFAULT 0,
 total int NOT NULL CHECK(total>0),
 visibility text NOT NULL DEFAULT 'director' CHECK(visibility IN ('public','rumor','director')),
 rationale text NOT NULL DEFAULT '',
 last_updated_revision bigint NOT NULL DEFAULT 0,
 PRIMARY KEY(world_id,clock_id)
);

CREATE TABLE IF NOT EXISTS eidoryn.promises (
 world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
 promise_id text NOT NULL,
 debtor_id text NOT NULL,
 creditor_id text NOT NULL,
 description text NOT NULL,
 status text NOT NULL CHECK(status IN ('open','fulfilled','broken','withdrawn')),
 updated_revision bigint NOT NULL,
 PRIMARY KEY(world_id,promise_id)
);

CREATE TABLE IF NOT EXISTS eidoryn.relations (
 world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
 from_id text NOT NULL,
 to_id text NOT NULL,
 trust int NOT NULL DEFAULT 0 CHECK(trust BETWEEN -100 AND 100),
 respect int NOT NULL DEFAULT 0 CHECK(respect BETWEEN -100 AND 100),
 affection int NOT NULL DEFAULT 0 CHECK(affection BETWEEN -100 AND 100),
 fear int NOT NULL DEFAULT 0 CHECK(fear BETWEEN -100 AND 100),
 updated_revision bigint NOT NULL DEFAULT 0,
 PRIMARY KEY(world_id,from_id,to_id)
);

CREATE TABLE IF NOT EXISTS eidoryn.narrative_memory (
 world_id uuid NOT NULL REFERENCES eidoryn.worlds(id) ON DELETE CASCADE,
 memory_id uuid NOT NULL DEFAULT gen_random_uuid(),
 source_turn_id uuid,
 subject_entity_id text,
 chapter text,
 summary text NOT NULL,
 visibility text NOT NULL CHECK(visibility IN ('public','player','director')),
 created_revision bigint NOT NULL,
 PRIMARY KEY(world_id,memory_id)
);

-- Bloquear leitura direta por usuários a todas as tabelas.
-- Backend com conta de serviço aplica política de autorização e valida EVENTOS.
-- Não conceder acesso irrestrito a dados de narrador ao aplicativo cliente.
ALTER TABLE eidoryn.worlds ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.entities ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.state ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.turns ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.events ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.knowledge ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.faction_clocks ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.promises ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.relations ENABLE ROW LEVEL SECURITY;
ALTER TABLE eidoryn.narrative_memory ENABLE ROW LEVEL SECURITY;
COMMIT;
-- ANTES DE PRODUÇÃO: implementar autenticação, políticas RLS por owner,
-- autorização por escopo (player/diretor), writes transacionais e backup.
