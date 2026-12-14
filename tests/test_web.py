"""화면을 실제로 눌러 보는 시험."""
import datetime as dt

from django.core.management import call_command
from django.test import TestCase

from accounts.models import User

PW = 'demo-pass-2027'
TODAY = dt.date.today().isoformat()


def lines(*rows):
    d = {'form-TOTAL_FORMS': '5', 'form-INITIAL_FORMS': '0', 'form-MIN_NUM_FORMS': '0', 'form-MAX_NUM_FORMS': '1000'}
    for i, (item, qty, price) in enumerate(rows):
        d.update({f'form-{i}-item': item, f'form-{i}-qty': qty, f'form-{i}-price': price})
    return d


class WebFlowTest(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)
        self.u = {u.username: u for u in User.objects.all()}

    def login(self, name):
        self.client.logout()
        self.assertTrue(self.client.login(username=name, password=PW))

    def test_permissions_and_scope(self):
        self.login('park')
        self.client.logout()
        self.assertRedirects(self.client.get('/'), '/login/?next=/')       # 업무 화면 권한 시험은 9장부터

    def test_retired_user_open_session_is_cut(self):
        self.login('kim')
        self.assertEqual(self.client.get('/').status_code, 200)
        u = self.u['kim']
        u.is_active = False                     # 퇴사 처리
        u.save()
        self.assertRedirects(self.client.get('/'), '/login/?next=/')  # 이미 열린 로그인도 끊김

    def test_retired_user_cannot_login(self):
        u = self.u['kim']
        u.is_active = False
        u.save()
        self.assertFalse(self.client.login(username='kim', password=PW))


class EveryPageOpensTest(TestCase):
    """메뉴의 모든 화면이 관리자에게 열리는지(템플릿 오류를 잡는 그물)."""

    def test_pages(self):
        call_command('seed_demo', verbosity=0)
        self.client.login(username='admin', password=PW)
        urls = ['/', '/login/']
        for u in urls:
            with self.subTest(url=u):
                self.assertEqual(self.client.get(u).status_code, 200, u)
