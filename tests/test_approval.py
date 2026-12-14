from django.test import TestCase

from accounts.models import User
from approval import services as ap
from common.services import BusinessError
from purchase import services as ps

from .factories import D, base


class ApprovalTest(TestCase):
    def setUp(self):
        self.f = base()
        self.boss = User.objects.create_user('park', password='pw-12345678')
        self.po = ps.create_order(self.f['buyer'], D, [(self.f['pen'], 10, 500)], self.f['u1'])

    def status(self):
        self.po.refresh_from_db()
        return self.po.status

    def test_two_step_approval_confirms_order(self):
        doc = ap.submit(self.po.pk, [self.f['u2'], self.boss], self.f['u1'])
        self.assertEqual(self.status(), 'SUBMITTED')
        with self.assertRaisesMessage(BusinessError, '차례가 아닙니다'):
            ap.approve(doc.pk, self.boss)
        ap.approve(doc.pk, self.f['u2'])
        self.assertEqual(ap.inbox(self.boss), [doc])
        ap.approve(doc.pk, self.boss)
        self.assertEqual(self.status(), 'APPROVED')

    def test_reject_then_resubmit(self):
        doc = ap.submit(self.po.pk, [self.f['u2']], self.f['u1'])
        with self.assertRaisesMessage(BusinessError, '반려 사유'):
            ap.reject(doc.pk, self.f['u2'], '')
        ap.reject(doc.pk, self.f['u2'], '단가 확인 필요')
        self.assertEqual(self.status(), 'REJECTED')
        doc2 = ap.submit(self.po.pk, [self.f['u2']], self.f['u1'])
        ap.approve(doc2.pk, self.f['u2'])
        self.assertEqual(self.status(), 'APPROVED')

    def test_recall_only_before_any_approval(self):
        doc = ap.submit(self.po.pk, [self.f['u2'], self.boss], self.f['u1'])
        ap.approve(doc.pk, self.f['u2'])
        with self.assertRaisesMessage(BusinessError, '회수할 수 없습니다'):
            ap.recall(doc.pk, self.f['u1'])
        po2 = ps.create_order(self.f['buyer'], D, [(self.f['pen'], 1, 500)], self.f['u1'])
        d2 = ap.submit(po2.pk, [self.f['u2']], self.f['u1'])
        ap.recall(d2.pk, self.f['u1'])
        po2.refresh_from_db()
        self.assertEqual(po2.status, 'DRAFT')

    def test_line_rules(self):
        with self.assertRaisesMessage(BusinessError, '자기 문서'):
            ap.submit(self.po.pk, [self.f['u1']], self.f['u1'])
        self.f['u2'].is_active = False
        self.f['u2'].save()
        with self.assertRaisesMessage(BusinessError, '퇴사'):
            ap.submit(self.po.pk, [self.f['u2']], self.f['u1'])
        with self.assertRaisesMessage(BusinessError, '작성자만'):
            ap.submit(self.po.pk, [self.boss], self.f['u2'])
        self.assertEqual(self.status(), 'DRAFT')

    def test_finished_doc_cannot_be_touched(self):
        doc = ap.submit(self.po.pk, [self.f['u2']], self.f['u1'])
        ap.approve(doc.pk, self.f['u2'])
        with self.assertRaisesMessage(BusinessError, '이미 끝난'):
            ap.reject(doc.pk, self.f['u2'], '늦게 반려')
