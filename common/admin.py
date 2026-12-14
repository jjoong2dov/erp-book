from django.contrib import admin

from .models import CommonCode, CommonCodeGroup

admin.site.register(CommonCodeGroup)
admin.site.register(CommonCode)
admin.site.site_header = '예제상사 ERP 관리'
