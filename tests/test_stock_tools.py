from django.db import transaction
from django.test import TestCase

from common.services import BusinessError
from inventory.models import StockBalance, StockOpening
from inventory.services import post_openings, reconcile

from .test_flow import FlowMixin


class StockToolsTest(FlowMixin, TestCase):
    def test_opening_then_trade(self):
        StockOpening.objects.create(item=self.f['pen'], warehouse=self.f['wh'], qty=20, unit_cost=450)
        with transaction.atomic():
            self.assertEqual(post_openings(self.f['u1']), 1)
            self.assertEqual(post_openings(self.f['u1']), 0)   # 두 번 돌려도 한 번만
        self.buy(20, 550)
        b = self.bal()
        self.assertEqual((b.qty, b.amount), (40, 20000))

    def test_opening_blocked_after_trade(self):
        self.buy(5, 500)
        StockOpening.objects.create(item=self.f['pen'], warehouse=self.f['wh'], qty=1, unit_cost=1)
        with self.assertRaisesMessage(BusinessError, '이미 거래가 있어'), transaction.atomic():
            post_openings(self.f['u1'])

    def test_reconcile_finds_and_fixes(self):
        self.buy(10, 500)
        self.assertEqual(reconcile(), [])
        StockBalance.objects.filter(item=self.f['pen']).update(qty=99)   # 누가 DB를 직접 고쳤다
        self.assertEqual(len(reconcile()), 1)
        with transaction.atomic():
            reconcile(fix=True)
        self.assertEqual(reconcile(), [])
        self.assertEqual(self.bal().qty, 10)
