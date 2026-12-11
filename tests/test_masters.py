"""9장: 기준 정보. 발주(11장) 없이 기준 정보만으로 확인한다."""
import datetime as dt

from django.db import IntegrityError, transaction
from django.db.backends.postgresql.psycopg_any import DateRange
from django.db.models import ProtectedError
from django.test import TestCase

from masters.models import PartnerPrice
from masters.services import price_on

from .factories import base


class PartnerPriceTest(TestCase):
    def setUp(self):
        self.f = base()

    def price(self, price, start, end=None, item=None):
        return PartnerPrice.objects.create(partner=self.f['buyer'], item=item or self.f['pen'], kind='BUY',
                                           price=price, period=DateRange(start, end, '[)'))

    def test_price_from_period_and_overlap_blocked(self):
        self.price(480, dt.date(2027, 1, 1), dt.date(2027, 4, 1))
        self.price(520, dt.date(2027, 4, 1))                       # 끝 날짜 = 다음 시작일: 빈틈도 겹침도 없다
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.price(1, dt.date(2027, 3, 1))                     # 3월이 앞 단가와 겹친다
        f = self.f
        self.assertEqual(price_on(f['buyer'], f['pen'], 'BUY', dt.date(2027, 3, 31)), 480)
        self.assertEqual(price_on(f['buyer'], f['pen'], 'BUY', dt.date(2027, 4, 1)), 520)
        self.assertIsNone(price_on(f['buyer'], f['pen'], 'BUY', dt.date(2026, 12, 31)))   # 시작 전
        self.assertIsNone(price_on(f['buyer'], f['note'], 'BUY', dt.date(2027, 4, 1)))    # 단가 없는 품목


class MasterInUseTest(TestCase):
    def test_used_master_cannot_be_deleted(self):
        f = base()
        PartnerPrice.objects.create(partner=f['buyer'], item=f['pen'], kind='BUY', price=500,
                                    period=DateRange(dt.date(2027, 1, 1), None, '[)'))
        with self.assertRaises(ProtectedError):
            f['pen'].delete()                  # 단가가 가리키는 품목
        with self.assertRaises(ProtectedError):
            f['buyer'].delete()                # 단가가 가리키는 거래처
        f['note'].delete()                     # 아무도 안 가리키면 지워진다
