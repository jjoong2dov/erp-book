"""6장: 퇴사 처리."""
from django.db import transaction
from django.db.models import F

from common.services import BusinessError, audit


@transaction.atomic
def retire(user, day, by):
    """퇴사 처리: 지우지 않고 비활성 + 퇴사일. 이미 열린 로그인도 다음 요청부터 끊긴다
    (Django 는 요청마다 사용자를 다시 읽고, 비활성 사용자는 로그인으로 보지 않는다).
    돌려주는 값: 이 사람 차례에서 멈춰 있는 결재 문서 목록 — 회수하고 결재선을 바꿔 다시 올려야 한다."""
    from approval.models import ApprovalLine
    if user.pk == by.pk:
        raise BusinessError('자기 자신을 퇴사 처리할 수 없습니다.')
    if not user.is_active:
        raise BusinessError('이미 퇴사 처리된 사용자입니다.')
    user.is_active, user.retired_at = False, day
    user.save(update_fields=['is_active', 'retired_at'])
    audit(by, 'RETIRE', user, after={'retired_at': day.isoformat()})
    return [l.doc for l in ApprovalLine.objects.select_related('doc').filter(
        approver=user, status='WAITING', doc__status='IN_PROGRESS', doc__current_step=F('step'))]
