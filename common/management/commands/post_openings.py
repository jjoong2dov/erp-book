"""기초 재고 반영. python manage.py post_openings --user admin"""
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from inventory.services import post_openings


class Command(BaseCommand):
    help = '아직 반영하지 않은 기초 재고를 원장에 넣는다'

    def add_arguments(self, p):
        p.add_argument('--user', required=True)

    def handle(self, *a, user, **kw):
        with transaction.atomic():
            n = post_openings(User.objects.get(username=user))
        self.stdout.write(self.style.SUCCESS(f'기초 재고 {n}건을 반영했습니다.'))
