from django.db import models
from django.db.models import F, Q

from common.models import Stamped


class TradeVoucher(Stamped):
    """거래 전표(매입·매출). 입고·출고·반품을 확정하면 자동으로 한 장 생긴다.
    회계(복식부기) 전표가 아니다. 2권에서 이 전표를 분개로 바꾼다.
    반품 전표는 금액이 음수다."""
    PURCHASE, SALES = 'PURCHASE', 'SALES'
    doc_no = models.CharField(max_length=20, unique=True)
    kind = models.CharField(max_length=8, choices=[(PURCHASE, '매입'), (SALES, '매출')])
    partner = models.ForeignKey('masters.Partner', on_delete=models.PROTECT, related_name='vouchers')
    voucher_date = models.DateField()
    source_type = models.CharField(max_length=10)  # RECEIPT SHIPMENT RETURN
    source_id = models.BigIntegerField()
    supply_amount = models.BigIntegerField()
    vat = models.BigIntegerField()
    total = models.BigIntegerField()
    paid = models.BigIntegerField(default=0, db_default=0)  # 배분된 수금·지급 합계(부호는 total 과 같음)

    @property
    def outstanding(self):
        return self.total - self.paid

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['source_type', 'source_id'], name='uq_voucher_source'),
            models.CheckConstraint(condition=Q(total=F('supply_amount') + F('vat')), name='ck_voucher_total'),
            models.CheckConstraint(condition=(Q(total__gte=0) & Q(paid__gte=0) & Q(paid__lte=F('total'))) |
                                             (Q(total__lt=0) & Q(paid__lte=0) & Q(paid__gte=F('total'))),
                                   name='ck_voucher_paid'),
        ]
        indexes = [models.Index(fields=['partner', 'kind', 'voucher_date'], name='ix_voucher_partner')]


class Payment(Stamped):
    """수금(IN: 매출처에서 받음)·지급(OUT: 매입처에 줌)."""
    IN, OUT = 'IN', 'OUT'
    doc_no = models.CharField(max_length=20, unique=True)
    kind = models.CharField(max_length=3, choices=[(IN, '수금'), (OUT, '지급')])
    partner = models.ForeignKey('masters.Partner', on_delete=models.PROTECT, related_name='payments')
    paid_date = models.DateField()
    amount = models.BigIntegerField()
    method_code = models.CharField(max_length=10, default='BANK', db_default='BANK')  # 공통 코드 PAY_METHOD
    allocated = models.BigIntegerField(default=0, db_default=0)
    memo = models.CharField(max_length=200, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name='ck_payment_amount'),
            models.CheckConstraint(condition=Q(allocated__gte=0) & Q(allocated__lte=F('amount')),
                                   name='ck_payment_allocated'),
        ]


class PaymentAllocation(models.Model):
    """수금·지급을 어느 전표에 얼마나 맞췄나. 부분 결제는 여러 줄로."""
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name='allocations')
    voucher = models.ForeignKey(TradeVoucher, on_delete=models.PROTECT, related_name='allocations')
    amount = models.BigIntegerField()

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name='ck_alloc_amount')]


class PartnerOpeningBalance(Stamped):
    """시스템을 쓰기 전의 미수금(RECV)·미지급금(PAY)."""
    partner = models.ForeignKey('masters.Partner', on_delete=models.PROTECT)
    kind = models.CharField(max_length=4, choices=[('RECV', '미수금'), ('PAY', '미지급금')])
    amount = models.BigIntegerField()
    as_of = models.DateField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=['partner', 'kind'], name='uq_partner_opening')]


class PeriodClose(models.Model):
    """월 마감. 마감한 달의 날짜로는 새 거래를 확정할 수 없다."""
    yyyymm = models.CharField(max_length=6, unique=True)
    closed_at = models.DateTimeField(auto_now_add=True)
    closed_by = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='+')
