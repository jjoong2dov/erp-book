"""17장: 확정된 문서마다 감사 기록이 있는지 점검한다. 빠진 것이 있으면 종료 코드 1."""
import sys

from django.core.management.base import BaseCommand

from common.models import AuditLog


def targets():
    from finance.models import Payment
    from inventory.models import ReturnDoc, StockAdjustment, StockCount
    from purchase.models import Receipt
    from sales.models import Shipment
    yield Receipt, Receipt.objects.filter(status='CONFIRMED')
    yield Shipment, Shipment.objects.filter(status='CONFIRMED')
    yield ReturnDoc, ReturnDoc.objects.filter(status='CONFIRMED')
    yield StockAdjustment, StockAdjustment.objects.filter(status='CONFIRMED')
    yield StockCount, StockCount.objects.filter(status='CONFIRMED')
    yield Payment, Payment.objects.all()


def missing():
    out = []
    for model, qs in targets():
        table = model._meta.db_table
        have = set(AuditLog.objects.filter(table=table).values_list('row_id', flat=True))
        out += [(table, pk, no) for pk, no in qs.values_list('pk', 'doc_no') if pk not in have]
    return out


class Command(BaseCommand):
    help = '확정 문서의 감사 기록 누락 점검'

    def handle(self, *args, **opts):
        rows = missing()
        for table, pk, no in rows:
            self.stdout.write(f'감사 기록 없음: {table} id={pk} {no}')
        if rows:
            self.stdout.write(self.style.ERROR(f'{len(rows)}건 빠졌습니다.'))
            sys.exit(1)
        self.stdout.write(self.style.SUCCESS('확정 문서의 감사 기록이 모두 있습니다.'))
