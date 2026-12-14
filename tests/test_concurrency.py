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


class CloseWhileConfirmTest(TransactionTestCase):
    """확정이 진행 중일 때 월 마감을 누르면, 마감은 확정이 끝날 때까지 기다린다."""

    def test_close_waits_for_running_confirm(self):
        import time
        from finance import services as fs
        from finance.models import PeriodClose
        f = base()
        holding, done = threading.Event(), threading.Event()
        order = []

        def confirmer():
            try:
                with transaction.atomic():
                    fs.ensure_period_open(D)     # 마감 테이블 SHARE 잠금
                    holding.set()
                    time.sleep(0.5)               # 확정 작업이 오래 걸린다고 치자
                    order.append('confirm')
            finally:
                connection.close()

        def closer():
            try:
                holding.wait(5)
                fs.close_period(D.strftime('%Y%m'), f['u1'])
                order.append('close')
            finally:
                connection.close()

        ts = [threading.Thread(target=confirmer), threading.Thread(target=closer)]
        [t.start() for t in ts]
        [t.join(10) for t in ts]
        self.assertEqual(order, ['confirm', 'close'])
        self.assertTrue(PeriodClose.objects.filter(yyyymm=D.strftime('%Y%m')).exists())
        with self.assertRaisesMessage(BusinessError, '이미 마감'):
            fs.close_period(D.strftime('%Y%m'), f['u1'])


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


class CountStartWaitsForNewItemTest(TransactionTestCase):
    """창고에 처음 들어오는 품목의 입고가 진행 중일 때 실사를 시작하면,
    실사는 그 입고가 끝나기를 기다렸다가 새 품목까지 장부에 적는다(13장)."""

    def test_new_balance_row_is_counted(self):
        import time
        from inventory import doc_services as ds
        from inventory.models import StockLedger
        from inventory.services import ensure_not_counting, lock_balances, stock_in
        f = base()
        holding = threading.Event()

        def receiver():
            try:
                with transaction.atomic():
                    b = lock_balances([(f['note'].pk, f['wh'].pk)])[(f['note'].pk, f['wh'].pk)]   # 새 잔액 행
                    ensure_not_counting(f['wh'].pk)
                    stock_in(b, 3, 1000, StockLedger.OPEN, 1, f['u1'])
                    holding.set()
                    time.sleep(0.5)               # 확정 작업이 오래 걸린다고 치자
            finally:
                connection.close()

        def counter():
            try:
                holding.wait(5)
                ds.open_count(f['wh'], D, f['u1'])
            finally:
                connection.close()

        ts = [threading.Thread(target=receiver), threading.Thread(target=counter)]
        [t.start() for t in ts]
        [t.join(10) for t in ts]
        from inventory.models import StockCount
        line = StockCount.objects.get().lines.get(item=f['note'])
        self.assertEqual(line.book_qty, 3)
