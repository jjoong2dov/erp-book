import threading

from django.db import close_old_connections, connection, transaction
from django.test import TransactionTestCase

from common.services import BusinessError
from inventory.models import StockBalance
from purchase import services as ps
from sales import services as ss

from .factories import D, base


class ConcurrentShipmentTest(TransactionTestCase):
    """마지막 재고 5개를 두 사람이 동시에 5개씩 출고 → 한 명만 성공해야 한다.
    스레드마다 DB 연결이 따로라서 실제 두 사용자와 같다."""

    def test_only_one_wins(self):
        f = base()
        po = ps.create_order(f['buyer'], D, [(f['pen'], 5, 500)], f['u1'])
        ps.submit_order(po.pk, f['u1']); ps.approve_order(po.pk, f['u2'])
        r = ps.create_receipt(po.pk, f['wh'], D, [(po.lines.get(), 5)], f['u1'])
        ps.confirm_receipt(r.pk, f['u1'])
        shipments = []
        for u in (f['u1'], f['u2']):
            so = ss.create_order(f['seller'], D, [(f['pen'], 5, 900)], u)
            ss.confirm_order(so.pk, u)
            shipments.append((ss.create_shipment(so.pk, f['wh'], D, [(so.lines.get(), 5)], u), u))

        start = threading.Barrier(2)
        results = []

        def run(s, u):
            close_old_connections()
            try:
                start.wait()
                ss.confirm_shipment(s.pk, u)
                results.append('ok')
            except BusinessError as e:
                results.append(str(e))
            finally:
                connection.close()

        ts = [threading.Thread(target=run, args=a) for a in shipments]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(results.count('ok'), 1, results)
        self.assertTrue(any('재고가 부족' in x for x in results), results)
        b = StockBalance.objects.get(item=f['pen'], warehouse=f['wh'])
        self.assertEqual((b.qty, b.amount), (0, 0))


class ConcurrentDocNoTest(TransactionTestCase):
    """새해 첫 번호를 다섯 명이 동시에 받아도 번호가 겹치지 않는다."""

    def test_numbers_unique(self):
        from common.services import next_doc_no
        import datetime as dt
        start, got, errors = threading.Barrier(5), [], []

        def take():
            try:
                start.wait(5)
                with transaction.atomic():
                    got.append(next_doc_no('PO', dt.date(2030, 1, 1)))
            except Exception as e:      # 시험 판정은 메인 스레드에서
                errors.append(repr(e))
            finally:
                connection.close()

        ts = [threading.Thread(target=take) for _ in range(5)]
        [t.start() for t in ts]
        [t.join(10) for t in ts]
        self.assertEqual(errors, [])
        self.assertEqual(sorted(got), [f'PO-2030-000{i}' for i in range(1, 6)])
