-- PROPOSAL ONLY: do not apply to any live Supabase project.
-- Target: Supabase PostgreSQL 17.6; private ULTRON execution ledger.
-- Apply only after live inventory, schema collision review, and pgTAP validation.
BEGIN;

CREATE SCHEMA IF NOT EXISTS ultron_private;

REVOKE ALL ON SCHEMA ultron_private FROM PUBLIC, anon, authenticated;
GRANT USAGE ON SCHEMA ultron_private TO service_role;

-- Keep future objects private by default for the migration owner.
ALTER DEFAULT PRIVILEGES IN SCHEMA ultron_private
  REVOKE ALL ON TABLES FROM PUBLIC, anon, authenticated;
ALTER DEFAULT PRIVILEGES IN SCHEMA ultron_private
  REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC, anon, authenticated;

CREATE TABLE ultron_private.pipelines (
  pipeline_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL UNIQUE CHECK (length(btrim(name)) > 0),
  objective_ciphertext bytea NOT NULL,
  stages_ciphertext bytea NOT NULL,
  current_stage_index integer NOT NULL DEFAULT 0 CHECK (current_stage_index >= 0),
  current_task_id uuid,
  status text NOT NULL CHECK (
    status IN ('RUNNING', 'AWAITING_APPROVAL', 'COMPLETED', 'BLOCKED', 'FAILED', 'CANCELLED')
  ),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ultron_private.tasks (
  task_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  pipeline_id uuid REFERENCES ultron_private.pipelines(pipeline_id) ON DELETE RESTRICT,
  department_id text NOT NULL CHECK (length(btrim(department_id)) > 0),
  runtime_owner text NOT NULL CHECK (
    runtime_owner IN ('REVENUE', 'COMMERCE', 'OPERATIONS', 'FINANCE_CONTROL')
  ),
  objective_ciphertext bytea NOT NULL,
  inputs_ciphertext bytea NOT NULL,
  evidence_requirements_ciphertext bytea NOT NULL,
  status text NOT NULL CHECK (
    status IN ('READY', 'RUNNING', 'AWAITING_APPROVAL', 'FAILED',
               'NOT_VERIFIED', 'VERIFIED', 'BLOCKED', 'CANCELLED')
  ),
  attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  max_attempts integer NOT NULL DEFAULT 3 CHECK (max_attempts BETWEEN 1 AND 5),
  next_attempt_at timestamptz NOT NULL DEFAULT now(),
  lease_expires_at timestamptz,
  lease_token_hash text CHECK (
    lease_token_hash IS NULL OR lease_token_hash ~ '^[0-9a-f]{64}$'
  ),
  output_ciphertext bytea,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (attempts <= max_attempts),
  CHECK (
    (status = 'RUNNING' AND lease_expires_at IS NOT NULL AND lease_token_hash IS NOT NULL)
    OR
    (status <> 'RUNNING' AND lease_expires_at IS NULL AND lease_token_hash IS NULL)
  )
);

ALTER TABLE ultron_private.pipelines
  ADD CONSTRAINT pipelines_current_task_fk
  FOREIGN KEY (current_task_id)
  REFERENCES ultron_private.tasks(task_id)
  DEFERRABLE INITIALLY DEFERRED;

CREATE INDEX tasks_dispatch_idx
  ON ultron_private.tasks(status, runtime_owner, next_attempt_at, created_at);
CREATE INDEX tasks_pipeline_idx
  ON ultron_private.tasks(pipeline_id, created_at);
CREATE INDEX pipelines_status_idx
  ON ultron_private.pipelines(status, updated_at);

CREATE TABLE ultron_private.task_events (
  event_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  task_id uuid NOT NULL REFERENCES ultron_private.tasks(task_id) ON DELETE RESTRICT,
  event_type text NOT NULL CHECK (length(btrim(event_type)) > 0),
  actor text NOT NULL CHECK (length(btrim(actor)) > 0),
  -- Metadata only: never place objectives, PII, credentials, payloads or raw errors here.
  details jsonb NOT NULL DEFAULT '{}'::jsonb
    CHECK (octet_length(details::text) <= 8192),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX task_events_task_time_idx
  ON ultron_private.task_events(task_id, created_at);

CREATE TABLE ultron_private.approval_receipts (
  approval_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  task_id uuid NOT NULL REFERENCES ultron_private.tasks(task_id) ON DELETE RESTRICT,
  action text NOT NULL CHECK (length(btrim(action)) > 0),
  payload_sha256 text NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
  approved_by text NOT NULL CHECK (length(btrim(approved_by)) > 0),
  approval_reference text NOT NULL CHECK (length(btrim(approval_reference)) > 0),
  signature_sha256 text NOT NULL CHECK (signature_sha256 ~ '^[0-9a-f]{64}$'),
  expires_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX approval_receipts_task_idx
  ON ultron_private.approval_receipts(task_id, created_at);

CREATE TABLE ultron_private.approval_consumptions (
  approval_id uuid PRIMARY KEY
    REFERENCES ultron_private.approval_receipts(approval_id) ON DELETE RESTRICT,
  consumed_by text NOT NULL CHECK (length(btrim(consumed_by)) > 0),
  consumed_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ultron_private.auditor_verifications (
  verification_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  task_id uuid NOT NULL REFERENCES ultron_private.tasks(task_id) ON DELETE RESTRICT,
  auditor_id text NOT NULL CHECK (length(btrim(auditor_id)) > 0),
  evidence_sha256 text NOT NULL CHECK (evidence_sha256 ~ '^[0-9a-f]{64}$'),
  signature_sha256 text NOT NULL CHECK (signature_sha256 ~ '^[0-9a-f]{64}$'),
  outcome text NOT NULL CHECK (outcome IN ('VERIFIED', 'NOT_VERIFIED')),
  verified_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX auditor_verifications_task_idx
  ON ultron_private.auditor_verifications(task_id, verified_at);

-- Defence in depth: no client policies and no client grants.
ALTER TABLE ultron_private.pipelines ENABLE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.pipelines FORCE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.tasks FORCE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.task_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.task_events FORCE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.approval_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.approval_receipts FORCE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.approval_consumptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.approval_consumptions FORCE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.auditor_verifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE ultron_private.auditor_verifications FORCE ROW LEVEL SECURITY;

REVOKE ALL ON ALL TABLES IN SCHEMA ultron_private FROM PUBLIC, anon, authenticated, service_role;

-- Server-side worker access only. service_role credentials must never reach a browser/client.
GRANT SELECT, INSERT, UPDATE ON ultron_private.pipelines TO service_role;
GRANT SELECT, INSERT, UPDATE ON ultron_private.tasks TO service_role;
GRANT SELECT, INSERT ON ultron_private.task_events TO service_role;
GRANT SELECT, INSERT ON ultron_private.approval_receipts TO service_role;
GRANT SELECT, INSERT ON ultron_private.approval_consumptions TO service_role;
GRANT SELECT, INSERT ON ultron_private.auditor_verifications TO service_role;



-- Transactional runtime API. Raw lease tokens are never persisted.
CREATE OR REPLACE FUNCTION ultron_private.claim_task(p_runtime_owner text, p_lease_token text, p_lease_seconds integer) RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, ultron_private
AS '
DECLARE
  v_task_id uuid;
  v_lease_seconds integer;
BEGIN
  IF p_runtime_owner IS NULL
     OR p_runtime_owner NOT IN (''REVENUE'', ''COMMERCE'', ''OPERATIONS'', ''FINANCE_CONTROL'')
     OR p_lease_token IS NULL OR pg_catalog.length(p_lease_token) <> 64
     OR p_lease_token ~ ''[^0-9a-f]''
     OR p_lease_seconds IS NULL THEN
    RETURN NULL;
  END IF;
  v_lease_seconds := LEAST(900, GREATEST(30, p_lease_seconds));
  WITH candidate AS (
    SELECT t.task_id
    FROM ultron_private.tasks AS t
    WHERE t.status = ''READY''
      AND t.runtime_owner = p_runtime_owner
      AND t.attempts < t.max_attempts
      AND t.next_attempt_at <= pg_catalog.now()
    ORDER BY t.created_at, t.task_id
    FOR UPDATE SKIP LOCKED
    LIMIT 1
  )
  UPDATE ultron_private.tasks AS t
  SET status = ''RUNNING'',
      attempts = t.attempts + 1,
      lease_expires_at = pg_catalog.now() + pg_catalog.make_interval(secs => v_lease_seconds),
      lease_token_hash = pg_catalog.encode(
        pg_catalog.sha256(pg_catalog.convert_to(p_lease_token, ''UTF8'')), ''hex''
      ),
      updated_at = pg_catalog.now()
  FROM candidate AS c
  WHERE t.task_id = c.task_id
  RETURNING t.task_id INTO v_task_id;
  IF v_task_id IS NOT NULL THEN
    INSERT INTO ultron_private.task_events(task_id, event_type, actor, details)
    VALUES (v_task_id, ''TASK_CLAIMED'', p_runtime_owner,
            pg_catalog.jsonb_build_object(''attempt'', (
              SELECT attempts FROM ultron_private.tasks WHERE task_id = v_task_id
            )));
  END IF;
  RETURN v_task_id;
END;' ;

CREATE OR REPLACE FUNCTION ultron_private.complete_task(p_task_id uuid, p_runtime_owner text, p_lease_token text, p_output_ciphertext bytea) RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, ultron_private
AS '
BEGIN
  IF p_task_id IS NULL OR p_runtime_owner IS NULL OR p_runtime_owner NOT IN
       (''REVENUE'', ''COMMERCE'', ''OPERATIONS'', ''FINANCE_CONTROL'')
     OR p_lease_token IS NULL OR pg_catalog.length(p_lease_token) <> 64
     OR p_lease_token ~ ''[^0-9a-f]''
     OR p_output_ciphertext IS NULL OR pg_catalog.octet_length(p_output_ciphertext) = 0 THEN
    RETURN false;
  END IF;
  UPDATE ultron_private.tasks
  SET output_ciphertext = p_output_ciphertext,
      status = ''NOT_VERIFIED'',
      lease_expires_at = NULL,
      lease_token_hash = NULL,
      updated_at = pg_catalog.now()
  WHERE task_id = p_task_id
    AND runtime_owner = p_runtime_owner
    AND status = ''RUNNING''
    AND lease_expires_at > pg_catalog.now()
    AND lease_token_hash = pg_catalog.encode(
      pg_catalog.sha256(pg_catalog.convert_to(p_lease_token, ''UTF8'')), ''hex''
    );
  IF NOT FOUND THEN
    RETURN false;
  END IF;
  INSERT INTO ultron_private.task_events(task_id, event_type, actor, details)
  VALUES (p_task_id, ''WORKER_OUTPUT_RECORDED'', p_runtime_owner,
          pg_catalog.jsonb_build_object(''verification_required'', true));
  RETURN true;
END;' ;

CREATE OR REPLACE FUNCTION ultron_private.fail_task(p_task_id uuid, p_runtime_owner text, p_lease_token text, p_error_code text) RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, ultron_private
AS '
DECLARE
  v_attempts integer;
  v_new_status text;
  v_delay_seconds integer;
BEGIN
  IF p_task_id IS NULL OR p_runtime_owner IS NULL OR p_runtime_owner NOT IN
       (''REVENUE'', ''COMMERCE'', ''OPERATIONS'', ''FINANCE_CONTROL'')
     OR p_lease_token IS NULL OR pg_catalog.length(p_lease_token) <> 64
     OR p_lease_token ~ ''[^0-9a-f]''
     OR p_error_code IS NULL OR pg_catalog.length(p_error_code) < 1
     OR pg_catalog.length(p_error_code) > 64
     OR p_error_code ~ ''[^a-z0-9_]'' THEN
    RETURN false;
  END IF;
  UPDATE ultron_private.tasks
  SET status = CASE WHEN attempts >= max_attempts THEN ''FAILED'' ELSE ''READY'' END,
      next_attempt_at = pg_catalog.now() + pg_catalog.make_interval(secs =>
        LEAST(3600, 30 * (2 ^ LEAST(GREATEST(attempts - 1, 0), 7))::integer)),
      lease_expires_at = NULL,
      lease_token_hash = NULL,
      updated_at = pg_catalog.now()
  WHERE task_id = p_task_id
    AND runtime_owner = p_runtime_owner
    AND status = ''RUNNING''
    AND lease_expires_at > pg_catalog.now()
    AND lease_token_hash = pg_catalog.encode(
      pg_catalog.sha256(pg_catalog.convert_to(p_lease_token, ''UTF8'')), ''hex''
    )
  RETURNING attempts, status INTO v_attempts, v_new_status;
  IF NOT FOUND THEN
    RETURN false;
  END IF;
  v_delay_seconds := LEAST(3600, 30 * (2 ^ LEAST(GREATEST(v_attempts - 1, 0), 7))::integer);
  INSERT INTO ultron_private.task_events(task_id, event_type, actor, details)
  VALUES (p_task_id, ''TASK_FAILED'', p_runtime_owner,
          pg_catalog.jsonb_build_object(
            ''error_code'', p_error_code,
            ''retry_scheduled'', v_new_status = ''READY'',
            ''retry_delay_seconds'', v_delay_seconds
          ));
  RETURN true;
END;' ;

CREATE OR REPLACE FUNCTION ultron_private.recover_expired_leases() RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, ultron_private
AS '
DECLARE
  v_count integer;
BEGIN
  WITH expired AS (
    UPDATE ultron_private.tasks AS t
    SET status = CASE WHEN t.attempts >= t.max_attempts THEN ''FAILED'' ELSE ''READY'' END,
        next_attempt_at = pg_catalog.now() + pg_catalog.make_interval(secs =>
          LEAST(3600, 30 * (2 ^ LEAST(GREATEST(t.attempts - 1, 0), 7))::integer)),
        lease_expires_at = NULL,
        lease_token_hash = NULL,
        updated_at = pg_catalog.now()
    WHERE t.status = ''RUNNING''
      AND t.lease_expires_at <= pg_catalog.now()
    RETURNING t.task_id, t.status
  ),
  events AS (
    INSERT INTO ultron_private.task_events(task_id, event_type, actor, details)
    SELECT e.task_id, ''LEASE_EXPIRED'', ''LEASE_RECOVERY'',
           pg_catalog.jsonb_build_object(''new_status'', e.status)
    FROM expired AS e
    RETURNING event_id
  )
  SELECT pg_catalog.count(*)::integer INTO v_count FROM expired;
  RETURN v_count;
END;' ;


REVOKE ALL ON FUNCTION ultron_private.claim_task(text, text, integer) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION ultron_private.complete_task(uuid, text, text, bytea) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION ultron_private.fail_task(uuid, text, text, text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION ultron_private.recover_expired_leases() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION ultron_private.claim_task(text, text, integer) TO service_role;
GRANT EXECUTE ON FUNCTION ultron_private.complete_task(uuid, text, text, bytea) TO service_role;
GRANT EXECUTE ON FUNCTION ultron_private.fail_task(uuid, text, text, text) TO service_role;
GRANT EXECUTE ON FUNCTION ultron_private.recover_expired_leases() TO service_role;

COMMIT;
