from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path

from common import views as cv
from inventory import views as iv
from masters import views as mv

urlpatterns = [
    path('', cv.home, name='home'),
    path('login/', auth.LoginView.as_view(), name='login'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
    path('admin/', admin.site.urls),

    path('partners/', mv.partner_list, name='partner_list'),
    path('partners/new/', mv.partner_edit, name='partner_new'),
    path('partners/<int:pk>/', mv.partner_edit, name='partner_edit'),
    path('items/', mv.item_list, name='item_list'),
    path('items/new/', mv.item_edit, name='item_new'),
    path('items/<int:pk>/', mv.item_edit, name='item_edit'),

    path('prices/', mv.price_list, name='price_list'),
    path('prices/new/', mv.price_new, name='price_new'),
    path('prices/<int:pk>/end/', mv.price_end, name='price_end'),

    path('stock/', iv.stock_list, name='stock_list'),
    path('stock/<int:item_id>/ledger/', iv.ledger, name='ledger'),
]
