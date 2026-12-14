"""예제상사 초기 데이터: 역할(권한 그룹)·부서·사용자·코드.
python manage.py seed_demo  (여러 번 실행해도 같은 결과)"""
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import DataScope, Department, User
from common.models import CommonCode, CommonCodeGroup

ROLES = {'구매': [], '창고': [], '영업': [], '재무': [], '기준정보': []}   # 권한은 9장부터 화면과 함께 붙인다
# (아이디, 성, 이름, 부서, 역할들, 데이터 범위)
USERS = [
    ('kim', '김', '구매', 'BUY', ['구매'], 'DEPT'),
    ('lee', '이', '팀장', 'BUY', ['구매'], 'DEPT'),
    ('park', '박', '영업', 'SALES', ['영업'], 'OWN'),
    ('han', '한', '창고', 'LOGI', ['창고'], 'ALL'),
    ('choi', '최', '재무', 'FIN', ['재무', '기준정보'], 'ALL'),
]
CODES = {
    'UNIT': [('EA', '개'), ('BOX', '상자'), ('PK', '묶음')],
    'POSITION': [('STAFF', '사원'), ('MGR', '팀장'), ('CEO', '대표')],
    'ADJ_REASON': [('BROKEN', '파손'), ('LOST', '분실'), ('FOUND', '발견'), ('COUNT', '실사 차이')],
    'PAY_METHOD': [('BANK', '계좌 이체'), ('CARD', '카드'), ('CASH', '현금')],
}


class Command(BaseCommand):
    help = '예제상사 초기 데이터'

    def add_arguments(self, p):
        p.add_argument('--password', default='demo-pass-2027')

    @transaction.atomic
    def handle(self, *a, password, **kw):
        for g, codes in CODES.items():
            grp, _ = CommonCodeGroup.objects.get_or_create(code=g, defaults={'name': g})
            for i, (c, n) in enumerate(codes):
                CommonCode.objects.update_or_create(group=grp, code=c, defaults={'name': n, 'sort': i})
        for name, perms in ROLES.items():
            g, _ = Group.objects.get_or_create(name=name)
            g.permissions.set([Permission.objects.get(content_type__app_label=p.split('.')[0],
                                                      codename=p.split('.')[1]) for p in perms])
        depts = {c: Department.objects.get_or_create(code=c, defaults={'name': n})[0]
                 for c, n in [('BUY', '구매팀'), ('SALES', '영업팀'), ('LOGI', '물류팀'), ('FIN', '재무팀')]}
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', password=password)
        for un, last, first, d, roles, scope in USERS:
            u, created = User.objects.get_or_create(username=un, defaults=dict(
                last_name=last, first_name=first, department=depts[d]))
            if created:
                u.set_password(password)
                u.save()
            u.groups.set(Group.objects.filter(name__in=roles))
            DataScope.objects.update_or_create(user=u, defaults={'scope': scope})
        if kw.get('verbosity', 1):
            self.stdout.write(self.style.SUCCESS('예제 데이터를 넣었습니다.'))
