-- 16장 실험용: 원장에 2년치 30만 줄을 넣는다. 서비스 함수를 거치지 않으므로 잔액과 맞지 않는다.
-- 실험 DB 에서만 쓰고, 실제 DB 에는 절대 넣지 않는다.
INSERT INTO inventory_stockledger
  (item_id, warehouse_id, moved_at, qty, unit_cost, amount, balance_qty, balance_amount,
   source_type, source_line_id, created_by_id, created_at)
SELECT i.id, w.id,
       timestamptz '2025-01-01 09:00+09' + (g * interval '210 seconds'),
       CASE WHEN g % 3 = 0 THEN -1 ELSE 2 END, 500,
       CASE WHEN g % 3 = 0 THEN -500 ELSE 1000 END, 0, 0,
       'ADJ', 9000000 + g, u.id, now()
FROM generate_series(1, 300000) g
CROSS JOIN LATERAL (SELECT id FROM masters_item ORDER BY id OFFSET (g % 5) LIMIT 1) i
CROSS JOIN (SELECT id FROM masters_warehouse LIMIT 1) w
CROSS JOIN (SELECT id FROM accounts_user WHERE username = 'admin') u;
ANALYZE inventory_stockledger;
