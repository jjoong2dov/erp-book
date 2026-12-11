"""8장: 문서 번호·요청 열쇠·감사 기록 함수. 업무 문서(11장~) 없이 확인한다."""
import datetime as dt

from django.db import transaction
from django.test import TestCase

from common.models import AuditLog
from common.services import BusinessError, audit, next_doc_no, use_request_key

from .factories import base


class CommonServicesTest(TestCase):
    def test_doc_no_per_type_and_year(self):
        with transaction.atomic():
            got = [next_doc_no('PO', dt.date(2027, 3, 2)), next_doc_no('PO', dt.date(2027, 12, 31)),
                   next_doc_no('SO', dt.date(2027, 3, 2)), next_doc_no('PO', dt.date(2028, 1, 1))]
        self.assertEqual(got, ['PO-2027-0001', 'PO-2027-0002', 'SO-2027-0001', 'PO-2028-0001'])

    def test_request_key_only_once(self):
        with transaction.atomic():
            use_request_key('k1')
            use_request_key(None)          # 열쇠가 없으면 검사하지 않는다
        with self.assertRaisesMessage(BusinessError, '이미 처리한 요청'), transaction.atomic():
            use_request_key('k1')

    def test_audit_row(self):
        f = base()
        audit(f['u1'], 'TEST', f['u2'], before={'a': 1}, after={'a': 2})
        a = AuditLog.objects.get()
        self.assertEqual((a.actor, a.action, a.table, a.row_id), (f['u1'], 'TEST', 'accounts_user', f['u2'].pk))
        self.assertEqual((a.before, a.after), ({'a': 1}, {'a': 2}))
