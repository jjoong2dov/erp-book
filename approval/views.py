from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from common.services import BusinessError

from . import services as ap
from .models import ApprovalDoc


def _visible(user):
    """결재 문서는 올린 사람과 결재선에 있는 사람만 본다."""
    if user.is_superuser:
        return ApprovalDoc.objects.all()
    return ApprovalDoc.objects.filter(Q(drafter=user) | Q(lines__approver=user)).distinct()


@login_required
def inbox(request):
    sent = ApprovalDoc.objects.filter(drafter=request.user).order_by('-id')[:50]
    done = _visible(request.user).filter(lines__approver=request.user).exclude(
        status='IN_PROGRESS').order_by('-id')[:50]
    return render(request, 'erp/approval_inbox.html',
                  dict(todo=ap.inbox(request.user), sent=sent, done=done))


@login_required
def detail(request, pk):
    doc = get_object_or_404(_visible(request.user), pk=pk)
    my_turn = (doc.status == 'IN_PROGRESS' and
               doc.lines.filter(step=doc.current_step, approver=request.user).exists())
    return render(request, 'erp/approval_detail.html', dict(
        doc=doc, po=doc.order, lines=doc.lines.select_related('approver'),
        history=doc.history.select_related('actor').order_by('id'), my_turn=my_turn))


@login_required
def act(request, pk, action):
    if request.method != 'POST':
        raise PermissionDenied
    doc = get_object_or_404(_visible(request.user), pk=pk)
    c = request.POST.get('comment', '')
    try:
        if action == 'approve':
            ap.approve(doc.pk, request.user, c)
            messages.success(request, '승인했습니다.')
        elif action == 'reject':
            ap.reject(doc.pk, request.user, c)
            messages.success(request, '반려했습니다.')
        elif action == 'recall':
            ap.recall(doc.pk, request.user)
            messages.success(request, '회수했습니다.')
    except BusinessError as e:
        messages.error(request, str(e))
    return redirect('approval_detail', pk)
