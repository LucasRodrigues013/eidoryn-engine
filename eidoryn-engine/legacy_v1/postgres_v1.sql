-- EIDORYN ENGINE v1.0 — esquema inicial para Supabase Postgres.
-- NÃO execute em um banco de produção sem revisão. Requer Auth configurado.
-- Gravações de eventos e projeções devem ocorrer via back-end transacional,
-- nunca diretamente por uma chave pública entregue ao navegador.
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TABLE IF NOT EXISTS public.eid_worlds (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  slug text NOT NULL,
  title text NOT NULL,
  canon_version text NOT NULL DEFAULT '1.0.0',
  campaign_status text NOT NULL DEFAULT 'PRE_GAME',
  in_world_day integer NOT NULL DEFAULT 0,
  revision bigint NOT NULL DEFAULT 0,
  last_hash text NOT NULL DEFAULT repeat('0',64),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(owner_id,slug)
);
CREATE TABLE IF NOT EXISTS public.eid_entities (
  world_id uuid NOT NULL REFERENCES public.eid_worlds(id) ON DELETE CASCADE,
  entity_id text NOT NULL,
  kind text NOT NULL,
  name text NOT NULL,
  lore jsonb NOT NULL DEFAULT '{}',
  initial_state jsonb NOT NULL DEFAULT '{}',
  origin_event uuid,
  PRIMARY KEY(world_id,entity_id)
);
CREATE TABLE IF NOT EXISTS public.eid_events (
  world_id uuid NOT NULL REFERENCES public.eid_worlds(id) ON DELETE CASCADE,
  seq bigint NOT NULL,
  event_id uuid NOT NULL,
  in_world_day integer NOT NULL,
  event_type text NOT NULL,
  payload jsonb NOT NULL,
  prev_hash text NOT NULL,
  current_hash text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(world_id,seq),
  UNIQUE(world_id,event_id)
);
CREATE TABLE IF NOT EXISTS public.eid_state (
  world_id uuid NOT NULL,
  entity_id text NOT NULL,
  property text NOT NULL,
  value jsonb NOT NULL,
  last_seq bigint NOT NULL DEFAULT 0,
  PRIMARY KEY(world_id,entity_id,property),
  FOREIGN KEY(world_id,entity_id) REFERENCES public.eid_entities(world_id,entity_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS public.eid_relationships (
  world_id uuid NOT NULL,
  a text NOT NULL,
  b text NOT NULL,
  affinity integer NOT NULL DEFAULT 0 CHECK (affinity BETWEEN -100 AND 100),
  last_seq bigint NOT NULL DEFAULT 0,
  PRIMARY KEY(world_id,a,b),
  FOREIGN KEY(world_id,a) REFERENCES public.eid_entities(world_id,entity_id),
  FOREIGN KEY(world_id,b) REFERENCES public.eid_entities(world_id,entity_id),
  CHECK(a < b)
);
CREATE TABLE IF NOT EXISTS public.eid_facts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  world_id uuid NOT NULL,
  entity_id text NOT NULL,
  claim text NOT NULL,
  evidence text NOT NULL,
  visibility text NOT NULL DEFAULT 'public' CHECK(visibility IN ('public','private','gm_only')),
  event_seq bigint,
  FOREIGN KEY(world_id,entity_id) REFERENCES public.eid_entities(world_id,entity_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS public.eid_lore (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  world_id uuid NOT NULL REFERENCES public.eid_worlds(id) ON DELETE CASCADE,
  entity_id text,
  title text NOT NULL,
  content text NOT NULL,
  importance integer NOT NULL DEFAULT 3 CHECK (importance BETWEEN 1 AND 5),
  keywords text[] NOT NULL DEFAULT '{}',
  visibility text NOT NULL DEFAULT 'public' CHECK(visibility IN ('public','private','gm_only')),
  search_text tsvector GENERATED ALWAYS AS (to_tsvector('portuguese', coalesce(title,'') || ' ' || coalesce(content,''))) STORED,
  updated_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(world_id,entity_id) REFERENCES public.eid_entities(world_id,entity_id)
);
CREATE INDEX IF NOT EXISTS eid_lore_search_idx ON public.eid_lore USING GIN(search_text);
CREATE INDEX IF NOT EXISTS eid_lore_keywords_idx ON public.eid_lore USING GIN(keywords);
CREATE TABLE IF NOT EXISTS public.eid_scenes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  world_id uuid NOT NULL REFERENCES public.eid_worlds(id) ON DELETE CASCADE,
  chapter_no integer NOT NULL,
  scene_no integer NOT NULL,
  in_world_day integer NOT NULL,
  title text NOT NULL,
  content text NOT NULL,
  status text NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','approved','rejected')),
  content_hash text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(world_id,chapter_no,scene_no)
);
CREATE TABLE IF NOT EXISTS public.eid_proposals (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  world_id uuid NOT NULL REFERENCES public.eid_worlds(id) ON DELETE CASCADE,
  proposal jsonb NOT NULL,
  status text NOT NULL DEFAULT 'pending',
  created_at timestamptz NOT NULL DEFAULT now()
);
-- Segurança: o usuário autenticado pode ler os próprios mundos e informações.
-- Escrita em tabelas de eventos/estado não é permitida a clientes comuns.
ALTER TABLE public.eid_worlds ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.eid_entities ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.eid_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.eid_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.eid_relationships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.eid_facts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.eid_lore ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.eid_scenes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.eid_proposals ENABLE ROW LEVEL SECURITY;
CREATE POLICY eid_own_world_select ON public.eid_worlds FOR SELECT TO authenticated USING(owner_id=auth.uid());
CREATE POLICY eid_own_entities_select ON public.eid_entities FOR SELECT TO authenticated USING (EXISTS(SELECT 1 FROM public.eid_worlds w WHERE w.id=world_id AND w.owner_id=auth.uid()));
CREATE POLICY eid_own_events_select ON public.eid_events FOR SELECT TO authenticated USING (EXISTS(SELECT 1 FROM public.eid_worlds w WHERE w.id=world_id AND w.owner_id=auth.uid()));
CREATE POLICY eid_own_state_select ON public.eid_state FOR SELECT TO authenticated USING (EXISTS(SELECT 1 FROM public.eid_worlds w WHERE w.id=world_id AND w.owner_id=auth.uid()));
CREATE POLICY eid_own_relations_select ON public.eid_relationships FOR SELECT TO authenticated USING (EXISTS(SELECT 1 FROM public.eid_worlds w WHERE w.id=world_id AND w.owner_id=auth.uid()));
CREATE POLICY eid_own_facts_select ON public.eid_facts FOR SELECT TO authenticated USING (EXISTS(SELECT 1 FROM public.eid_worlds w WHERE w.id=world_id AND w.owner_id=auth.uid()) AND visibility != 'gm_only');
CREATE POLICY eid_own_lore_select ON public.eid_lore FOR SELECT TO authenticated USING (EXISTS(SELECT 1 FROM public.eid_worlds w WHERE w.id=world_id AND w.owner_id=auth.uid()) AND visibility != 'gm_only');
CREATE POLICY eid_own_scenes_select ON public.eid_scenes FOR SELECT TO authenticated USING (EXISTS(SELECT 1 FROM public.eid_worlds w WHERE w.id=world_id AND w.owner_id=auth.uid()));
CREATE POLICY eid_own_proposals_select ON public.eid_proposals FOR SELECT TO authenticated USING (EXISTS(SELECT 1 FROM public.eid_worlds w WHERE w.id=world_id AND w.owner_id=auth.uid()));
-- Criação de mundo deve ocorrer via API autenticada do back-end (nunca service role no cliente).
-- Políticas SELECT não dão INSERT/UPDATE/DELETE aos clientes.
-- gm_only deve ser buscado apenas pelo serviço narrativo autorizado, não no front-end.
-- Protege o histórico contra UPDATE/DELETE acidental ou por serviços comuns.
-- Correções narrativas são novos eventos; redação de dados sensíveis precisa fluxo administrativo dedicado.
CREATE OR REPLACE FUNCTION public.eid_block_event_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$ BEGIN
  RAISE EXCEPTION 'eid_events is append-only; create a corrective event instead';
END; $$;
DROP TRIGGER IF EXISTS eid_events_append_only ON public.eid_events;
CREATE TRIGGER eid_events_append_only BEFORE UPDATE OR DELETE ON public.eid_events
FOR EACH ROW EXECUTE FUNCTION public.eid_block_event_mutation();
