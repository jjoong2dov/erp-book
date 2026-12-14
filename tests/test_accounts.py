import datetime as dt

from django.test import TestCase

from accounts.models import Department, User
from accounts.services import retire
from common.services import BusinessError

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
