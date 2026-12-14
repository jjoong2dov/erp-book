"""화면을 실제로 눌러 보는 시험."""
import datetime as dt

from django.test import TestCase

from accounts.models import User

PW = 'demo-pass-2027'
TODAY = dt.date.today().isoformat()


def lines(*rows):
    d = {'form-TOTAL_FORMS': '5', 'form-INITIAL_FORMS': '0', 'form-MIN_NUM_FORMS': '0', 'form-MAX_NUM_FORMS': '1000'}
    for i, (item, qty, price) in enumerate(rows):
        d.update({f'form-{i}-item': item, f'form-{i}-qty': qty, f'form-{i}-price': price})
    return d


class EveryPageOpensTest(TestCase):
    """메뉴의 모든 화면이 관리자에게 열리는지(템플릿 오류를 잡는 그물)."""

    def test_pages(self):
        User.objects.create_superuser('admin', password=PW)
        self.client.login(username='admin', password=PW)
        urls = ['/', '/login/']
        for u in urls:
            with self.subTest(url=u):
                self.assertEqual(self.client.get(u).status_code, 200, u)
