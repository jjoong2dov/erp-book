"""원장과 잔액 대사. python manage.py check_stock [--fix]"""
from django.core.management.base import BaseCommand
from django.db import transaction

from inventory.services import reconcile


class Command(BaseCommand):
    help = '재고 원장과 잔액이 맞는지 확인'

    def add_arguments(self, p):
        p.add_argument('--fix', action='store_true', help='다르면 잔액을 원장 기준으로 다시 만든다')

    def handle(self, *a, fix, **kw):
        with transaction.atomic():
            diffs = reconcile(fix=fix)
        if not diffs:
            self.stdout.write(self.style.SUCCESS('원장과 잔액이 모두 맞습니다.'))
            return
        for (item, wh), bal, led in diffs:
            self.stdout.write(f'품목 {item} 창고 {wh}: 잔액 {bal} / 원장 합계 {led}')
        self.stdout.write(self.style.WARNING(f'{len(diffs)}건 다름' + (' → 잔액을 원장 기준으로 고쳤습니다.' if fix else '')))
