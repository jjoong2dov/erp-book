from django.db import IntegrityError, transaction

from .models import AuditLog, DocSequence, RequestKey


class BusinessError(Exception):
    """업무 규칙 위반. 화면에는 메시지를 그대로 보여 준다."""


def next_doc_no(doc_type, day):
    """문서 번호 발급: PO-2027-0001. 반드시 바깥 트랜잭션 안에서 부른다."""
    seq, _ = DocSequence.objects.get_or_create(doc_type=doc_type, year=day.year)
    seq = DocSequence.objects.select_for_update().get(pk=seq.pk)  # 동시에 받아도 한 명씩
    seq.last_no += 1
    seq.save(update_fields=['last_no'])
    return f'{doc_type}-{day.year}-{seq.last_no:04d}'


def use_request_key(key):
    """같은 요청 열쇠가 이미 쓰였으면 BusinessError. 트랜잭션 안에서 부른다."""
    if not key:
        return
    try:
        with transaction.atomic():
            RequestKey.objects.create(key=key)
    except IntegrityError:
        raise BusinessError('이미 처리한 요청입니다.')


def audit(actor, action, obj, before=None, after=None, ip=None):
    AuditLog.objects.create(actor=actor, action=action, table=obj._meta.db_table,
                            row_id=obj.pk, before=before, after=after, ip=ip)
