from django.db import transaction
from django.utils import timezone

from common.services import BusinessError, audit
from purchase import services as ps
from purchase.models import PurchaseOrder

from .models import ApprovalDoc, ApprovalHistory, ApprovalLine


@transaction.atomic
def submit(po_id, approvers, user, comment=''):
    """발주를 결재에 올린다. approvers: 순서대로 결재할 사용자 목록."""
    if not approvers:
        raise BusinessError('결재자를 한 명 이상 지정하세요.')
    if len({a.pk for a in approvers}) != len(approvers):
        raise BusinessError('같은 사람을 결재선에 두 번 넣을 수 없습니다.')
    if any(a.pk == user.pk for a in approvers):
        raise BusinessError('자기 문서를 직접 결재할 수 없습니다.')
    if any(not a.is_active for a in approvers):
        raise BusinessError('퇴사했거나 사용 중지된 결재자가 있습니다.')
    if PurchaseOrder.objects.get(pk=po_id).created_by_id != user.pk:
        raise BusinessError('작성자만 결재에 올릴 수 있습니다.')
    po = ps.submit_order(po_id, user)
    doc = ApprovalDoc.objects.create(order=po, title=f'발주 승인 {po.doc_no} {po.partner_name}',
                                     drafter=user, created_by=user, updated_by=user)
    for step, a in enumerate(approvers, 1):
        ApprovalLine.objects.create(doc=doc, step=step, approver=a)
    ApprovalHistory.objects.create(doc=doc, actor=user, action='SUBMIT', comment=comment)
    return doc


def _lock(doc_id):
    doc = ApprovalDoc.objects.select_for_update().get(pk=doc_id)
    if doc.status != 'IN_PROGRESS':
        raise BusinessError('이미 끝난 결재입니다.')
    return doc


@transaction.atomic
def approve(doc_id, user, comment=''):
    doc = _lock(doc_id)
    line = doc.lines.get(step=doc.current_step)
    if line.approver_id != user.pk:
        raise BusinessError('지금 결재할 차례가 아닙니다.')
    line.status, line.acted_at, line.comment = 'APPROVED', timezone.now(), comment
    line.save()
    ApprovalHistory.objects.create(doc=doc, actor=user, action='APPROVE', comment=comment)
    if doc.lines.filter(step__gt=doc.current_step).exists():
        doc.current_step += 1
        doc.save(update_fields=['current_step', 'updated_at'])
    else:
        doc.status = 'APPROVED'
        doc.save(update_fields=['status', 'updated_at'])
        ps.approve_order(doc.order_id, user)  # 마지막 승인 = 발주 확정
    return doc


@transaction.atomic
def reject(doc_id, user, comment):
    if not comment:
        raise BusinessError('반려 사유를 적어 주세요.')
    doc = _lock(doc_id)
    line = doc.lines.get(step=doc.current_step)
    if line.approver_id != user.pk:
        raise BusinessError('지금 결재할 차례가 아닙니다.')
    line.status, line.acted_at, line.comment = 'REJECTED', timezone.now(), comment
    line.save()
    doc.status = 'REJECTED'
    doc.save(update_fields=['status', 'updated_at'])
    ApprovalHistory.objects.create(doc=doc, actor=user, action='REJECT', comment=comment)
    ps.reject_order(doc.order_id, user)
    return doc


@transaction.atomic
def recall(doc_id, user):
    """회수: 올린 사람이, 아직 아무도 승인하지 않았을 때만."""
    doc = _lock(doc_id)
    if doc.drafter_id != user.pk:
        raise BusinessError('올린 사람만 회수할 수 있습니다.')
    if doc.lines.filter(status='APPROVED').exists():
        raise BusinessError('이미 승인한 사람이 있어 회수할 수 없습니다.')
    doc.status = 'RECALLED'
    doc.save(update_fields=['status', 'updated_at'])
    ApprovalHistory.objects.create(doc=doc, actor=user, action='RECALL')
    po = PurchaseOrder.objects.select_for_update().get(pk=doc.order_id)
    po.status = 'DRAFT'
    po.save(update_fields=['status'])
    audit(user, 'RECALL', po, before={'status': 'SUBMITTED'}, after={'status': 'DRAFT'})
    return doc


def inbox(user):
    """받은 결재: 내 차례인 진행 중 문서."""
    return [l.doc for l in ApprovalLine.objects.select_related('doc').filter(
        approver=user, status='WAITING', doc__status='IN_PROGRESS')
        if l.doc.current_step == l.step]
