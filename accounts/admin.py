from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import DataScope, Department, User


@admin.register(User)
class ErpUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('회사 정보', {'fields': ('employee_no', 'department', 'position_code', 'retired_at')}),)
    list_display = ('username', 'last_name', 'first_name', 'department', 'is_active')
    list_filter = ('department', 'is_active', 'groups')


admin.site.register(Department)
admin.site.register(DataScope)
