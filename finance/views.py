import datetime as dt

from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from common.web import guarded
from masters.models import Partner

from . import services as fs
from .models import Payment, TradeVoucher


@guarded('finance.view_tradevoucher')
def voucher_list(request):
    rows = TradeVoucher.objects.select_related('partner').order_by('-voucher_date', '-id')
    k = request.GET.get('kind')
    if k:
        rows = rows.filter(kind=k)
    return render(request, 'erp/voucher_list.html', dict(rows=rows[:300], kind=k))


@guarded('finance.view_tradevoucher')
def balance_list(request):
    rows = [(p, fs.partner_balance(p)) for p in Partner.objects.order_by('code')]
    return render(request, 'erp/balance_list.html', dict(rows=rows))


class PaymentForm(forms.Form):
    kind = forms.ChoiceField(choices=Payment._meta.get_field('kind').choices, label='구분')
    partner = forms.ModelChoiceField(Partner.objects.filter(is_active=True).order_by('code'), label='거래처')
    day = forms.DateField(initial=dt.date.today, label='일자', widget=forms.DateInput(attrs={'type': 'date'}))
    amount = forms.IntegerField(min_value=1, label='금액(원)')
    memo = forms.CharField(required=False, label='메모')


@guarded('finance.add_payment')
def payment_new(request):
    form = PaymentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        c = form.cleaned_data
        p = fs.record_payment(c['kind'], c['partner'], c['day'], c['amount'], request.user, memo=c['memo'])
        messages.success(request, f'{p.doc_no} 저장했습니다. 이제 전표에 맞추세요.')
        return redirect('payment_detail', p.pk)
    return render(request, 'erp/form.html', dict(form=form, title='수금·지급 입력'))


@guarded('finance.add_paymentallocation')
def payment_detail(request, pk):
    p = get_object_or_404(Payment, pk=pk)
    if request.method == 'POST':
        for v in _open_vouchers(p):
            a = int(request.POST.get(f'amt_{v.pk}') or 0)
            if a > 0:
                fs.allocate(p.pk, v.pk, a, request.user)
        messages.success(request, '맞췄습니다.')
        return redirect('payment_detail', pk)
    return render(request, 'erp/payment_detail.html', dict(p=p, vouchers=_open_vouchers(p),
                  allocations=p.allocations.select_related('voucher')))


def _open_vouchers(p):
    kind = 'SALES' if p.kind == 'IN' else 'PURCHASE'
    return [v for v in TradeVoucher.objects.filter(partner=p.partner, kind=kind, total__gt=0).order_by('voucher_date', 'id')
            if v.paid < v.total]
