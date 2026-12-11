from django.shortcuts import get_object_or_404, render

from common.web import guarded
from masters.models import Item

from .models import StockBalance, StockLedger


@guarded('inventory.view_stockbalance')
def stock_list(request):
    rows = StockBalance.objects.select_related('item', 'warehouse').order_by('item__code')
    if request.GET.get('xlsx'):
        from urllib.parse import quote
        from common.excel import xlsx_response
        return xlsx_response(quote('재고현황.xlsx'), ['품목 코드', '품목', '창고', '수량', '평균 단가', '재고 금액'],
                             [(b.item.code, b.item.name, b.warehouse.name, b.qty, float(b.avg_cost), b.amount)
                              for b in rows])
    return render(request, 'erp/stock_list.html', dict(rows=rows))


@guarded('inventory.view_stockledger')
def ledger(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    rows = StockLedger.objects.filter(item=item).order_by('id')
    return render(request, 'erp/ledger.html', dict(item=item, rows=rows))
