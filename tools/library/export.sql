-- The question pass export (tools/library/export.sh streams one section at a time into psql; never edit live data).
-- Every section runs after the preamble. Output: one JSON object per line.

-- @section preamble
-- Read-only twice over: export.sh also sets default_transaction_read_only=on through PGOPTIONS, and this guard
-- stops the run (ON_ERROR_STOP) if the session could write.
SET default_transaction_read_only = on;
SET statement_timeout = '120s';
DO $guard$
BEGIN
  IF current_setting('transaction_read_only') <> 'on' THEN
    RAISE EXCEPTION 'export: the session is not read-only';
  END IF;
END
$guard$;

-- @section questions
-- Librarian questions in the statuses of :'statuses' (comma-separated), with both items: the version the question
-- names, its current head (body only when the head is a later version), and the supersedes links into it.
SELECT json_build_object(
  'question_id', q.question_id, 'status', q.status, 'kind', q.kind, 'project', p.slug, 'project_id', q.project_id,
  'created_at', q.created_at, 'expires_at', q.expires_at, 'decided_at', q.decided_at,
  'subject_version_ids', q.subject_version_ids,
  'proposal', q.proposal - 'capabilities',
  'subjects', (
    SELECT json_agg(json_build_object(
      'version_id', mv.version_id, 'logical_id', mv.logical_id, 'kind', mv.kind, 'status', mv.status,
      'title', mv.title, 'body', mv.body, 'tags', mv.tags, 'pinned', mv.pinned, 'valid_from', mv.valid_from,
      'valid_to', mv.valid_to::text, 'recorded_at', mv.recorded_at, 'superseded_at', mv.superseded_at::text,
      'token_count', mv.token_count, 'project_ids', mv.project_ids,
      'head', (
        SELECT json_build_object(
          'version_id', h.version_id, 'valid_to', h.valid_to::text, 'status', h.status,
          'body', CASE WHEN h.version_id <> mv.version_id THEN h.body END, 'title', h.title,
          'project_ids', h.project_ids)
        FROM memory_versions h WHERE h.logical_id = mv.logical_id ORDER BY h.version_id DESC LIMIT 1),
      'sup_links', (
        SELECT json_agg(json_build_object(
          'link_id', l.link_id, 'src', l.src_logical_id, 'scope', l.props->>'scope', 'quote', l.props->>'quote',
          'by', l.props->>'by', 'recorded_at', l.recorded_at, 'superseded_at', l.superseded_at::text,
          'valid_to', l.valid_to::text))
        FROM links l WHERE l.dst_logical_id = mv.logical_id AND l.rel = 'supersedes')
    ) ORDER BY mv.version_id)
    FROM memory_versions mv WHERE mv.version_id = ANY (q.subject_version_ids))
)
FROM librarian_questions q JOIN projects p ON p.project_id = q.project_id
WHERE q.status = ANY (string_to_array(:'statuses', ','))
  -- Isolation (D-275; direct SQL bypasses the product's rule, so this export applies it itself). One isolation
  -- group per pass: the default group when :'account' is empty, else that one account. A project with
  -- librarian_cross_project = exclude is never exported, and neither is a question that names an item of
  -- another group (db/librarian_queries.isolation_key).
  AND COALESCE(p.policy->>'librarian_cross_project', '') <> 'exclude'
  AND COALESCE(p.policy->>'account', '') = :'account'
  AND NOT EXISTS (
    SELECT 1 FROM memory_versions mv2 JOIN projects p2 ON p2.project_id = ANY (mv2.project_ids)
    WHERE mv2.version_id = ANY (q.subject_version_ids)
      AND (COALESCE(p2.policy->>'librarian_cross_project', '') = 'exclude'
           OR COALESCE(p2.policy->>'account', '') <> :'account'))
ORDER BY q.status, q.created_at;

-- @section left_out
-- Counts only, no item text and no project name: the questions in :'statuses' that this export leaves out, by
-- isolation group, so that nothing is left out silently.
SELECT json_build_object('group', t.grp, 'status', t.status, 'questions', t.n)
FROM (
  SELECT CASE WHEN COALESCE(p.policy->>'librarian_cross_project', '') = 'exclude' THEN 'excluded project'
              WHEN COALESCE(p.policy->>'account', '') <> '' THEN 'another account'
              ELSE 'default group' END AS grp,
         q.status, count(*) AS n
  FROM librarian_questions q JOIN projects p ON p.project_id = q.project_id
  WHERE q.status = ANY (string_to_array(:'statuses', ','))
    AND (COALESCE(p.policy->>'librarian_cross_project', '') = 'exclude'
         OR COALESCE(p.policy->>'account', '') <> :'account')
  GROUP BY 1, 2
) t
ORDER BY t.grp, t.status;

-- @section withdrawn
-- Questions withdrawn in earlier passes: a pair verified before is not read again (triage: settled:pair_withdrawn).
SELECT json_build_object(
  'question_id', q.question_id, 'project_id', q.project_id, 'kind', q.kind,
  'subject_version_ids', q.subject_version_ids,
  'logical', (SELECT json_agg(DISTINCT mv.logical_id) FROM memory_versions mv
              WHERE mv.version_id = ANY (q.subject_version_ids)),
  'decided_at', q.decided_at)
FROM librarian_questions q JOIN projects p ON p.project_id = q.project_id
WHERE q.status = 'withdrawn'
  AND COALESCE(p.policy->>'librarian_cross_project', '') <> 'exclude'
  AND COALESCE(p.policy->>'account', '') = :'account'
ORDER BY q.decided_at;
