-- PROPOSAL ONLY: pgTAP security and synthetic-data test.
CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;
-- Run only against a disposable local Supabase/Postgres test database after the
-- proposal migration is applied there. This file is not wired to production.
BEGIN;
SELECT plan(56);

SELECT has_schema('ultron_private', 'private ULTRON schema exists');
SELECT has_table('ultron_private', 'pipelines', 'pipeline table exists');
SELECT has_table('ultron_private', 'tasks', 'task table exists');
SELECT has_table('ultron_private', 'task_events', 'event table exists');
SELECT has_table('ultron_private', 'approval_receipts', 'approval receipt table exists');
SELECT has_table('ultron_private', 'approval_consumptions', 'approval consumption table exists');
SELECT has_table('ultron_private', 'auditor_verifications', 'AUDITOR verification table exists');

SELECT ok((SELECT relrowsecurity FROM pg_class WHERE oid = 'ultron_private.pipelines'::regclass), 'RLS enabled on pipelines');
SELECT ok((SELECT relrowsecurity FROM pg_class WHERE oid = 'ultron_private.tasks'::regclass), 'RLS enabled on tasks');
SELECT ok((SELECT relrowsecurity FROM pg_class WHERE oid = 'ultron_private.task_events'::regclass), 'RLS enabled on task events');
SELECT ok((SELECT relrowsecurity FROM pg_class WHERE oid = 'ultron_private.approval_receipts'::regclass), 'RLS enabled on approval receipts');
SELECT ok((SELECT relrowsecurity FROM pg_class WHERE oid = 'ultron_private.approval_consumptions'::regclass), 'RLS enabled on approval consumption');
SELECT ok((SELECT relrowsecurity FROM pg_class WHERE oid = 'ultron_private.auditor_verifications'::regclass), 'RLS enabled on AUDITOR verifications');
SELECT ok((SELECT relforcerowsecurity FROM pg_class WHERE oid = 'ultron_private.pipelines'::regclass), 'FORCE RLS on pipelines');
SELECT ok((SELECT relforcerowsecurity FROM pg_class WHERE oid = 'ultron_private.tasks'::regclass), 'FORCE RLS on tasks');
SELECT ok((SELECT relforcerowsecurity FROM pg_class WHERE oid = 'ultron_private.task_events'::regclass), 'FORCE RLS on task events');
SELECT ok((SELECT relforcerowsecurity FROM pg_class WHERE oid = 'ultron_private.approval_receipts'::regclass), 'FORCE RLS on approval receipts');
SELECT ok((SELECT relforcerowsecurity FROM pg_class WHERE oid = 'ultron_private.approval_consumptions'::regclass), 'FORCE RLS on approval consumption');
SELECT ok((SELECT relforcerowsecurity FROM pg_class WHERE oid = 'ultron_private.auditor_verifications'::regclass), 'FORCE RLS on AUDITOR verifications');

SELECT ok(NOT has_schema_privilege('anon', 'ultron_private', 'USAGE'), 'anon cannot use private schema');
SELECT ok(NOT has_schema_privilege('authenticated', 'ultron_private', 'USAGE'), 'authenticated cannot use private schema');
SELECT ok(has_schema_privilege('service_role', 'ultron_private', 'USAGE'), 'server worker can use private schema');
SELECT ok(NOT has_schema_privilege('service_role', 'ultron_private', 'CREATE'), 'server worker cannot create schema objects');
SELECT ok((SELECT rolbypassrls FROM pg_roles WHERE rolname = 'service_role'), 'server role has expected BYPASSRLS attribute');
SELECT ok(
  NOT EXISTS (
    SELECT 1
    FROM pg_default_acl d
    JOIN pg_namespace n ON n.oid = d.defaclnamespace
    CROSS JOIN LATERAL aclexplode(d.defaclacl) a
    WHERE n.nspname = 'ultron_private'
      AND a.grantee IN (0, 'anon'::regrole::oid, 'authenticated'::regrole::oid)
  ),
  'future private-schema objects have no PUBLIC or client default grants'
);
SELECT ok(
  NOT EXISTS (
    SELECT 1 FROM information_schema.role_table_grants
    WHERE table_schema = 'ultron_private'
      AND grantee IN ('anon', 'authenticated', 'PUBLIC')
  ),
  'no client or PUBLIC table grants exist'
);
SELECT ok(
  NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'ultron_private'),
  'no client policies are created on private ledger tables'
);

SELECT ok(has_table_privilege('service_role', 'ultron_private.tasks', 'SELECT'), 'worker can read tasks');
SELECT ok(has_table_privilege('service_role', 'ultron_private.tasks', 'INSERT'), 'worker can submit tasks');
SELECT ok(has_table_privilege('service_role', 'ultron_private.tasks', 'UPDATE'), 'worker can transition tasks');
SELECT ok(NOT has_table_privilege('service_role', 'ultron_private.tasks', 'DELETE'), 'worker cannot delete tasks');

SELECT ok(has_table_privilege('service_role', 'ultron_private.pipelines', 'SELECT'), 'worker can read pipelines');
SELECT ok(has_table_privilege('service_role', 'ultron_private.pipelines', 'INSERT'), 'worker can create pipelines');
SELECT ok(has_table_privilege('service_role', 'ultron_private.pipelines', 'UPDATE'), 'worker can advance pipelines');
SELECT ok(NOT has_table_privilege('service_role', 'ultron_private.pipelines', 'DELETE'), 'worker cannot delete pipelines');

SELECT ok(has_table_privilege('service_role', 'ultron_private.task_events', 'SELECT'), 'worker can read audit events');
SELECT ok(has_table_privilege('service_role', 'ultron_private.task_events', 'INSERT'), 'worker can append audit events');
SELECT ok(NOT has_table_privilege('service_role', 'ultron_private.task_events', 'UPDATE'), 'audit events cannot be updated by worker');
SELECT ok(NOT has_table_privilege('service_role', 'ultron_private.task_events', 'DELETE'), 'audit events cannot be deleted by worker');

SELECT ok(has_table_privilege('service_role', 'ultron_private.approval_receipts', 'SELECT'), 'worker can read approval receipts');
SELECT ok(has_table_privilege('service_role', 'ultron_private.approval_receipts', 'INSERT'), 'worker can append approval receipts');
SELECT ok(NOT has_table_privilege('service_role', 'ultron_private.approval_receipts', 'UPDATE'), 'approval receipts are immutable');
SELECT ok(NOT has_table_privilege('service_role', 'ultron_private.approval_receipts', 'DELETE'), 'approval receipts cannot be deleted');

SELECT ok(has_table_privilege('service_role', 'ultron_private.approval_consumptions', 'SELECT'), 'worker can read approval consumption');
SELECT ok(has_table_privilege('service_role', 'ultron_private.approval_consumptions', 'INSERT'), 'worker can consume an approval once');
SELECT ok(NOT has_table_privilege('service_role', 'ultron_private.approval_consumptions', 'UPDATE'), 'approval consumption is immutable');
SELECT ok(NOT has_table_privilege('service_role', 'ultron_private.approval_consumptions', 'DELETE'), 'approval consumption cannot be deleted');

SELECT ok(has_table_privilege('service_role', 'ultron_private.auditor_verifications', 'SELECT'), 'worker can read AUDITOR results');
SELECT ok(has_table_privilege('service_role', 'ultron_private.auditor_verifications', 'INSERT'), 'worker can append AUDITOR results');
SELECT ok(NOT has_table_privilege('service_role', 'ultron_private.auditor_verifications', 'UPDATE'), 'AUDITOR results are immutable');
SELECT ok(NOT has_table_privilege('service_role', 'ultron_private.auditor_verifications', 'DELETE'), 'AUDITOR results cannot be deleted');

-- Synthetic-only fixture: ciphertext bytes are placeholders, not encrypted user data.
INSERT INTO ultron_private.pipelines (
  pipeline_id, name, objective_ciphertext, stages_ciphertext, status
) VALUES (
  '10000000-0000-4000-8000-000000000001',
  'synthetic-ledger-test',
  decode('01020304', 'hex'),
  decode('05060708', 'hex'),
  'RUNNING'
);

INSERT INTO ultron_private.tasks (
  task_id, pipeline_id, department_id, runtime_owner,
  objective_ciphertext, inputs_ciphertext, evidence_requirements_ciphertext,
  status, attempts, max_attempts
) VALUES (
  '20000000-0000-4000-8000-000000000001',
  '10000000-0000-4000-8000-000000000001',
  'nova', 'REVENUE',
  decode('11121314', 'hex'),
  decode('21222324', 'hex'),
  decode('31323334', 'hex'),
  'READY', 0, 3
);

UPDATE ultron_private.pipelines
SET current_task_id = '20000000-0000-4000-8000-000000000001'
WHERE pipeline_id = '10000000-0000-4000-8000-000000000001';

INSERT INTO ultron_private.task_events(task_id, event_type, actor, details)
VALUES (
  '20000000-0000-4000-8000-000000000001',
  'task.submitted', 'synthetic-test', '{"synthetic": true}'
);

INSERT INTO ultron_private.approval_receipts (
  approval_id, task_id, action, payload_sha256, approved_by,
  approval_reference, signature_sha256, expires_at
) VALUES (
  '30000000-0000-4000-8000-000000000001',
  '20000000-0000-4000-8000-000000000001',
  'synthetic.action', repeat('a', 64), 'synthetic-owner',
  'synthetic-approval-001', repeat('b', 64), now() + interval '5 minutes'
);

INSERT INTO ultron_private.approval_consumptions(approval_id, consumed_by)
VALUES ('30000000-0000-4000-8000-000000000001', 'synthetic-worker');

INSERT INTO ultron_private.auditor_verifications (
  verification_id, task_id, auditor_id, evidence_sha256, signature_sha256, outcome
) VALUES (
  '40000000-0000-4000-8000-000000000001',
  '20000000-0000-4000-8000-000000000001',
  'synthetic-auditor', repeat('c', 64), repeat('d', 64), 'NOT_VERIFIED'
);

SELECT is(
  (SELECT count(*)::integer FROM ultron_private.tasks WHERE task_id = '20000000-0000-4000-8000-000000000001'),
  1,
  'synthetic task persists'
);
SELECT is(
  (SELECT count(*)::integer FROM ultron_private.pipelines WHERE current_task_id = '20000000-0000-4000-8000-000000000001'),
  1,
  'pipeline points to current synthetic task'
);
SELECT is(
  (SELECT count(*)::integer FROM ultron_private.task_events WHERE task_id = '20000000-0000-4000-8000-000000000001'),
  1,
  'synthetic audit event persists'
);
SELECT is(
  (SELECT count(*)::integer FROM ultron_private.approval_consumptions WHERE approval_id = '30000000-0000-4000-8000-000000000001'),
  1,
  'synthetic approval receipt is consumed once'
);
SELECT is(
  (SELECT count(*)::integer FROM ultron_private.auditor_verifications WHERE task_id = '20000000-0000-4000-8000-000000000001'),
  1,
  'synthetic AUDITOR result persists'
);

SELECT * FROM finish();
ROLLBACK;
