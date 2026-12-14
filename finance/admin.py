from django.contrib import admin

from .models import PartnerOpeningBalance


@admin.register(PartnerOpeningBalance)
class OpeningAdmin(admin.ModelAdmin):
    list_display = ('partner', 'kind', 'amount', 'as_of')
