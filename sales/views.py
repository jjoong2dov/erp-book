import datetime as dt

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from common.forms import LineFormSet, OrderHeadForm, lines_of, new_request_key
from common.web import guarded, scoped
from masters.models import Warehouse

from . import services as ss
from .models import SalesOrder, Shipment


@guarded('sales.view_salesorder')
def so_list(request):
    rows = scoped(SalesOrder.objects.all(), request.user).order_by('-order_date', '-id')
    st = request.GET.get('status')
    if st:
        rows = rows.filter(status=st)
    return render(request, 'erp/order_list.html', dict(rows=rows[:200], title='수주', detail='so_detail',
                  new='so_new', statuses=SalesOrder.STATUSES, st=st))


@guarded('sales.add_salesorder')
def so_new(request):
    head = OrderHeadForm(request.POST or None, partner_types=('SELL', 'BOTH'))
    lines = LineFormSet(request.POST or None)
    if request.method == 'POST' and head.is_valid() and lines.is_valid():
        so = ss.create_order(head.cleaned_data['partner'], head.cleaned_data['order_date'],
                             lines_of(lines), request.user, head.cleaned_data['memo'])
        messages.success(request, f'{so.doc_no} 수주를 만들었습니다.')
        return redirect('so_detail', so.pk)
    return render(request, 'erp/order_new.html', dict(head=head, lines=lines, title='수주 작성'))


@guarded('sales.view_salesorder')
def so_detail(request, pk):
    so = get_object_or_404(scoped(SalesOrder.objects.all(), request.user), pk=pk)
    return render(request, 'erp/so_detail.html', dict(
        so=so, lines=so.lines.order_by('line_no'), shipments=so.shipments.order_by('id'),
        warehouses=Warehouse.objects.all(), today=dt.date.today(), rkey=new_request_key()))


@guarded('sales.change_salesorder')
def so_confirm(request, pk):
    if request.method == 'POST':
        get_object_or_404(scoped(SalesOrder.objects.all(), request.user), pk=pk)
        ss.confirm_order(pk, request.user)
        messages.success(request, '수주를 확정했습니다.')
    return redirect('so_detail', pk)


@guarded('sales.add_shipment')
def shipment_new(request, pk):
    so = get_object_or_404(scoped(SalesOrder.objects.all(), request.user), pk=pk)
    if request.method == 'POST':
        lines = [(ol, int(request.POST.get(f'qty_{ol.pk}') or 0)) for ol in so.lines.all()]
        lines = [(ol, q) for ol, q in lines if q > 0]
        if not lines:
            messages.error(request, '출고 수량을 넣으세요.')
            return redirect('so_detail', pk)
        s = ss.create_shipment(so.pk, Warehouse.objects.get(pk=request.POST['warehouse']),
                               dt.date.fromisoformat(request.POST['day']), lines, request.user)
        messages.success(request, f'{s.doc_no} 출고를 작성했습니다. 확정해야 재고가 줄어듭니다.')
    return redirect('so_detail', pk)


@guarded('sales.change_shipment')
def shipment_confirm(request, pk):
    s = get_object_or_404(Shipment, pk=pk, order__in=scoped(SalesOrder.objects.all(), request.user))
    if request.method == 'POST':
        ss.confirm_shipment(s.pk, request.user, request.POST.get('rkey'))
        messages.success(request, f'{s.doc_no} 출고를 확정했습니다.')
    return redirect('so_detail', s.order_id)
