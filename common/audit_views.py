"""17장: 감사 기록 조회. 관리자(감사 기록 보기 권한)만."""
from django.core.paginator import Paginator
from django.shortcuts import render

from .models import AuditLog
from .web import guarded


@guarded('common.view_auditlog')
def audit_list(request):
    qs = AuditLog.objects.select_related('actor').order_by('-id')
    for f in ('table', 'action'):
        if request.GET.get(f):
            qs = qs.filter(**{f: request.GET[f]})
    if request.GET.get('user'):
        qs = qs.filter(actor__username=request.GET['user'])
    page = Paginator(qs, 50).get_page(request.GET.get('page'))
    return render(request, 'erp/audit_list.html', dict(page=page, q=request.GET))
