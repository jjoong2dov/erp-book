"""18장: 한 달 영업 시나리오. 단계마다 손으로 계산한 기대 수치를 확인한다.
숫자는 18장 본문의 표와 같다. 하나라도 바뀌면 본문의 표도 함께 고친다."""
import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.test import TestCase

from approval import services as ap
from common.management.commands.check_audit import missing
from common.services import BusinessError
from finance import services as fs
from finance.models import PartnerOpeningBalance, TradeVoucher
from inventory import doc_services as ds
from inventory.models import StockBalance, StockOpening
from inventory.services import post_openings, reconcile
from purchase import services as ps
from sales import services as ss

from .factories import base


def day(m, d):
    return dt.date(2027, m, d)


class MonthScenarioTest(TestCase):
    def setUp(self):
        self.f = base()
        from accounts.models import User
        self.boss = User.objects.create_user('park', password='pw-12345678')

    def bal(self, item):
        b = StockBalance.objects.get(item=item, warehouse=self.f['wh'])
        return b.qty, b.amount, b.avg_cost

    def test_one_month(self):
        f, kim, lee = self.f, self.f['u1'], self.f['u2']
        pen, note, wh = f['pen'], f['note'], f['wh']

        # 1. 기초: 볼펜 20개 @450, 다라상회 미수금 50,000
        StockOpening.objects.create(item=pen, warehouse=wh, qty=20, unit_cost=450, created_by=kim, updated_by=kim)
        with transaction.atomic():
            post_openings(kim)
        PartnerOpeningBalance.objects.create(partner=f['seller'], kind='RECV', amount=50000, as_of=day(2, 28),
                                             created_by=kim, updated_by=kim)
        self.assertEqual(self.bal(pen), (20, 9000, Decimal('450.0000')))

        # 2. 발주: 볼펜 100 @500, 노트 50 @1,200 → 2단계 결재
        po = ps.create_order(f['buyer'], day(3, 2), [(pen, 100, 500), (note, 50, 1200)], kim)
        self.assertEqual(po.total, 110000)
        doc = ap.submit(po.pk, [lee, self.boss], kim)
        ap.approve(doc.pk, lee)
        ap.approve(doc.pk, self.boss)
        po.refresh_from_db()
        self.assertEqual(po.status, 'APPROVED')
        pl = {l.item_id: l for l in po.lines.all()}

        # 3. 부분 입고(3/5): 볼펜 100, 노트 30
        r1 = ps.create_receipt(po.pk, wh, day(3, 5), [(pl[pen.pk], 100), (pl[note.pk], 30)], kim)
        ps.confirm_receipt(r1.pk, kim)
        self.assertEqual(self.bal(pen), (120, 59000, Decimal('491.6667')))
        self.assertEqual(self.bal(note), (30, 36000, Decimal('1200.0000')))
        v1 = TradeVoucher.objects.get(source_type='RECEIPT', source_id=r1.pk)
        self.assertEqual((v1.supply_amount, v1.vat, v1.total), (86000, 8600, 94600))
        po.refresh_from_db()
        self.assertEqual(po.status, 'APPROVED')

        # 4. 초과 입고 막힘, 나머지 20 입고(3/8) → 발주 마감
        r_over = ps.create_receipt(po.pk, wh, day(3, 8), [(pl[note.pk], 21)], kim)
        with self.assertRaisesMessage(BusinessError, '발주보다 많이'):
            ps.confirm_receipt(r_over.pk, kim)
        r2 = ps.create_receipt(po.pk, wh, day(3, 8), [(pl[note.pk], 20)], kim)
        ps.confirm_receipt(r2.pk, kim)
        po.refresh_from_db()
        self.assertEqual(po.status, 'CLOSED')
        self.assertEqual(self.bal(note), (50, 60000, Decimal('1200.0000')))
        v2 = TradeVoucher.objects.get(source_type='RECEIPT', source_id=r2.pk)
        self.assertEqual(v2.total, 26400)

        # 5. 수주·출고(3/10): 볼펜 70 @900. 원가 = 70 × 491.6667 = 34,416.669 → 34,417
        so = ss.create_order(f['seller'], day(3, 9), [(pen, 70, 900)], kim)
        ss.confirm_order(so.pk, kim)
        s1 = ss.create_shipment(so.pk, wh, day(3, 10), [(so.lines.get(), 70)], kim)
        ss.confirm_shipment(s1.pk, kim)
        self.assertEqual(self.bal(pen), (50, 24583, Decimal('491.6600')))
        sv = TradeVoucher.objects.get(source_type='SHIPMENT', source_id=s1.pk)
        self.assertEqual((sv.supply_amount, sv.vat, sv.total), (63000, 6300, 69300))

        # 6. 판매 반품(3/12): 볼펜 5, 나갈 때 원가 491.6667 → 2,458 원 되돌려 넣기
        sr = ds.create_sales_return(f['seller'], wh, day(3, 12), [(s1.lines.get(), 5)], '불량', kim)
        ds.confirm_return(sr.pk, kim)
        self.assertEqual(self.bal(pen), (55, 27041, Decimal('491.6545')))
        self.assertEqual(TradeVoucher.objects.get(source_type='RETURN', source_id=sr.pk).total, -4950)

        # 7. 구매 반품(3/13): 노트 10, 입고 단가 1,200
        rl = r1.lines.get(order_line=pl[note.pk])
        pr = ds.create_purchase_return(f['buyer'], wh, day(3, 13), [(rl, 10)], '오배송', kim)
        ds.confirm_return(pr.pk, kim)
        self.assertEqual(self.bal(note), (40, 48000, Decimal('1200.0000')))
        self.assertEqual(TradeVoucher.objects.get(source_type='RETURN', source_id=pr.pk).total, -13200)

        # 8. 수금 40,000(3/20), 지급 100,000(3/25)
        p_in = fs.record_payment('IN', f['seller'], day(3, 20), 40000, kim)
        fs.allocate(p_in.pk, sv.pk, 40000, kim)
        p_out = fs.record_payment('OUT', f['buyer'], day(3, 25), 100000, kim)
        fs.allocate(p_out.pk, v1.pk, 94600, kim)
        fs.allocate(p_out.pk, v2.pk, 5400, kim)
        self.assertEqual(fs.partner_balance(f['seller'])['receivable'], 74350)   # 50,000 + 69,300 - 4,950 - 40,000
        self.assertEqual(fs.partner_balance(f['buyer'])['payable'], 7800)        # 94,600 + 26,400 - 13,200 - 100,000

        # 9. 3월 마감 → 3월 날짜 출고 막힘, 4월 날짜는 됨. 남은 볼펜 55개를 모두 출고하면 금액도 0
        fs.close_period('202703', kim)
        so2 = ss.create_order(f['seller'], day(3, 30), [(pen, 55, 900)], kim)
        ss.confirm_order(so2.pk, kim)
        s_mar = ss.create_shipment(so2.pk, wh, day(3, 31), [(so2.lines.get(), 55)], kim)
        with self.assertRaisesMessage(BusinessError, '마감된 기간'):
            ss.confirm_shipment(s_mar.pk, kim)
        s_apr = ss.create_shipment(so2.pk, wh, day(4, 1), [(so2.lines.get(), 55)], kim)
        ss.confirm_shipment(s_apr.pk, kim)
        self.assertEqual(self.bal(pen), (0, 0, Decimal('0')))
        self.assertEqual(s_apr.lines.get().amount, 27041)    # 마지막 출고는 남은 금액을 통째로

        # 10. 끝: 재고 대사, 감사 누락 없음
        self.assertEqual(reconcile(), [])
        self.assertEqual(missing(), [])
