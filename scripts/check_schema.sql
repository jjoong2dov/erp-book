SELECT split_part(c.relname, '_', 1) AS app, count(*) AS tables
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relkind = 'r' AND c.relname !~ '^(auth|django)_'
GROUP BY 1 ORDER BY 1;

SELECT CASE contype WHEN 'c' THEN 'CHECK' WHEN 'f' THEN '외래 키' WHEN 'u' THEN '유일' WHEN 'x' THEN '배제' WHEN 'p' THEN '기본 키' END AS kind,
       count(*)
FROM pg_constraint
WHERE connamespace = 'public'::regnamespace AND conrelid::regclass::text !~ '^(auth|django)_'
GROUP BY contype ORDER BY 2 DESC;

SELECT indexrelid::regclass AS partial_unique_index, pg_get_expr(indpred, indrelid) AS condition
FROM pg_index WHERE indisunique AND indpred IS NOT NULL;
