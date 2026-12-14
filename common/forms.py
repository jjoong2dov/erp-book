import datetime as dt
import uuid

from django import forms

from masters.models import Item, Partner


class LineForm(forms.Form):
    item = forms.ModelChoiceField(Item.objects.filter(is_active=True).order_by('code'),
                                  required=False, label='품목')
    qty = forms.IntegerField(min_value=1, required=False, label='수량')
    price = forms.IntegerField(min_value=0, required=False, label='단가(비우면 거래처별 단가)')

    def clean(self):
        c = super().clean()
        if c.get('item') and not c.get('qty'):
            raise forms.ValidationError('수량을 넣으세요.')
        if not c.get('item') and (c.get('qty') or c.get('price') is not None):
            raise forms.ValidationError('품목을 고르세요.')
        return c


LineFormSet = forms.formset_factory(LineForm, extra=5)


class OrderHeadForm(forms.Form):
    partner = forms.ModelChoiceField(Partner.objects.none(), label='거래처')
    order_date = forms.DateField(initial=dt.date.today, label='일자',
                                 widget=forms.DateInput(attrs={'type': 'date'}))
    memo = forms.CharField(required=False, max_length=200, label='메모')

    def __init__(self, *a, partner_types=(), **kw):
        super().__init__(*a, **kw)
        self.fields['partner'].queryset = Partner.objects.filter(
            is_active=True, type__in=partner_types).order_by('code')


def lines_of(formset):
    return [(f.cleaned_data['item'], f.cleaned_data['qty'], f.cleaned_data['price'])
            for f in formset if f.cleaned_data.get('item')]


def new_request_key():
    return uuid.uuid4().hex
