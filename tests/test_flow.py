from decimal import Decimal

from django.test import TestCase

from common.services import BusinessError
from inventory.models import StockBalance, StockLedger
from purchase import services as ps
from sales import services as ss

from .factories import D, base


class FlowMixin:
    def setUp(self):
        self.f = base()

    def buy(self, qty, price, item=None):
        f = self.f
        po = ps.create_order(f['buyer'], D, [(item or f['pen'], qty, price)], f['u1'])
        ps.submit_order(po.pk, f['u1'])
        ps.approve_order(po.pk, f['u2'])
        r = ps.create_receipt(po.pk, f['wh'], D, [(po.lines.get(), qty)], f['u1'])
        ps.confirm_receipt(r.pk, f['u1'])
        return po

    def sell(self, qty, price=900):
        f = self.f
        so = ss.create_order(f['seller'], D, [(f['pen'], qty, price)], f['u1'])
        ss.confirm_order(so.pk, f['u1'])
        return ss.create_shipment(so.pk, f['wh'], D, [(so.lines.get(), qty)], f['u1'])

    def bal(self):
        return StockBalance.objects.get(item=self.f['pen'], warehouse=self.f['wh'])


class FlowTest(FlowMixin, TestCase):
    def test_doc_numbers(self):
        po1 = self.buy(10, 500)
        po2 = self.buy(10, 500)
        self.assertEqual((po1.doc_no, po2.doc_no), ('PO-2027-0001', 'PO-2027-0002'))

    def test_moving_average_and_cost(self):
        self.buy(100, 500)   # 50,000
        self.buy(50, 620)    # 31,000 → 150개 81,000원, 평균 540
        b = self.bal()
        self.assertEqual((b.qty, b.amount, b.avg_cost), (150, 81000, Decimal('540.0000')))
        s = self.sell(30)
        ss.confirm_shipment(s.pk, self.f['u1'])
        b = self.bal()
        self.assertEqual((b.qty, b.amount), (120, 64800))
        self.assertEqual(s.lines.get().amount, 16200)

    def test_last_unit_leaves_no_residue(self):
        self.buy(3, 100)
        self.buy(3, 101)   # 6개 603원, 평균 100.5
        for q in (1, 2, 3):
            s = self.sell(q)
            ss.confirm_shipment(s.pk, self.f['u1'])
        b = self.bal()
        self.assertEqual((b.qty, b.amount), (0, 0))
        led = StockLedger.objects.filter(item=self.f['pen']).order_by('id')
        self.assertEqual(sum(l.amount for l in led), 0)

    def test_over_receipt_blocked(self):
        f = self.f
        po = ps.create_order(f['buyer'], D, [(f['pen'], 10, 500)], f['u1'])
        ps.submit_order(po.pk, f['u1']); ps.approve_order(po.pk, f['u2'])
        line = po.lines.get()
        r1 = ps.create_receipt(po.pk, f['wh'], D, [(line, 7)], f['u1'])
        ps.confirm_receipt(r1.pk, f['u1'])
        r2 = ps.create_receipt(po.pk, f['wh'], D, [(line, 4)], f['u1'])
        with self.assertRaisesMessage(BusinessError, '발주보다 많이'):
            ps.confirm_receipt(r2.pk, f['u1'])
        self.assertEqual(self.bal().qty, 7)

    def test_receipt_closes_order(self):
        po = self.buy(10, 500)
        po.refresh_from_db()
        self.assertEqual(po.status, 'CLOSED')

    def test_unapproved_order_cannot_receive(self):
        f = self.f
        po = ps.create_order(f['buyer'], D, [(f['pen'], 10, 500)], f['u1'])
        with self.assertRaisesMessage(BusinessError, '확정된 발주만'):
            ps.create_receipt(po.pk, f['wh'], D, [(po.lines.get(), 10)], f['u1'])

    def test_double_confirm_blocked(self):
        self.buy(10, 500)
        s = self.sell(5)
        ss.confirm_shipment(s.pk, self.f['u1'], request_key='k1')
        with self.assertRaisesMessage(BusinessError, '이미 처리한 요청'):
            ss.confirm_shipment(s.pk, self.f['u1'], request_key='k1')
        with self.assertRaisesMessage(BusinessError, '이미 확정'):
            ss.confirm_shipment(s.pk, self.f['u1'], request_key='k2')
        self.assertEqual(self.bal().qty, 5)

    def test_shortage_rolls_back_everything(self):
        self.buy(5, 500)
        s = self.sell(6)
        with self.assertRaisesMessage(BusinessError, '재고가 부족'):
            ss.confirm_shipment(s.pk, self.f['u1'])
        s.refresh_from_db()
        self.assertEqual(s.status, 'DRAFT')
        self.assertEqual(s.order.lines.get().shipped_qty, 0)
        self.assertEqual(self.bal().qty, 5)

    def test_wrong_partner_type(self):
        with self.assertRaisesMessage(BusinessError, '매입처로 쓸 수 없는'):
            ps.create_order(self.f['seller'], D, [(self.f['pen'], 1, 1)], self.f['u1'])


class SnapshotTest(FlowMixin, TestCase):
    def test_renaming_master_keeps_old_documents(self):
        po = self.buy(10, 500)
        self.f['pen'].name = '볼펜 검정 0.7'
        self.f['pen'].save()
        self.f['buyer'].name = '가나문구유통'
        self.f['buyer'].save()
        po.refresh_from_db()
        self.assertEqual(po.partner_name, '가나문구')
        self.assertEqual(po.lines.get().item_name, '볼펜 검정')


class PartnerPriceTest(FlowMixin, TestCase):
    def test_price_from_period_and_overlap_blocked(self):
        import datetime as dt
        from django.db import IntegrityError, transaction
        from django.db.backends.postgresql.psycopg_any import DateRange
        from masters.models import PartnerPrice
        f = self.f
        PartnerPrice.objects.create(partner=f['buyer'], item=f['pen'], kind='BUY', price=480,
                                    period=DateRange(dt.date(2027, 1, 1), dt.date(2027, 4, 1), '[)'))
        PartnerPrice.objects.create(partner=f['buyer'], item=f['pen'], kind='BUY', price=520,
                                    period=DateRange(dt.date(2027, 4, 1), None, '[)'))
        with self.assertRaises(IntegrityError), transaction.atomic():
            PartnerPrice.objects.create(partner=f['buyer'], item=f['pen'], kind='BUY', price=1,
                                        period=DateRange(dt.date(2027, 3, 1), None, '[)'))
        po1 = ps.create_order(f['buyer'], dt.date(2027, 3, 31), [(f['pen'], 1, None)], f['u1'])
        po2 = ps.create_order(f['buyer'], dt.date(2027, 4, 1), [(f['pen'], 1, None)], f['u1'])
        self.assertEqual((po1.total, po2.total), (480, 520))
        with self.assertRaisesMessage(BusinessError, '단가를 넣거나'):
            ps.create_order(f['buyer'], D, [(f['note'], 1, None)], f['u1'])


class MasterInUseTest(FlowMixin, TestCase):
    def test_used_master_cannot_be_deleted(self):
        from django.db.models import ProtectedError
        self.buy(10, 500)
        with self.assertRaises(ProtectedError):
            self.f['pen'].delete()
        with self.assertRaises(ProtectedError):
            self.f['buyer'].delete()


class CancelTest(FlowMixin, TestCase):
    def test_cancel_rules(self):
        po = ps.create_order(self.f['buyer'], D, [(self.f['pen'], 1, 500)], self.f['u1'])
        ps.cancel_order(po.pk, self.f['u1'])
        po.refresh_from_db()
        self.assertEqual(po.status, 'CANCELED')
        po2 = self.buy(10, 500)                          # 확정·입고까지 된 발주
        with self.assertRaisesMessage(BusinessError, '상태에서는 할 수 없습니다'):
            ps.cancel_order(po2.pk, self.f['u1'])
        s = self.sell(3)                                 # 수주 확정 + 출고 작성(확정 전)
        ss.cancel_order(s.order_id, self.f['u1'])        # 출고 확정 전이면 취소 가능
        with self.assertRaisesMessage(BusinessError, '확정 상태의 수주만'):
            ss.confirm_shipment(s.pk, self.f['u1'])      # 취소된 수주의 출고는 확정 못 함
        s2 = self.sell(2)
        ss.confirm_shipment(s2.pk, self.f['u1'])
        with self.assertRaisesMessage(BusinessError, '반품으로'):
            ss.cancel_order(s2.order_id, self.f['u1'])
