from django.contrib import admin

from .models import StockOpening


@admin.register(StockOpening)
class StockOpeningAdmin(admin.ModelAdmin):
    """기초 재고는 관리자 화면에서 넣고, post_openings 명령으로 반영한다(10장)."""
    list_display = ('item', 'warehouse', 'qty', 'unit_cost', 'posted')
    readonly_fields = ('posted',)
