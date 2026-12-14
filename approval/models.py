from django.conf import settings
from django.db import models
from django.db.models import Q

from common.models import Stamped


class ApprovalDoc(Stamped):
    """결재 문서. 1권은 발주 승인 한 종류. 반려 뒤 다시 올리면 새 결재 문서가 생긴다."""
    IN_PROGRESS, APPROVED, REJECTED, RECALLED = 'IN_PROGRESS', 'APPROVED', 'REJECTED', 'RECALLED'
    STATUSES = [(IN_PROGRESS, '진행 중'), (APPROVED, '승인'), (REJECTED, '반려'), (RECALLED, '회수')]
    order = models.ForeignKey('purchase.PurchaseOrder', on_delete=models.PROTECT,
                              related_name='approvals')
    title = models.CharField(max_length=200)
    drafter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                related_name='drafted_approvals')
    status = models.CharField(max_length=12, choices=STATUSES, default=IN_PROGRESS, db_default=IN_PROGRESS)
    current_step = models.PositiveSmallIntegerField(default=1)

    class Meta:
        constraints = [
            # 한 발주에 진행 중인 결재는 하나뿐
            models.UniqueConstraint(fields=['order'], condition=Q(status='IN_PROGRESS'),
                                    name='uq_one_open_approval_per_po'),
            models.CheckConstraint(condition=Q(status__in=['IN_PROGRESS', 'APPROVED',
                                                           'REJECTED', 'RECALLED']),
                                   name='ck_approval_status'),
        ]


class ApprovalLine(models.Model):
    WAITING, APPROVED, REJECTED = 'WAITING', 'APPROVED', 'REJECTED'
    doc = models.ForeignKey(ApprovalDoc, on_delete=models.CASCADE, related_name='lines')
    step = models.PositiveSmallIntegerField()
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                 related_name='approval_lines')
    status = models.CharField(max_length=8, default=WAITING, db_default=WAITING)
    acted_at = models.DateTimeField(null=True, blank=True)
    comment = models.CharField(max_length=200, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['doc', 'step'], name='uq_approval_step')]
        ordering = ['doc', 'step']


class ApprovalHistory(models.Model):
    doc = models.ForeignKey(ApprovalDoc, on_delete=models.CASCADE, related_name='history')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+')
    action = models.CharField(max_length=10)  # SUBMIT APPROVE REJECT RECALL
    comment = models.CharField(max_length=200, blank=True)
    at = models.DateTimeField(auto_now_add=True)


class Attachment(models.Model):
    doc = models.ForeignKey(ApprovalDoc, on_delete=models.PROTECT, related_name='attachments')
    file = models.FileField(upload_to='attach/%Y/%m/')
    original_name = models.CharField(max_length=200)
    size = models.BigIntegerField()
    uploader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+')
    uploaded_at = models.DateTimeField(auto_now_add=True)
