from django.db import transaction
from django.test import TestCase

from common.services import BusinessError
from inventory.models import StockBalance, StockLedger, StockOpening
from inventory.services import lock_balances, post_openings, reconcile, stock_in, stock_out

from .factories import base


class StockToolsTest(TestCase):
    """10장: 발주·출고(11·12장) 없이 stock_in·stock_out 을 직접 불러 확인한다."""

    def setUp(self):
        self.f = base()
        self.n = 0

    def move(self, qty, cost=None):
        """입고(qty>0)·출고(qty<0) 한 줄. 원래는 입고·출고 확정 함수가 부르는 길이다."""
        f = self.f
        self.n += 1
        with transaction.atomic():
            b = lock_balances([(f['pen'].pk, f['wh'].pk)])[(f['pen'].pk, f['wh'].pk)]
            if qty > 0:
                stock_in(b, qty, cost, StockLedger.RECEIPT, self.n, f['u1'])
            else:
                stock_out(b, -qty, StockLedger.SHIP, self.n, f['u1'])

    def bal(self):
        return StockBalance.objects.get(item=self.f['pen'], warehouse=self.f['wh'])

    def test_moving_average(self):
        self.move(100, 500)              # 50,000
        self.move(50, 620)               # 31,000 → 150개 81,000원, 평균 540
        self.assertEqual((self.bal().qty, self.bal().amount, str(self.bal().avg_cost)), (150, 81000, '540.0000'))
        self.move(-30)                   # 30 × 540 = 16,200
        self.assertEqual((self.bal().qty, self.bal().amount), (120, 64800))

    def test_shortage_blocked(self):
        self.move(5, 500)
        with self.assertRaisesMessage(BusinessError, '재고가 부족'):
            self.move(-6)
        self.assertEqual(self.bal().qty, 5)

    def test_opening_then_trade(self):
        StockOpening.objects.create(item=self.f['pen'], warehouse=self.f['wh'], qty=20, unit_cost=450)
        with transaction.atomic():
            self.assertEqual(post_openings(self.f['u1']), 1)
            self.assertEqual(post_openings(self.f['u1']), 0)   # 두 번 돌려도 한 번만
        self.move(20, 550)
        b = self.bal()
        self.assertEqual((b.qty, b.amount), (40, 20000))

    def test_opening_blocked_after_trade(self):
        self.move(5, 500)
        StockOpening.objects.create(item=self.f['pen'], warehouse=self.f['wh'], qty=1, unit_cost=1)
        with self.assertRaisesMessage(BusinessError, '이미 거래가 있어'), transaction.atomic():
            post_openings(self.f['u1'])

    def test_reconcile_finds_and_fixes(self):
        self.move(10, 500)
        self.assertEqual(reconcile(), [])
        StockBalance.objects.filter(item=self.f['pen']).update(qty=99)   # 누가 DB를 직접 고쳤다
        self.assertEqual(len(reconcile()), 1)
        with transaction.atomic():
            reconcile(fix=True)
        self.assertEqual(reconcile(), [])
        self.assertEqual(self.bal().qty, 10)
        StockBalance.objects.filter(item=self.f['pen']).delete()             # 잔액 행이 아예 없어져도
        with transaction.atomic():
            reconcile(fix=True)
        self.assertEqual((self.bal().qty, self.bal().amount), (10, 5000))    # 원장으로 다시 만든다
