"""예제상사 초기 데이터: 부서·사용자.
python manage.py seed_demo  (여러 번 실행해도 같은 결과)"""
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Department, User

# (아이디, 성, 이름, 부서)
USERS = [
    ('kim', '김', '구매', 'BUY'),
    ('lee', '이', '팀장', 'BUY'),
    ('park', '박', '영업', 'SALES'),
    ('han', '한', '창고', 'LOGI'),
    ('choi', '최', '재무', 'FIN'),
]


class Command(BaseCommand):
    help = '예제상사 초기 데이터'

    def add_arguments(self, p):
        p.add_argument('--password', default='demo-pass-2027')

    @transaction.atomic
    def handle(self, *a, password, **kw):
        depts = {c: Department.objects.get_or_create(code=c, defaults={'name': n})[0]
                 for c, n in [('BUY', '구매팀'), ('SALES', '영업팀'), ('LOGI', '물류팀'), ('FIN', '재무팀')]}
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', password=password)
        for un, last, first, d in USERS:
            u, created = User.objects.get_or_create(username=un, defaults=dict(
                last_name=last, first_name=first, department=depts[d]))
            if created:
                u.set_password(password)
                u.save()
        if kw.get('verbosity', 1):
            self.stdout.write(self.style.SUCCESS('예제 데이터를 넣었습니다.'))
