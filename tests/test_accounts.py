import datetime as dt

from django.test import TestCase

from accounts.models import DataScope, Department, User
from accounts.services import retire
from approval import services as ap
from common.services import BusinessError
from common.web import scope_of, scoped
from purchase import services as ps
from purchase.models import PurchaseOrder

from .factories import D, base


class RetireAndScopeTest(TestCase):
    def setUp(self):
        self.f = base()
        self.admin = User.objects.create_superuser('admin', password='pw-12345678')

    def test_retire_returns_waiting_approvals(self):
        po = ps.create_order(self.f['buyer'], D, [(self.f['pen'], 1, 500)], self.f['u1'])
        doc = ap.submit(po.pk, [self.f['u2']], self.f['u1'])
        waiting = retire(self.f['u2'], dt.date(2027, 3, 31), self.admin)
        self.assertEqual(waiting, [doc])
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

    def test_data_scope_own_dept_all(self):
        other = Department.objects.create(code='D20', name='구매팀')
        out = User.objects.create_user('choi', password='pw-12345678', department=other)
        for u in (self.f['u1'], self.f['u2'], out):
            ps.create_order(self.f['buyer'], D, [(self.f['pen'], 1, 500)], u)
        qs = PurchaseOrder.objects.all()
        u1 = self.f['u1']
        self.assertEqual(scoped(qs, u1).count(), 1)                       # 기본 OWN
        DataScope.objects.create(user=u1, scope='DEPT')
        u1 = User.objects.get(pk=u1.pk)
        self.assertEqual(scoped(qs, u1).count(), 2)                       # 같은 부서 kim·lee
        u1.data_scope.scope = 'ALL'
        u1.data_scope.save()
        self.assertEqual(scoped(qs, User.objects.get(pk=u1.pk)).count(), 3)
        self.assertEqual(scoped(qs, self.admin).count(), 3)                # 최고 관리자는 늘 전체
