-- PROPOSAL ONLY: transactional task dispatch and lease-fencing contract.
-- Synthetic fixtures only; run only in the disposable local Supabase workflow.
BEGIN;
SELECT plan(17);

SELECT has_function('ultron_private', 'claim_task', ARRAY['text', 'text', 'integer']);
SELECT has_function('ultron_private', 'complete_task', ARRAY['uuid', 'text', 'text', 'bytea']);
SELECT has_function('ultron_private', 'fail_task', ARRAY['uuid', 'text', 'text', 'text']);
SELECT has_function('ultron_private', 'recover_expired_leases', ARRAY[]::text[]);

INSERT INTO ultron_private.tasks (
  task_id, department_id, runtime_owner,
  objective_ciphertext, inputs_ciphertext, evidence_requirements_ciphertext,
  status, attempts, max_attempts
) VALUES
  ('21000000-0000-4000-8000-000000000001', 'nova', 'REVENUE',
   decode('01','hex'), decode('02','hex'), decode('03','hex'),
   'READY', 0, 3),
  ('21000000-0000-4000-8000-000000000002', 'nova', 'REVENUE',
   decode('04','hex'), decode('05','hex'), decode('06','hex'),
   'READY', 0, 3),
  ('21000000-0000-4000-8000-000000000003', 'nova', 'REVENUE',
   decode('07','hex'), decode('08','hex'), decode('09','hex'),
   'READY', 0, 3);

SELECT is(
  ultron_private.claim_task('REVENUE', repeat('a', 64), 300),
  '21000000-0000-4000-8000-000000000001'::uuid,
  'claim atomically returns the oldest eligible task'
);
SELECT is(
  (SELECT status FROM ultron_private.tasks WHERE task_id = '21000000-0000-4000-8000-000000000001'),
  'RUNNING',
  'claim moves task into RUNNING'
);
SELECT is(
  (SELECT attempts FROM ultron_private.tasks WHERE task_id = '21000000-0000-4000-8000-000000000001'),
  1,
  'claim increments attempt count'
);
SELECT is(
  ultron_private.claim_task('COMMERCE', repeat('b', 64), 300),
  NULL::uuid,
  'claim rejects tasks owned by another bounded worker'
);
SELECT is(
  ultron_private.claim_task('REVENUE', repeat('b', 64), 300),
  '21000000-0000-4000-8000-000000000002'::uuid,
  'matching bounded worker can claim its next task'
);
SELECT ok(
  ultron_private.complete_task(
    '21000000-0000-4000-8000-000000000001',
    'REVENUE', repeat('a', 64), decode('abcd','hex')
  ),
  'current lease token can record encrypted output'
);
SELECT is(
  (SELECT status FROM ultron_private.tasks WHERE task_id = '21000000-0000-4000-8000-000000000001'),
  'NOT_VERIFIED',
  'worker output remains unverified'
);
SELECT ok(
  NOT ultron_private.complete_task(
    '21000000-0000-4000-8000-000000000001',
    'REVENUE', repeat('f', 64), decode('dead','hex')
  ),
  'stale lease token cannot overwrite output'
);
SELECT ok(
  ultron_private.fail_task(
    '21000000-0000-4000-8000-000000000002',
    'REVENUE', repeat('b', 64), 'synthetic_failure'
  ),
  'current lease token can record a retryable failure'
);
SELECT ok(
  (SELECT next_attempt_at > now() FROM ultron_private.tasks WHERE task_id = '21000000-0000-4000-8000-000000000002'),
  'failure applies a bounded delayed retry'
);

SELECT is(
  ultron_private.claim_task('REVENUE', repeat('c', 64), 300),
  '21000000-0000-4000-8000-000000000003'::uuid,
  'independent worker can claim another ready task'
);
UPDATE ultron_private.tasks
SET lease_expires_at = now() - interval '1 second'
WHERE task_id = '21000000-0000-4000-8000-000000000003';
SELECT is(
  ultron_private.recover_expired_leases(),
  1,
  'expired lease recovery detects and releases abandoned work'
);
SELECT is(
  (SELECT status FROM ultron_private.tasks WHERE task_id = '21000000-0000-4000-8000-000000000003'),
  'FAILED',
  'expired task is returned to bounded retry state'
);

SELECT * FROM finish();
ROLLBACK;
