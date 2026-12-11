from django import forms
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from common.web import guarded

from .models import Item, Partner


class PartnerForm(forms.ModelForm):
    class Meta:
        model = Partner
        fields = ['code', 'name', 'type', 'biz_no', 'is_active']
        labels = {'code': '코드', 'name': '이름', 'type': '구분', 'biz_no': '사업자번호', 'is_active': '사용'}


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ['code', 'name', 'category', 'unit_code', 'is_active']
        labels = {'code': '코드', 'name': '이름', 'category': '분류', 'unit_code': '단위', 'is_active': '사용'}


def _list(request, model, title, new_url, edit_url, cols):
    q = request.GET.get('q', '')
    rows = model.objects.order_by('code')
    if q:
        rows = rows.filter(Q(code__icontains=q) | Q(name__icontains=q))
    return render(request, 'erp/master_list.html', dict(rows=rows[:200], q=q, title=title,
                  new_url=new_url, edit_url=edit_url, cols=cols))


def _edit(request, model, form_cls, pk, title, back):
    obj = get_object_or_404(model, pk=pk) if pk else None
    form = form_cls(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        o = form.save(commit=False)
        if not obj:
            o.created_by = request.user
        o.updated_by = request.user
        o.save()
        messages.success(request, '저장했습니다.')
        return redirect(back)
    return render(request, 'erp/form.html', dict(form=form, title=title))


@guarded('masters.view_partner')
def partner_list(request):
    return _list(request, Partner, '거래처', 'partner_new', 'partner_edit',
                 [('code', '코드'), ('name', '이름'), ('get_type_display', '구분'), ('is_active', '사용')])


@guarded('masters.change_partner')
def partner_edit(request, pk=None):
    return _edit(request, Partner, PartnerForm, pk, '거래처', 'partner_list')


@guarded('masters.view_item')
def item_list(request):
    return _list(request, Item, '품목', 'item_new', 'item_edit',
                 [('code', '코드'), ('name', '이름'), ('category', '분류'), ('unit_code', '단위'), ('is_active', '사용')])


@guarded('masters.change_item')
def item_edit(request, pk=None):
    return _edit(request, Item, ItemForm, pk, '품목', 'item_list')
