from django.db import models
from django.db.models import F, Q

from common.models import Stamped
from masters.models import Item, Warehouse


class StockBalance(models.Model):
    """품목·창고별 현재 재고. 입출고는 반드시 이 행을 잠근 뒤 바꾼다."""
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name='balances')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='balances')
    qty = models.BigIntegerField(default=0, db_default=0)
    amount = models.BigIntegerField(default=0, db_default=0)  # 재고 금액(원)
    avg_cost = models.DecimalField(max_digits=18, decimal_places=4, default=0, db_default=0)  # 이동평균 단가

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['item', 'warehouse'], name='uq_stock_balance'),
            models.CheckConstraint(condition=Q(qty__gte=0), name='ck_stock_nonneg'),
            models.CheckConstraint(condition=Q(amount__gte=0), name='ck_stock_amount_nonneg'),
        ]


class StockLedger(models.Model):
    """재고 원장. 모든 움직임이 한 줄씩 쌓인다. 고치거나 지우지 않는다."""
    OPEN, RECEIPT, SHIP, SALES_RET, PURCH_RET, ADJUST = (
        'OPEN', 'RECEIPT', 'SHIP', 'SRET', 'PRET', 'ADJ')
    SOURCES = [(OPEN, '기초'), (RECEIPT, '입고'), (SHIP, '출고'), (SALES_RET, '판매 반품'),
               (PURCH_RET, '구매 반품'), (ADJUST, '조정')]
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name='ledger')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='ledger')
    moved_at = models.DateTimeField()
    qty = models.BigIntegerField()  # 들어오면 +, 나가면 -
    unit_cost = models.DecimalField(max_digits=18, decimal_places=4)
    amount = models.BigIntegerField()  # 들어오면 +, 나가면 -
    balance_qty = models.BigIntegerField()  # 이 줄 반영 뒤 잔량
    balance_amount = models.BigIntegerField()
    source_type = models.CharField(max_length=7, choices=SOURCES)
    source_line_id = models.BigIntegerField()  # 원문서 품목 줄 id
    created_by = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~Q(qty=0), name='ck_ledger_qty_nonzero'),
            # 같은 원문서 줄이 원장에 두 번 들어가지 않게(중복 확정 방지의 마지막 벽)
            models.UniqueConstraint(fields=['source_type', 'source_line_id'], name='uq_ledger_source'),
        ]
        indexes = [models.Index(fields=['item', 'warehouse', 'id'], name='ix_ledger_item')]


class StockOpening(Stamped):
    """기초 재고. 시스템을 처음 쓰는 날의 실제 재고."""
    item = models.ForeignKey(Item, on_delete=models.PROTECT)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT)
    qty = models.BigIntegerField()
    unit_cost = models.DecimalField(max_digits=18, decimal_places=4)
    posted = models.BooleanField(default=False, db_default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['item', 'warehouse'], name='uq_stock_opening'),
            models.CheckConstraint(condition=Q(qty__gt=0), name='ck_opening_qty'),
        ]
