import threading

from django.db import close_old_connections, connection, transaction
from django.test import TransactionTestCase

from common.services import BusinessError
from inventory.models import StockBalance
from purchase import services as ps

from .factories import D, base


class ConcurrentDocNoTest(TransactionTestCase):
    """새해 첫 번호를 다섯 명이 동시에 받아도 번호가 겹치지 않는다."""

    def test_numbers_unique(self):
        from common.services import next_doc_no
        import datetime as dt
        start, got, errors = threading.Barrier(5), [], []

        def take():
            try:
                start.wait(5)
                with transaction.atomic():
                    got.append(next_doc_no('PO', dt.date(2030, 1, 1)))
            except Exception as e:      # 시험 판정은 메인 스레드에서
                errors.append(repr(e))
            finally:
                connection.close()

        ts = [threading.Thread(target=take) for _ in range(5)]
        [t.start() for t in ts]
        [t.join(10) for t in ts]
        self.assertEqual(errors, [])
        self.assertEqual(sorted(got), [f'PO-2030-000{i}' for i in range(1, 6)])
