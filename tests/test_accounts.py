import datetime as dt

from django.test import TestCase

from accounts.models import DataScope, Department, User
from accounts.services import retire
from common.services import BusinessError
from common.web import scope_of

from .factories import D, base


class RetireAndScopeTest(TestCase):
    def setUp(self):
        self.f = base()
        self.admin = User.objects.create_superuser('admin', password='pw-12345678')

    def test_retire(self):
        retire(self.f['u2'], dt.date(2027, 3, 31), self.admin)
        self.f['u2'].refresh_from_db()
        self.assertFalse(self.f['u2'].is_active)
        self.assertEqual(self.f['u2'].retired_at, dt.date(2027, 3, 31))
        with self.assertRaisesMessage(BusinessError, '이미 퇴사'):
            retire(self.f['u2'], dt.date(2027, 3, 31), self.admin)
        with self.assertRaisesMessage(BusinessError, '자기 자신'):
            retire(self.admin, dt.date(2027, 3, 31), self.admin)

    def test_scope_of(self):
        u1 = self.f['u1']
        self.assertEqual(scope_of(u1), 'OWN')                              # 정하지 않으면 내 것만
        DataScope.objects.create(user=u1, scope='DEPT')
        self.assertEqual(scope_of(User.objects.get(pk=u1.pk)), 'DEPT')
        self.assertEqual(scope_of(self.admin), 'ALL')                      # 최고 관리자는 늘 전체
