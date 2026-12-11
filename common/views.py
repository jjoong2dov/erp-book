from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from approval.services import inbox
from purchase.models import PurchaseOrder
from sales.models import SalesOrder

from .web import scoped


@login_required
def home(request):
    u = request.user
    return render(request, 'erp/home.html', dict(
        todo=inbox(u),
        po_open=scoped(PurchaseOrder.objects.filter(status='APPROVED'), u).count(),
        so_open=scoped(SalesOrder.objects.filter(status='CONFIRMED'), u).count(),
    ))
